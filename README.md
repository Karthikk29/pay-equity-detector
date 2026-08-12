# ⚖️ CompGuard Enterprise | AI Pay-Equity & Compensation Intelligence Platform (v2.0)

An end-to-end enterprise platform that ingests HR compensation datasets, performs automated multivariable OLS regression modeling, computes statistically controlled pay parity, provides an interactive remediation budget simulator, and generates executive AI narrative briefs using Claude AI.

---

## 📌 1. What This Platform Does

Modern compensation governance requires moving beyond static spreadsheet medians to **statistically controlled pay equity analysis**.

CompGuard Enterprise delivers three core capabilities:
1. **Multivariable Regression & Controlled Pay Parity**: Uses Ordinary Least Squares (OLS) regression to control for performance rating, tenure, total experience, role, level, and location—isolating statistically unexplained pay disparities.
2. **Interactive Remediation & Budget Solver**: Allows compensation leaders to simulate pay adjustment scenarios with budget sliders, prioritizing high-performance and severe gender gap anomalies.
3. **Multi-Modal AI Briefing Center**: Uses Claude AI to generate Board Summaries, Manager 1-on-1 Talking Points, and Compliance Audit Memos.
4. **Universal HRMS Custom CSV Schema Mapper**: Drag-and-drop custom CSV exports from any HRMS (BambooHR, Workday, Darwinbox, Rippling) with dynamic column mapping.

---

## ⚙️ 2. Platform Architecture & Data Flow

```
┌────────────────────────────────┐
│  1. Custom CSV / HRMS Ingestion │ ──► Dynamic Schema Mapper UI
└────────────────────────────────┘
                │
                ▼
┌────────────────────────────────┐
│  2. Multivariable OLS Engine   │ ──► Controls for Performance, Tenure, Exp, Role, Level
└────────────────────────────────┘ ──► Computes Fair Salary Predictions & Residual Gaps ($R^2$, $p$-val)
                │
        ┌───────┼─────────────────────────────────┐
        ▼       ▼                                 ▼
┌───────────────┴────────────────┐       ┌────────────────────────────────┐       ┌────────────────────────────────┐
│ 3. Outlier Benchmarking        │       │ 4. Interactive Remediation UI  │       │ 5. Multi-Mode Claude AI Layer  │
│ (Peer Median & Regression)     │       │ (Budget Slider & Solver)       │       │ (Exec, Manager, Compliance)    │
└────────────────────────────────┘       └────────────────────────────────┘       └────────────────────────────────┘
```

---

## 🛠️ 3. Tech Stack & Methodological Purpose

| Technology / Method | Role & Purpose in Platform |
| :--- | :--- |
| **Python 3.10+** | Core data processing and mathematical modeling engine. |
| **Pandas & NumPy** | Data manipulation, cohort grouping, one-hot encoding, and matrix transformations. |
| **Statsmodels & Scikit-Learn** | Multivariable Ordinary Least Squares (OLS) linear regression modeling, $R^2$ fit scoring, and $p$-value statistical significance testing. |
| **Streamlit** | Enterprise dark-mode web application framework with tabbed layout and interactive sliders. |
| **Plotly Express & Graph Objects** | Dynamic 2D scatter plots (Actual vs. Model Predicted Fair Salary) and disparity distribution histograms. |
| **Anthropic Claude API** | Natural language model (`claude-sonnet-4-6`) for executive narrative and manager talking point generation. |

---

## 📁 4. Repository Structure & File Map

```
pay-equity-agent/
├── analytics_engine.py       # Engine 1: OLS Multivariable Regression & Remediation Budget Solver
├── pay_equity_detector.py    # Engine 2: Peer Median & Outlier Integration Layer
├── generate_summary.py       # Engine 3: Multi-mode Claude AI Prompt Generator
├── generate_mock_data.py     # Script: Generates enriched 76+ employee HR dataset
├── dashboard.py              # Web App: Interactive Streamlit Enterprise Platform
├── requirements.txt          # Package dependencies (Pandas, Streamlit, Statsmodels, Scikit-Learn)
├── .gitignore                # Git exclusions (venv, secrets, cache)
├── hr_data.csv               # Enriched HR dataset output
└── flagged_employees.json    # JSON payload of detected compensation anomalies
```

---

## 🚀 5. How to Setup & Run

### Step 1: Virtual Environment & Dependency Installation
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

---

### Step 2: Run Statistical Engine & CLI Pipeline
```bash
# 1. Generate enriched HR dataset
python generate_mock_data.py

# 2. Run multivariable regression analysis
python analytics_engine.py

# 3. Run pay equity detector
python pay_equity_detector.py

# 4. Set API key (Optional for live Claude API)
$env:ANTHROPIC_API_KEY="your_api_key_here"

# 5. Run AI summary generator
python generate_summary.py
```

---

### Step 3: Launch Streamlit Enterprise Dashboard
```bash
streamlit run dashboard.py
```
Navigate to `http://localhost:8501` to view the platform.

---

## 📊 6. Key Features Guide

- **Tab 1: Outlier Analytics & Data**: View peer cohort anomalies (>12% below median), filter by Role/Level/Gender, and export CSV reports.
- **Tab 2: Multivariable Regression Model**: Interactive scatter plot comparing Actual vs. Model Predicted Fair Salary based on performance & experience.
- **Tab 3: Remediation & Budget Simulator**: Drag the budget slider (e.g. ₹20 Lakhs) to simulate real-time pay parity adjustments.
- **Tab 4: AI Executive Briefing Center**: Select between *Executive Summary*, *Manager 1-on-1 Talking Points*, and *Compliance Memo*, then click **Generate AI Briefing**.
