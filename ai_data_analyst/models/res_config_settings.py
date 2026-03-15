from odoo import models, fields, api

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    ai_copilot_api_key = fields.Char(string='Gemini API Key', config_parameter='ai_data_analyst.api_key', help="Enter your Google Gemini API Key here.")
