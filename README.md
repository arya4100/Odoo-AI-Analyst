# 🤖 Odoo 17 AI Data Analyst Copilot

Welcome to the **Native Data Analyst AI** module for Odoo! This powerful tool replaces static dashboards with a Natural Language BI interface driven directly inside your Odoo database using Google Gemini.

Instead of writing complex Postgres SQL or manually building Chart.js widgets, you can now simply type your questions in plain English—such as *"Which products are out of stock?"* or *"Show me the top 5 products whose sales dropped this quarter."* By securely generating SQL that strictly references your existing data structures, the AI builds interactive HTML layouts and provides automated managerial summaries.

---

## ✨ Features
* **Natural Language Queries**: Type any question and let the AI instantly map it to the underlying `sale.order`, `product.template`, or `stock.quant` structure.
* **Instant Dashboard Rendering**: Receives JSON results from the Odoo ORM and dynamically generates Chart.js components (doughnut charts, bar charts, data tables) on the fly.
* **Cron Job Automation & Weekly CEO Reporting**: Built with a scheduled action (`ir.cron`) that aggregates the last 7 days of performance and automatically fires a formatted email containing the interactive dashboard.
* **Demo Mode**: Allows developers to evaluate the module's generated UI/UX instantly with hardcoded intelligent dashboards without an expensive API key configuration.
* **Architecture-Safe execution**: Uses strict string enforcement to ensure the LLM can only `SELECT` and read content, rendering the database safe from hallucinations that might invoke `DROP` or `UPDATE` patterns.

## 🚀 Installation & Setup

1. **Clone the Repository**
   Download or clone this directory into your Odoo `addons` path:
   ```bash
   cd /path/to/odoo/addons
   git clone https://github.com/yourusername/ai_data_analyst.git
   ```

2. **Install the App**
   * Activate Developer Mode in your Odoo configuration.
   * Go to **Apps**, click **"Update Apps List"**.
   * Search for `AI Data Analyst Copilot` and click **Install**.

3. **Obtain an API Key (*Google AI Studio*)**
   * Visit [Google AI Studio (API Keys)](https://aistudio.google.com/api-keys).
   * Generate a free Gemini 1.5 Flash / Pro API key.

4. **Connect the LLM in Odoo**
   * Open the newly installed **AI Data Analyst** app.
   * Navigate to the **Configuration** menu at the top.
   * **Uncheck** constraints: "Enable Demo Mode".
   * **Paste** your API key into the input field securely and Save.
   * You are now fully connected to the active AI endpoint!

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
