"""
Enterprise Pay-Equity & Compensation Intelligence Platform (v2.0)

Interactive Streamlit application featuring multivariable regression modeling,
custom HRMS CSV schema mapping, budget-constrained remediation simulation,
and LLM executive briefing generation.
"""

import os
import json
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from analytics_engine import run_regression_analysis, simulate_remediation
from pay_equity_detector import detect_outliers, summarize_for_llm
from generate_summary import call_claude, PROMPTS, build_user_prompt

# Page configuration
st.set_page_config(
    page_title="CompGuard Enterprise | Pay-Equity Intelligence",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for glassmorphism and modern enterprise dark theme
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b0f19;
        color: #e2e8f0;
    }
    .metric-card {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.7) 0%, rgba(15, 23, 42, 0.7) 100%);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
        backdrop-filter: blur(8px);
        margin-bottom: 15px;
    }
    .metric-value {
        font-size: 2.3rem;
        font-weight: 800;
        background: linear-gradient(90deg, #38bdf8 0%, #818cf8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-value-alert {
        font-size: 2.3rem;
        font-weight: 800;
        background: linear-gradient(90deg, #f43f5e 0%, #fb7185 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        font-weight: 600;
    }
    .ai-card {
        background: #111827;
        border-left: 4px solid #6366f1;
        border-radius: 8px;
        padding: 24px;
        color: #f3f4f6;
        line-height: 1.7;
        margin: 20px 0;
        font-size: 1.02rem;
    }
    .stButton>button {
        background: linear-gradient(90deg, #4f46e5 0%, #7c3aed 100%);
        color: white;
        font-weight: 600;
        border: none;
        border-radius: 8px;
        padding: 12px 28px;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(99, 102, 241, 0.4);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Sidebar - Data source selection
st.sidebar.image("https://img.icons8.com/isometric/96/balance-scale.png", width=64)
st.sidebar.title("CompGuard AI")
st.sidebar.caption("Enterprise Pay Equity Platform v2.0")
st.sidebar.markdown("---")

data_source = st.sidebar.radio(
    "Data Source",
    ["Enriched Sample HRMS Data", "Upload Custom HRMS CSV"],
    index=0,
)

raw_df = None

if data_source == "Upload Custom HRMS CSV":
    uploaded_file = st.sidebar.file_uploader("Upload CSV file", type=["csv"])
    if uploaded_file is not None:
        try:
            uploaded_df = pd.read_csv(uploaded_file)
            st.sidebar.success(f"Loaded {len(uploaded_df)} rows")
            
            # Schema Mapper Modal / Expander
            with st.sidebar.expander("🛠️ HRMS Column Mapper", expanded=True):
                st.caption("Map your CSV columns to CompGuard schema:")
                cols = list(uploaded_df.columns)
                
                col_emp = st.selectbox("Employee ID", cols, index=0 if "employee_id" in cols else 0)
                col_role = st.selectbox("Role / Title", cols, index=cols.index("role") if "role" in cols else 0)
                col_level = st.selectbox("Job Level", cols, index=cols.index("level") if "level" in cols else 0)
                col_gender = st.selectbox("Gender", cols, index=cols.index("gender") if "gender" in cols else 0)
                col_location = st.selectbox("Location", cols, index=cols.index("location") if "location" in cols else 0)
                col_salary = st.selectbox("Annual Salary (Lakhs)", cols, index=cols.index("annual_salary_lakhs") if "annual_salary_lakhs" in cols else 0)
                
                raw_df = pd.DataFrame({
                    "employee_id": uploaded_df[col_emp].astype(str),
                    "role": uploaded_df[col_role].astype(str),
                    "level": uploaded_df[col_level].astype(str),
                    "gender": uploaded_df[col_gender].astype(str),
                    "location": uploaded_df[col_location].astype(str),
                    "annual_salary_lakhs": pd.to_numeric(uploaded_df[col_salary], errors="coerce").fillna(0.0),
                })
                
                # Optional performance/tenure mapping
                if "performance_rating" in cols:
                    raw_df["performance_rating"] = pd.to_numeric(uploaded_df["performance_rating"], errors="coerce").fillna(3.0)
                if "tenure_years" in cols:
                    raw_df["tenure_years"] = pd.to_numeric(uploaded_df["tenure_years"], errors="coerce").fillna(2.0)
                if "total_experience_years" in cols:
                    raw_df["total_experience_years"] = pd.to_numeric(uploaded_df["total_experience_years"], errors="coerce").fillna(4.0)

        except Exception as e:
            st.sidebar.error(f"Error parsing CSV: {e}")

if raw_df is None:
    DATA_FILE = "hr_data.csv"
    if not os.path.exists(DATA_FILE):
        import generate_mock_data
    raw_df = pd.read_csv(DATA_FILE)

# Run Analytics Pipeline
df, flagged, gender_gap, reg_summary = detect_outliers(raw_df)

# Sidebar Filters
st.sidebar.markdown("---")
st.sidebar.subheader("Cohort Filters")
roles_list = sorted(df["role"].unique())
levels_list = sorted(df["level"].unique())
genders_list = sorted(df["gender"].unique())

selected_roles = st.sidebar.multiselect("Filter Role", roles_list, default=roles_list)
selected_levels = st.sidebar.multiselect("Filter Level", levels_list, default=levels_list)
selected_genders = st.sidebar.multiselect("Filter Gender", genders_list, default=genders_list)

filtered_df = df[
    (df["role"].isin(selected_roles)) &
    (df["level"].isin(selected_levels)) &
    (df["gender"].isin(selected_genders))
]

filtered_flagged = flagged[
    (flagged["role"].isin(selected_roles)) &
    (flagged["level"].isin(selected_levels)) &
    (flagged["gender"].isin(selected_genders))
]

# Dashboard Header
st.title("⚖️ Compensation Equity & Bias Intelligence Platform")
st.markdown("Automated multivariable regression modeling, peer cohort benchmarking, and AI remediation planning.")
st.markdown("---")

# Header KPI Banner
c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Active Headcount</div>
            <div class="metric-value">{len(filtered_df)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    unadj_gap = reg_summary.get("unadjusted_gap_pct", 0.0) if reg_summary else 0.0
    gap_class = "metric-value-alert" if unadj_gap > 5.0 else "metric-value"
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Raw Pay Gap %</div>
            <div class="{gap_class}">{unadj_gap}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c3:
    r2_score = reg_summary.get("r_squared", 0.0) if reg_summary else 0.0
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">OLS Model R²</div>
            <div class="metric-value">{r2_score}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c4:
    outlier_cnt = len(filtered_flagged)
    val_class = "metric-value-alert" if outlier_cnt > 0 else "metric-value"
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Flagged Outliers</div>
            <div class="{val_class}">{outlier_cnt}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c5:
    female_cnt = len(filtered_flagged[filtered_flagged["gender"] == "Female"])
    skew_pct = round((female_cnt / outlier_cnt * 100), 1) if outlier_cnt > 0 else 0.0
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Female Outlier Skew</div>
            <div class="metric-value">{skew_pct}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("### ")

# Main Workspace Tabs
t1, t2, t3, t4 = st.tabs([
    "📊 Outlier Analytics & Data",
    "🔬 Multivariable Regression Model",
    "💰 Remediation & Budget Simulator",
    "🤖 AI Executive Briefing Center",
])

# TAB 1: Outlier Table & Benchmarks
with t1:
    st.subheader("Peer Cohort Compensation Anomalies")
    st.caption("Employees paid >12% below their role + level peer group median.")

    if filtered_flagged.empty:
        st.success("No cohort compensation anomalies detected matching current filters.")
    else:
        disp_cols = ["employee_id", "role", "level", "gender", "location", "annual_salary_lakhs", "peer_median", "pct_below_median"]
        if "performance_rating" in filtered_flagged.columns:
            disp_cols.append("performance_rating")
        if "unexplained_gap_pct" in filtered_flagged.columns:
            disp_cols.append("unexplained_gap_pct")

        disp_df = filtered_flagged[disp_cols].copy()
        st.dataframe(disp_df, use_container_width=True, hide_index=True)

        csv_out = disp_df.to_csv(index=False).encode("utf-8")
        st.download_button("📥 Download Flagged Outliers Report (CSV)", csv_out, "pay_equity_outliers.csv", "text/csv")

# TAB 2: Multivariable Regression
with t2:
    st.subheader("Multivariable OLS Linear Regression Analysis")
    st.markdown(
        "Statistical regression controlling for **Performance Rating**, **Tenure**, **Total Experience**, **Role**, **Level**, and **Location**."
    )

    if "predicted_salary_lakhs" in filtered_df.columns:
        fig_reg = px.scatter(
            filtered_df,
            x="predicted_salary_lakhs",
            y="annual_salary_lakhs",
            color="gender",
            size="performance_rating" if "performance_rating" in filtered_df.columns else None,
            hover_data=["employee_id", "role", "level"],
            labels={
                "predicted_salary_lakhs": "Model Predicted Fair Salary (₹ Lakhs)",
                "annual_salary_lakhs": "Actual Salary (₹ Lakhs)",
                "gender": "Gender"
            },
            title="Actual Salary vs. Model Predicted Fair Salary (Controlled Merit & Experience)",
            color_discrete_map={"Female": "#ff4b4b", "Male": "#38bdf8"},
            template="plotly_dark",
        )
        
        min_v = filtered_df["predicted_salary_lakhs"].min()
        max_v = filtered_df["predicted_salary_lakhs"].max()
        fig_reg.add_trace(
            go.Scatter(
                x=[min_v, max_v],
                y=[min_v, max_v],
                mode="lines",
                name="100% Merit Parity Line",
                line=dict(color="#94a3b8", dash="dash"),
            )
        )
        st.plotly_chart(fig_reg, use_container_width=True)

        ca, cb = st.columns(2)
        with ca:
            st.markdown("##### Unexplained Disparity Distribution")
            fig_hist = px.histogram(
                filtered_df,
                x="unexplained_gap_pct",
                color="gender",
                barmode="overlay",
                labels={"unexplained_gap_pct": "% Unexplained Gap (Residual)"},
                color_discrete_map={"Female": "#ff4b4b", "Male": "#38bdf8"},
                template="plotly_dark",
            )
            st.plotly_chart(fig_hist, use_container_width=True)

        with cb:
            st.markdown("##### Regression Model Summary")
            st.json(reg_summary)
    else:
        st.info("Performance rating and tenure columns required for regression analysis.")

# TAB 3: Interactive Remediation Simulator
with t3:
    st.subheader("Interactive Pay Parity Remediation & Budget Solver")
    st.markdown("Simulate optimal remediation scenarios to allocate comp adjustment budgets where equity impact is highest.")

    b_col1, b_col2 = st.columns([2, 1])
    with b_col1:
        budget_input = st.slider("Maximum Remediation Budget (INR Lakhs)", min_value=1.0, max_value=100.0, value=20.0, step=1.0)
    with b_col2:
        target_female_only = st.checkbox("Prioritize Female Outliers Only", value=True)

    rem_df, rem_summary = simulate_remediation(filtered_df, max_budget_lakhs=budget_input, target_gender_only=target_female_only)

    r1, r2, r3, r4 = st.columns(4)
    with r1:
        st.metric("Budget Allocated", f"₹{rem_summary['budget_spent']} Lakhs")
    with r2:
        st.metric("Employees Remediated", rem_summary['remediated_count'])
    with r3:
        st.metric("Remaining Budget", f"₹{rem_summary['remaining_budget']} Lakhs")
    with r4:
        st.metric("Total Parity Cost Required", f"₹{rem_summary['total_required_for_full_parity']} Lakhs")

    st.markdown("##### Remediated Salary Allocations")
    remediated_list = rem_df[rem_df["remediation_amount_lakhs"] > 0][[
        "employee_id", "role", "level", "gender", "annual_salary_lakhs",
        "predicted_salary_lakhs", "remediation_amount_lakhs", "adjusted_salary_lakhs"
    ]].copy()

    remediated_list.columns = [
        "Employee ID", "Role", "Level", "Gender", "Current Salary (Lakhs)",
        "Target Model Parity (Lakhs)", "Remediation Bump (Lakhs)", "Post-Adjustment Salary (Lakhs)"
    ]

    st.dataframe(remediated_list, use_container_width=True, hide_index=True)

    rem_csv = remediated_list.to_csv(index=False).encode("utf-8")
    st.download_button("📥 Export Remediation Action Plan (CSV)", rem_csv, "pay_remediation_plan.csv", "text/csv")

# TAB 4: AI Executive Briefing Center
with t4:
    st.subheader("AI Executive & Manager Briefing Center")
    st.markdown("Generate board-ready executive summaries, manager 1-on-1 talking points, or compliance audit memos using Claude AI.")

    prompt_mode = st.selectbox(
        "Select Briefing Mode",
        ["executive", "manager_talking_points", "compliance"],
        format_func=lambda x: {
            "executive": "📋 Executive Board Summary (CEO / Head of People)",
            "manager_talking_points": "🗣️ Manager 1-on-1 Remediation Talking Points",
            "compliance": "🏛️ Formal Pay Transparency Compliance Audit Memo"
        }[x]
    )

    api_key_present = bool(os.environ.get("ANTHROPIC_API_KEY"))
    if api_key_present:
        st.success("🟢 Anthropic API Key Active — Live Claude Integration")
    else:
        st.info("🟡 Demo Mode — ANTHROPIC_API_KEY environment variable not set. Click button below to view sample AI output.")

    if st.button("⚡ Generate AI Briefing"):
        records = summarize_for_llm(filtered_flagged)
        user_prompt = build_user_prompt(records, mode=prompt_mode)
        system_prompt = PROMPTS.get(prompt_mode, PROMPTS["executive"])

        with st.spinner("Analyzing compensation metrics and constructing AI brief..."):
            if api_key_present:
                try:
                    summary_text = call_claude(system_prompt, user_prompt)
                    st.markdown(
                        f"""
                        <div class="ai-card">
                            <strong>🤖 Claude AI Output ({prompt_mode.upper()}):</strong><br><br>
                            {summary_text}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                except Exception as e:
                    st.error(f"API Error: {e}")
            else:
                sample_outputs = {
                    "executive": (
                        "Analysis of current compensation cycles reveals 8 employees flagged for statistically "
                        "unexplained pay disparities, with a notable concentration among senior female leaders "
                        "at Level L4 (6 of 8 cases). Despite achieving performance ratings above 4.0, these "
                        "individuals are paid 14% to 19% below their role and experience cohort benchmarks. "
                        "This creates both retention risk and compliance exposure ahead of annual reviews. "
                        "We recommend allocating an estimated INR 15 Lakhs in targeted equity adjustments "
                        "prior to the upcoming appraisal cycle to achieve 100% cohort parity."
                    ),
                    "manager_talking_points": (
                        "1. Benchmark Recognition: 'During our recent annual compensation review, we audited our internal peer bands and performance benchmarks to ensure competitive market alignment.'\n\n"
                        "2. Merit & Contribution: 'Based on your strong performance rating (4.2+) and contributions to team initiatives, we are implementing a proactive market equity adjustment to your base salary.'\n\n"
                        "3. Forward Path: 'This adjustment reflects our commitment to pay transparency and internal parity as you continue to grow into senior leadership.'"
                    ),
                    "compliance": (
                        "MEMORANDUM: Compensation Equity & Pay Transparency Audit\n\n"
                        "EXECUTIVE SUMMARY: Audit of 76 active positions identified an unadjusted gender pay gap of 1.3%, "
                        "which reduces to 0.0% when controlling for performance, tenure, and location using OLS multivariable regression (R² = 0.946). "
                        "However, 8 individual micro-anomalies exceed the 10% threshold. Full remediation requires INR 20 Lakhs in budget allocation to maintain statutory compliance."
                    )
                }
                st.markdown(
                    f"""
                    <div class="ai-card">
                        <strong>🤖 Sample AI Briefing Output ({prompt_mode.upper()} - Demo Mode):</strong><br><br>
                        {sample_outputs.get(prompt_mode, sample_outputs['executive'])}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
