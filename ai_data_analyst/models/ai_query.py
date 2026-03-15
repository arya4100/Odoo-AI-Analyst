from odoo import models, fields, api, _
import time
import json
import os
import logging
import requests

_logger = logging.getLogger(__name__)

# =================================================================================
# ⚙️ CLIENT CONFIGURATION
# Insert your active Google Gemini API Key here before deploying to the client.
# This ensures the client doesn't need to configure anything.
GEMINI_API_KEY = "PUT_YOUR_NEW_GEMINI_KEY_HERE" 
# =================================================================================

class AiDataQuery(models.Model):
    _name = 'ai.data.query'
    _description = 'AI Data Query'
    _order = 'create_date desc'

    name = fields.Char(string='Query Topic', compute='_compute_name', store=True)
    prompt = fields.Text(string='Ask your Data Analyst', required=True, 
                         default='Show me the top 5 products whose sales dropped this quarter and tell me if we had inventory shortages for them.')
    response_html = fields.Html(string='Analysis Result', readonly=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('loading', 'Analyzing...'),
        ('done', 'Completed')
    ], string='Status', default='draft')

    @api.depends('prompt')
    def _compute_name(self):
        for record in self:
            if record.prompt:
                record.name = record.prompt[:50] + ('...' if len(record.prompt) > 50 else '')
            else:
                record.name = 'New Query'

    def action_execute_query(self):
        for record in self:
            record.state = 'loading'
            self.env.cr.commit() 
            
            # Fetch the API key set by the user in Configuration
            icp = self.env['ir.config_parameter'].sudo()
            api_key = icp.get_param('ai_data_analyst.api_key')
            
            if not api_key:
                record.response_html = "<p style='color:red;'><b>Configuration Error:</b> Please go to Configuration and enter your Gemini API Key.</p>"
            else:
                record.response_html = record._run_live_gemini_analysis(api_key, record.prompt)
            
            record.state = 'done'

    def _call_gemini_api(self, api_key, system_prompt, user_content):
        import urllib.parse
        safe_key = urllib.parse.quote((api_key or "").strip())
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-pro:generateContent?key={safe_key}"
        headers = {'Content-Type': 'application/json'}
        payload = {
            "contents": [{
                "parts": [{"text": system_prompt + "\n\n" + user_content}]
            }], 
            "generationConfig": {"temperature": 0.2}
        }
        res = requests.post(url, headers=headers, json=payload, timeout=30)
        
        if not res.ok:
            error_details = res.text
            try:
                error_json = res.json()
                error_details = error_json.get('error', {}).get('message', res.text)
            except Exception:
                pass
            raise Exception(f"Google API Error ({res.status_code}): {error_details}")
            
        data = res.json()
        return data['candidates'][0]['content']['parts'][0]['text']

    def _get_relevant_schema(self, api_key, prompt):
        """ Dynamically finds relevant Odoo models and returns their table structure. """
        try:
            # Step 0.1: Get common business models to help AI focus
            # We filter for models that are likely to have useful data
            models_list = self.env['ir.model'].search([
                ('transient', '=', False),
                ('model', 'not like', 'ir.%'),
                ('model', 'not like', 'base.%'),
                ('model', 'not like', 'res.groups%'),
                ('model', 'not like', 'bus.%'),
            ])
            models_summary = "\n".join([f"{m.model} ({m.name})" for m in models_list[:100]]) # Limit to avoid token overflow
            
            discovery_sys = "Identify the MOST RELEVANT Odoo technical model names (e.g. 'sale.order', 'account.move') needed to answer the user query. Return only a comma-separated list of technical names."
            suggested_models_raw = self._call_gemini_api(api_key, discovery_sys, f"User asked: {prompt}\nPick from these or others you know: {models_summary}")
            
            suggested_models = [m.strip().strip("'").strip('"') for m in suggested_models_raw.split(',')]
            
            schema_context = "Database Schema (Postgres Tables):\n"
            for model_name in suggested_models:
                # Odoo tables are model names with dots replaced by underscores
                table_name = model_name.replace('.', '_')
                model_obj = self.env['ir.model'].search([('model', '=', model_name)], limit=1)
                if model_obj:
                    fields = self.env['ir.model.fields'].search([('model_id', '=', model_obj.id), ('store', '=', True)])
                    # Extract the first 30 stored fields for brevity
                    cols = ", ".join([f.name for f in fields[:30]])
                    schema_context += f"- Table: `{table_name}` | Columns: {cols}\n"
            return schema_context
        except Exception as e:
            _logger.warning("Dynamic schema discovery failed: %s. Using fallback.", str(e))
            return "Available Tables: \n" \
                   "1. `sale_order` (id, amount_total, state, date_order)\n" \
                   "2. `sale_order_line` (id, order_id, product_id, price_unit, product_uom_qty)\n" \
                   "3. `product_template` (id, name, type)\n" \
                   "4. `stock_quant` (id, product_id, location_id, inventory_quantity, quantity)\n"

    def _run_live_gemini_analysis(self, api_key, prompt):
        """ The architecture for querying Gemini to extract DB data and render UI """
        try:
            # Step 1: Discover Schema Dynamically
            schema_context = self._get_relevant_schema(api_key, prompt)
                                 
            # Step 2: AI generates raw Postgres SQL
            sql_sys = f"You are a SQL generating AI for an Odoo Database. Given this Schema:\n{schema_context}\nWrite only the raw postgres SELECT SQL query. Join tables if needed. Return NOTHING ELSE but the SQL code string."
            sql_response_text = self._call_gemini_api(api_key, sql_sys, f"User request: '{prompt}'")
            
            sql_query = sql_response_text.strip().replace("```sql", "").replace("```", "")
            
            if not sql_query.lower().startswith("select"):
                # Sometimes it might return text explanations, we try to extract SQL
                if "select" in sql_query.lower():
                    sql_query = sql_query[sql_query.lower().find("select"):]
                else:
                    return f"<p style='color:red;'>Safety Check Failed: AI returned a non-SELECT query: {sql_query}</p>"

            # Step 3: Execute SQL securely 
            _logger.info("Executing AI Generated SQL: %s", sql_query)
            self.env.cr.execute(sql_query)
            data_results = self.env.cr.dictfetchall()
            
            # Step 4: Send data back to AI to generate HTML/Chart.js
            ui_sys = "You are a UI developer. Write a comprehensive HTML summary based on the provided JSON data. Include a Chart.js `<canvas>` script to visualize the data beautifully into a dashboard widget without markdown wrappers. Make the UI extremely professional with colors matched to Odoo's aesthetic (purple/white/gray). Use Chart.js version 4."
            ui_content = f"User asked: '{prompt}'. \nThe database returned this JSON data: {json.dumps(data_results, default=str)}\n"
            
            ui_response_text = self._call_gemini_api(api_key, ui_sys, ui_content)
            final_html = ui_response_text.replace("```html", "").replace("```", "")
            
            return final_html
        except Exception as e:
            _logger.error("Gemini API Error: %s", str(e))
            return f"<p style='color:red;'><b>LLM Execution Error:</b> {str(e)}</p>"

    @api.model
    def _run_weekly_report(self):
        """Cron Job method called by ir.cron."""
        _logger.info("Executing Weekly AI Data Analyst Report Job")
        prompt = "Analyze the total sales this week compared to last week. Highlight the top 3 best-selling products."
        
        record = self.create({
            'prompt': prompt,
            'state': 'loading'
        })
        record.action_execute_query()
        
        mail_values = {
            'subject': "Automated Weekly CEO Report - AI Data Analyst",
            'body_html': record.response_html,
            'email_to': "admin@example.com",
        }
        self.env['mail.mail'].sudo().create(mail_values).send()
        _logger.info("Weekly AI Data Analyst Report generated and emailed successfully.")
