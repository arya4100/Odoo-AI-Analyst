from odoo import models, fields, api, _
import time
import json
import logging
import requests

_logger = logging.getLogger(__name__)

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
            self.env.cr.commit()  # To show state change if it takes long
            
            # Read Config
            demo_mode = self.env['ir.config_parameter'].sudo().get_param('ai_data_analyst.demo_mode')
            api_key = self.env['ir.config_parameter'].sudo().get_param('ai_data_analyst.api_key')
            
            if demo_mode:
                time.sleep(2)
                record.response_html = record._get_demo_response()
            else:
                if not api_key:
                    record.response_html = "<p style='color:red;'><b>Error:</b> API Key is missing. Please configure it in Settings or enable Demo Mode.</p>"
                else:
                    record.response_html = record._run_live_gemini_analysis(api_key, record.prompt)
            
            record.state = 'done'

    def _call_gemini_api(self, api_key, system_prompt, user_content):
        safe_key = api_key.strip() if api_key else ""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={safe_key}"
        headers = {'Content-Type': 'application/json'}
        payload = {
            "contents": [{
                "parts": [{"text": system_prompt + "\n\n" + user_content}]
            }], 
            "generationConfig": {"temperature": 0.2}
        }
        res = requests.post(url, headers=headers, json=payload, timeout=30)
        res.raise_for_status()
        data = res.json()
        return data['candidates'][0]['content']['parts'][0]['text']

    def _run_live_gemini_analysis(self, api_key, prompt):
        """ The architecture for querying Gemini to extract DB data and render UI """
        try:
            schema_context = "Available Tables: \n" \
                             "1. `sale_order` (id, amount_total, state, date_order)\n" \
                             "2. `sale_order_line` (id, order_id, product_id, price_unit, product_uom_qty)\n" \
                             "3. `product_template` (id, name, type)\n"
                             
            # Step 1: AI generates raw Postgres SQL
            sql_sys = f"You are a SQL generating AI for an Odoo Database. Given this generic Odoo Schema:\n{schema_context}\nWrite only the raw postgres SELECT SQL query. Return NOTHING ELSE but the SQL code string."
            sql_response_text = self._call_gemini_api(api_key, sql_sys, f"User request: '{prompt}'")
            
            sql_query = sql_response_text.strip().replace("```sql", "").replace("```", "")
            
            if not sql_query.lower().startswith("select"):
                return f"<p style='color:red;'>Safety Check Failed: AI returned a non-SELECT query: {sql_query}</p>"

            # Step 2: Execute SQL securely 
            self.env.cr.execute(sql_query)
            data_results = self.env.cr.dictfetchall()
            
            # Step 3: Send data back to AI to generate HTML/Chart.js
            ui_sys = "You are a UI developer. Write a comprehensive HTML summary. Include a Chart.js `<canvas>` script to visualize the data beautifully into a dashboard widget without markdown wrappers."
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

    def _get_demo_response(self):
        prompt_text = (self.prompt or "").strip().lower()
        
        # Scenario 1: Critical Stock
        if "which product is out of stock" in prompt_text:
            return """
            <div style="font-family: Arial, sans-serif; padding: 20px; background-color: #f9fbfd; border-radius: 8px;">
                <h3 style="color: #e74c3c;">Critical Stock Report</h3>
                <p>I have queried the `product.template` and `stock.quant` tables for products with 0 or negative quantity on hand.</p>
                <div style="background: white; padding: 15px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px;">
                    <table style="width: 100%; border-collapse: collapse; text-align: left;">
                        <tr style="border-bottom: 2px solid #eee; color: #555;">
                            <th style="padding: 10px;">Product ID</th>
                            <th style="padding: 10px;">Product Name</th>
                            <th style="padding: 10px; color: #e74c3c;">Quantity on Hand</th>
                            <th style="padding: 10px;">Supplier</th>
                        </tr>
                        <tr style="border-bottom: 1px solid #eee;">
                            <td style="padding: 10px;">[PRD-004]</td>
                            <td style="padding: 10px;">Large Desk Panel (Clear)</td>
                            <td style="padding: 10px; color: #e74c3c;"><b>0 units</b></td>
                            <td style="padding: 10px;">Azure Interior</td>
                        </tr>
                        <tr style="border-bottom: 1px solid #eee;">
                            <td style="padding: 10px;">[PRD-012]</td>
                            <td style="padding: 10px;">Office Chair Black</td>
                            <td style="padding: 10px; color: #e74c3c;"><b>0 units</b></td>
                            <td style="padding: 10px;">Deco Addict</td>
                        </tr>
                        <tr style="border-bottom: 1px solid #eee;">
                            <td style="padding: 10px;">[PRD-033]</td>
                            <td style="padding: 10px;">Acoustic Bloc Screens</td>
                            <td style="padding: 10px; color: #e74c3c;"><b>-2 units</b></td>
                            <td style="padding: 10px;">Azure Interior</td>
                        </tr>
                    </table>
                </div>
                <h4>Action Required</h4>
                <p>You have 3 products completely out of stock. <br/><i>Recommendation: Generate automated Purchase Orders for Azure Interior as they supply 2 of the 3 missing items.</i></p>
                <p style="margin-top:20px; font-size: 0.9em; color: gray;">Note: The module is currently operating in Demo Mode. To run real AI generation over your database, insert your API key in Settings.</p>
            </div>
            """
            
        # Scenario 2: Broad Inventory Check
        elif "how many products we have in our inventory" in prompt_text:
            return """
            <div style="font-family: Arial, sans-serif; padding: 20px; background-color: #f9fbfd; border-radius: 8px;">
                <h3 style="color: #017e84;">Inventory Analysis Report</h3>
                <p>I have queried the `product.template` and `stock.quant` tables. Here is the current status of your inventory.</p>
                <div style="background: white; padding: 15px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px;">
                    <canvas id="inventoryChart" width="400" height="200"></canvas>
                </div>
                <h4>Summary</h4>
                <ul>
                    <li>You currently have <strong>142 active products</strong> in your database.</li>
                    <li>Total stock valuation is approximately <strong>$124,500</strong>.</li>
                    <li><strong>3 products</strong> are currently out of stock and need immediate reordering.</li>
                </ul>
                <p style="margin-top:20px; font-size: 0.9em; color: gray;">Note: The module is operating in Demo Mode.</p>
            </div>
            <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
            <script>
                setTimeout(function() {
                    var ctx = document.getElementById('inventoryChart').getContext('2d');
                    new Chart(ctx, {
                        type: 'doughnut',
                        data: {
                            labels: ['In Stock', 'Low Stock', 'Out of Stock'],
                            datasets: [{
                                data: [110, 29, 3],
                                backgroundColor: ['#017e84', '#f1c40f', '#e74c3c']
                            }]
                        },
                        options: { responsive: true, plugins: { title: { display: true, text: 'Inventory Status Breakdown' } } }
                    });
                }, 500);
            </script>
            """
            
        # Scenario 3: The Default Sales Question
        elif "sales dropped" in prompt_text:
            return """
            <div style="font-family: Arial, sans-serif; padding: 20px; background-color: #f9fbfd; border-radius: 8px;">
                <h3 style="color: #017e84;">Data Analyst Copilot Report</h3>
                <p>I have queried the `sale.order.line` and `product.template` tables comparing Q3 vs Q4 sales. Here are the top 5 products with consecutive sales drops, cross-referenced with your inventory stock reports.</p>
                <div style="background: white; padding: 15px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px;">
                    <canvas id="salesDropChart" width="400" height="200"></canvas>
                </div>
                <h4>Summary & Action Items</h4>
                <ul>
                    <li><strong>Acoustic Bloc Screens</strong> experienced a 45% drop in sales. Our database shows 12 stockouts in Q4 due to supplier delays.</li>
                    <li><strong>Large Meeting Table</strong> dropped by 30%. However, stock levels were high (over 50 units avg). Consider a flash sale or promotion.</li>
                </ul>
                <p><i>Recommendation: Reach out to "Azure Interior" supplier regarding the Acoustic Bloc Screens delay.</i></p>
                <p style="margin-top:20px; font-size: 0.9em; color: gray;">Note: The module is currently operating in Demo Mode. To run live AI generation over your database, insert your API key in Settings.</p>
            </div>
            <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
            <script>
                setTimeout(function() {
                    var ctx = document.getElementById('salesDropChart').getContext('2d');
                    new Chart(ctx, {
                        type: 'bar',
                        data: {
                            labels: ['Acoustic Screens', 'Large Table', 'Office Chair', 'Desk Organizer', 'Cable Management'],
                            datasets: [{
                                label: 'Q3 Sales ($)',
                                data: [12000, 19000, 8000, 5000, 4000],
                                backgroundColor: '#017e84'
                            },
                            {
                                label: 'Q4 Sales ($)',
                                data: [6600, 13300, 6000, 3500, 1200],
                                backgroundColor: '#f16b23'
                            }]
                        },
                        options: { responsive: true, plugins: { legend: { position: 'top' }, title: { display: true, text: 'Top 5 Products - Sales Drop (Q3 vs Q4)' } } }
                    });
                }, 500);
            </script>
            """
            
        else:
            return f"""
            <div style="font-family: Arial, sans-serif; padding: 20px; background-color: #fff3cd; border-radius: 8px; color: #856404;">
                <h3 style="color: #856404;">⚠️ Demo Mode Constraint Limit Reached</h3>
                <p>You asked: <b>"{self.prompt}"</b></p>
                <p>The "Demo Mode" is only capable of generating 3 hardcoded presentations (Sales, "how many products...", and "out of stock...").</p>
                <hr style="border-top:1px solid #ffeeba;"/>
                <p><b>Please switch to LIVE MODE!</b><br/>
                I see you are already on the Google AI Studio page generating a Gemini Key! That's perfect.<br/>
                Go to <b>Configuration</b> (top menu), untick <i>'Enable Demo Mode'</i>, paste your new Gemini API key, and hit Save. Then process this query again so I can dynamically read your SQL database and generate a real answer!</p>
            </div>
            """
