# ⚖️ AI Pay-Equity & Outlier Analytics Layer

An end-to-end open-source system that ingests HR compensation datasets, performs automated statistical pay-equity outlier detection, visualizes cohort trends in an interactive dashboard, and synthesizes executive narrative briefs using an LLM.

---

## 📌 1. What This Project Does

In modern HR and Compensation Management, detecting pay gaps across gender, tenure, or levels is typically done through complex spreadsheet audits or static reports. 

This project solves two critical challenges:
1. **Automated Bias & Outlier Detection**: Automatically identifies employees paid significantly below their peer cohort median (same role & level), highlighting potential pay-equity anomalies (e.g. female skew at senior levels).
2. **AI Executive Briefing Layer**: Replaces dense data tables with concise, natural-language executive summaries written by Claude AI, giving HR leads and founders actionable next steps in under 60 seconds.

---

## ⚙️ 2. How It Works (Step-by-Step Flow)

```
┌────────────────────────────────┐
│  1. Mock HR Dataset Generator  │ ──► hr_data.csv (90 Employees)
└────────────────────────────────┘
                │
                ▼
┌────────────────────────────────┐
│  2. Pay-Equity Detector Engine │ ──► Group by Role + Level Cohorts & compute median
└────────────────────────────────┘ ──► Flag salaries >12% below peer median ──► flagged_employees.json
                │
        ┌───────┴─────────────────────────────────┐
        ▼                                         ▼
┌────────────────────────────────┐       ┌────────────────────────────────┐
│  3. Streamlit Visual Dashboard │       │  4. Claude LLM Narrative Layer │
│  (Metrics, Plotly Charts, UI)  │       │  (Plain-English HR Summary)    │
└────────────────────────────────┘       └────────────────────────────────┘
```

1. **Data Generation**: Generates realistic employee records with seeded compensation patterns (e.g., senior female pay gaps) to mimic HRMS exports (BambooHR, Darwinbox).
2. **Cohort Analysis**: Uses Pandas to calculate peer group medians (`Role` + `Level`) and calculate individual deviations (`% below median`). Anomaly threshold is set at `>12%`.
3. **Interactive Analytics**: Streamlit presents key metrics, filterable outlier tables, and Plotly visualization charts comparing individual salaries against parity lines.
4. **LLM Narrative Layer**: Converts structured JSON output into an executive Slack/email summary using Anthropic Claude API (with fallback demo mode if no API key is provided).

---

## 🛠️ 3. Tech Stack & Purpose of Each Technology

| Technology | Role & Purpose in Project |
| :--- | :--- |
| **Python 3.10+** | Core programming language for data engineering, mathematical calculations, and scripting. |
| **Pandas** | High-performance data manipulation library used for cohort grouping (`groupby`), transform operations (`median`), and outlier filtering. |
| **Streamlit** | Rapid web app framework used to build the interactive analytics UI, render filters, and host the AI generation button. |
| **Plotly Express / Graph Objects** | Visualization engine providing dynamic dark-mode scatter plots (salary vs. peer median parity line) and bar charts. |
| **Anthropic Claude API** | LLM model (`claude-sonnet-4-6`) used to transform raw outlier JSON data into plain-English prose briefs for HR leadership. |
| **n8n Automation Engine** *(Conceptual)* | Workflow orchestration architecture for running scheduled runs, pulling HRMS data, calling Claude, and posting summaries to Slack. |

---

## 📁 4. Purpose of Each File in the Repository

```
pay-equity-agent/
├── generate_mock_data.py     # Script 1: Generates 90 realistic HR employee records
├── pay_equity_detector.py    # Script 2: Pandas engine for cohort median & outlier detection
├── generate_summary.py       # Script 3: Anthropic API integration / LLM summary generator
├── dashboard.py              # Web App: Interactive Streamlit UI & Plotly charts
├── requirements.txt          # Environment dependencies list (Pandas, Streamlit, Plotly)
├── .gitignore                # Git exclusion rules for virtualenv, cache, and secrets
├── hr_data.csv               # Data Output: Raw employee compensation dataset
├── flagged_employees.json    # Data Output: Structured JSON array of detected pay outliers
└── README.md                 # Project documentation
```

### Detailed File Map:
- **`generate_mock_data.py`**: Creates `hr_data.csv` containing 90 employees across 5 roles, 4 levels, locations, and genders with seeded pay gaps.
- **`pay_equity_detector.py`**: Ingests `hr_data.csv`, calculates peer median salary for every (`role`, `level`) combination, flags any employee paid `>12%` below median, and exports results to `flagged_employees.json`.
- **`generate_summary.py`**: Loads `flagged_employees.json`, constructs a prompt, and queries Claude (`claude-sonnet-4-6`). Includes a fallback demo mode if `ANTHROPIC_API_KEY` is not present.
- **`dashboard.py`**: The Streamlit frontend. Displays metric cards (Active Employees, Flagged Outliers, Female Skew %, Max Gap %), filter controls, Plotly charts, and an interactive "Generate AI Summary" button.
- **`requirements.txt`**: Declares required Python packages for seamless installation across environments.
- **`.gitignore`**: Prevents accidental tracking of virtual environments (`venv/`), Python cache (`__pycache__/`), and API key secrets (`.env`).
- **`hr_data.csv`**: CSV database generated by Step 1.
- **`flagged_employees.json`**: Formatted JSON data containing flagged outlier records passed to the LLM.

---

## 🚀 5. How to Setup & Run

### Prerequisites
- Python 3.10 or higher installed.

### Step 1: Virtual Environment Setup
```bash
# Navigate to project folder
cd pay-equity-agent

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Windows (CMD):
.\venv\Scripts\activate.bat
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

### Step 2: Run CLI Pipeline
```bash
# 1. Generate HR mock dataset
python generate_mock_data.py

# 2. Run pay equity outlier detector
python pay_equity_detector.py

# 3. (Optional) Set Anthropic API Key for real Claude response
$env:ANTHROPIC_API_KEY="your_anthropic_api_key_here"  # PowerShell
export ANTHROPIC_API_KEY="your_anthropic_api_key_here" # Mac/Linux

# 4. Run AI summary generator
python generate_summary.py
```

---

### Step 3: Launch Streamlit Dashboard
```bash
streamlit run dashboard.py
```
Open `http://localhost:8501` in your browser to interact with the dashboard.

---

## ⚡ 6. Automation Architecture (n8n Integration)

To transform this standalone build into a recurring enterprise workflow:

1. **Schedule Trigger**: Executes weekly/monthly prior to comp review cycles.
2. **HRMS Connector**: Pulls live data from BambooHR, Darwinbox, or payroll APIs.
3. **Subprocess / Python Node**: Executes `pay_equity_detector.py` against live data.
4. **Anthropic HTTP Node**: Sends `flagged_employees.json` payload to Claude API.
5. **Slack Node**: Posts the generated executive narrative directly into a `#comp-review` channel.

---

## 📌 7. Scope & Disclaimers

- The peer group logic (`Role` + `Level`) and 12% threshold are simplified for demo purposes. A full production implementation would weight tenure, performance ratings, and location cost-of-living index.
- This is an open-source demonstration prototype demonstrating software development, data pipeline design, and LLM integration.
