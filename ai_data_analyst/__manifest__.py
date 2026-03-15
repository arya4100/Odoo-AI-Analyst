{
    'name': 'Odoo AI Copilot',
    'version': '17.0.1.0.0',
    'category': 'Productivity',
    'summary': 'Natural Language BI tool that acts as a Data Analyst',
    'description': """
Native Data Analyst AI Copilot
==============================
A natural language BI tool that integrates with LLMs.
Features:
- Dynamically query Odoo databases.
- Generate HTML charts and summaries.
    """,
    'author': 'Arya Patel',
    'website': 'https://github.com/arya4100/Odoo-AI-Analyst',
    'depends': ['base', 'web', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'views/res_config_settings_views.xml',
        'views/ai_query_views.xml',
    ],
    'images': ['static/description/screenshot_1.png'],
    'application': True,
    'installable': True,
    'auto_install': False,
    'price': 0.0,
    'currency': 'EUR',
    'license': 'LGPL-3',
}
