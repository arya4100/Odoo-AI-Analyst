from odoo import models, fields, api

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    ai_copilot_api_key = fields.Char(string='AI Copilot API Key', config_parameter='ai_data_analyst.api_key')
    ai_copilot_demo_mode = fields.Boolean(string='Enable Demo Mode', config_parameter='ai_data_analyst.demo_mode', default=True, help="If checked, queries will use mock data for demonstrations to avoid API costs.")
