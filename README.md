# 🤖 Odoo 17 AI Data Analyst Copilot

Welcome to the **Native Data Analyst AI** module for Odoo! This powerful tool replaces static dashboards with a Natural Language BI interface driven directly inside your Odoo database using Google Gemini.

Instead of writing complex Postgres SQL or manually building Chart.js widgets, you can now simply type your questions in plain English—such as *"Which products are out of stock?"* or *"Show me the top 5 products whose sales dropped this quarter."* By securely generating SQL that strictly references your existing data structures, the AI builds interactive HTML layouts and provides automated managerial summaries.

---

## ✨ Features
* **Natural Language Queries**: Type any question and let the AI instantly map it to the underlying `sale.order`, `product.template`, or `stock.quant` structure.
* **Instant Dashboard Rendering**: Receives JSON results from the Odoo ORM and dynamically generates Chart.js components (doughnut charts, bar charts, data tables) on the fly.
* **Cron Job Automation & Weekly CEO Reporting**: Built with a scheduled action (`ir.cron`) that aggregates the last 7 days of performance and automatically fires a formatted email containing the interactive dashboard.
* **Architecture-Safe execution**: Uses strict string enforcement to ensure the LLM can only `SELECT` and read content, rendering the database safe from hallucinations that might invoke `DROP` or `UPDATE` patterns.

## 🚀 Installation & Setup

1. **Clone the Repository**
   Download or clone this directory into your Odoo `addons` path:
   ```bash
   cd /path/to/odoo/addons
   git clone https://github.com/arya4100/Odoo-AI-Analyst.git
   ```

2. **Set the API Key**
   * Obtain an API key from [Google AI Studio](https://aistudio.google.com/api-keys).
   * Open `models/ai_query.py` and insert your key into the `GEMINI_API_KEY` variable at the top of the file.

3. **Install the App**
   * Activate Developer Mode in your Odoo configuration.
   * Go to **Apps**, click **"Update Apps List"**.
   * Search for `AI Data Analyst Copilot` and click **Install**.
   * The app is now ready to use without any further configuration.

## 📸 Screenshots
<div align="center">
  <img src="static/description/screenshot_1.png" width="80%" alt="Generated Odoo Dashboard"/>
</div>

---

## 🛠 Prerequisites Details
This module natively connects REST HTTP endpoints internally without overriding pip dependencies so it avoids crashing standard Odoo Docker environments.
* Odoo Environment (v17.0 tested + validated)
* External connection to `generativelanguage.googleapis.com`

*MIT Licensed. Built by Arya Patel.*
