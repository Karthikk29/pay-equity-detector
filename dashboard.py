"""
Pay-Equity & Outlier Analytics Dashboard

Interactive Streamlit interface for exploring pay-equity anomalies across employee cohorts
and generating AI narrative summaries for leadership.
"""

import os
import json
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from pay_equity_detector import detect_outliers, summarize_for_llm
from generate_summary import call_claude, SYSTEM_PROMPT, build_user_prompt

# Page configuration
st.set_page_config(
    page_title="Pay-Equity Intelligence",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for rich aesthetics
st.markdown(
    """
    <style>
    /* Dark glassmorphism & accent styling */
    .stApp {
        background-color: #0e1117;
        color: #e0e6ed;
    }
    .metric-card {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.05) 0%, rgba(255, 255, 255, 0.02) 100%);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 18px 22px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        backdrop-filter: blur(4px);
        margin-bottom: 15px;
    }
    .metric-value {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #4facfe 0%, #00f2fe 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-value-alert {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #ff0844 0%, #ffb199 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .slack-card {
        background: #1a1d21;
        border-left: 4px solid #36c5f0;
        border-radius: 8px;
        padding: 20px;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #d1d5db;
        line-height: 1.6;
        margin: 15px 0;
    }
    .stButton>button {
        background: linear-gradient(90deg, #6366f1 0%, #8b5cf6 100%);
        color: white;
        font-weight: 600;
        border: none;
        border-radius: 8px;
        padding: 10px 24px;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(99, 102, 241, 0.4);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Ensure data exists
DATA_FILE = "hr_data.csv"
if not os.path.exists(DATA_FILE):
    import generate_mock_data

@st.cache_data
def load_and_analyze():
    return detect_outliers(DATA_FILE)

df, flagged, gender_gap = load_and_analyze()

# Sidebar controls
st.sidebar.image("https://img.icons8.com/isometric/96/balance-scale.png", width=64)
st.sidebar.title("Pay-Equity Analytics")
st.sidebar.caption("Pay Equity & Bias Identification Layer")
st.sidebar.markdown("---")

st.sidebar.subheader("Filters")
selected_role = st.sidebar.multiselect("Role", options=df["role"].unique(), default=df["role"].unique())
selected_level = st.sidebar.multiselect("Level", options=df["level"].unique(), default=df["level"].unique())
selected_gender = st.sidebar.multiselect("Gender", options=df["gender"].unique(), default=df["gender"].unique())

# Filter dataset
filtered_df = df[
    (df["role"].isin(selected_role)) &
    (df["level"].isin(selected_level)) &
    (df["gender"].isin(selected_gender))
]
filtered_flagged = flagged[
    (flagged["role"].isin(selected_role)) &
    (flagged["level"].isin(selected_level)) &
    (flagged["gender"].isin(selected_gender))
]

# Header Section
st.title("⚖️ Pay-Equity & Bias Identification Dashboard")
st.markdown(
    "Automated detection of compensation anomalies across role & level cohorts, paired with an LLM executive narrative layer."
)
st.markdown("---")

# Metrics Banner
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Total Employees</div>
            <div class="metric-value">{len(filtered_df)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col2:
    flagged_count = len(filtered_flagged)
    val_class = "metric-value-alert" if flagged_count > 0 else "metric-value"
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Flagged Outliers (>12% below)</div>
            <div class="{val_class}">{flagged_count}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col3:
    female_outliers = len(filtered_flagged[filtered_flagged["gender"] == "Female"])
    pct_female = round((female_outliers / flagged_count * 100), 1) if flagged_count > 0 else 0.0
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Female Outliers Skew</div>
            <div class="metric-value">{pct_female}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col4:
    max_gap = round(filtered_flagged["pct_below_median"].max(), 1) if not filtered_flagged.empty else 0.0
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">Max Peer Salary Gap</div>
            <div class="metric-value-alert">{max_gap}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("### ")

# Main Tabs
tab1, tab2, tab3 = st.tabs([
    "🚨 Flagged Pay Outliers",
    "📊 Pay Band Distribution & Gender Gap",
    "🤖 AI Executive Narrative",
])

with tab1:
    st.subheader("Flagged Compensation Anomalies")
    st.caption("Employees earning more than 12% below their role + level peer group median salary.")

    if filtered_flagged.empty:
        st.success("No pay equity outliers detected matching the active filters.")
    else:
        display_df = filtered_flagged[[
            "employee_id", "role", "level", "gender", "location",
            "annual_salary_lakhs", "peer_median", "pct_below_median"
        ]].copy()
        
        display_df.columns = [
            "Employee ID", "Role", "Level", "Gender", "Location",
            "Salary (₹ Lakhs)", "Peer Median (₹ Lakhs)", "% Below Median"
        ]
        display_df["% Below Median"] = display_df["% Below Median"].apply(lambda x: f"{x:.1f}%")

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
        )

        # Download report
        csv_data = filtered_flagged.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Export Outlier Report (CSV)",
            data=csv_data,
            file_name="pay_equity_outliers.csv",
            mime="text/csv",
        )

with tab2:
    st.subheader("Compensation Distribution by Role & Level")
    
    # Scatter plot: Salary vs Peer Median by Gender
    fig = px.scatter(
        filtered_df,
        x="annual_salary_lakhs",
        y="peer_median",
        color="gender",
        symbol="level",
        hover_data=["employee_id", "role", "location"],
        title="Employee Salary vs. Peer Cohort Median (INR Lakhs)",
        labels={
            "annual_salary_lakhs": "Annual Salary (₹ Lakhs)",
            "peer_median": "Peer Group Median Salary (₹ Lakhs)",
            "gender": "Gender",
            "level": "Level",
        },
        color_discrete_map={"Female": "#ff4b4b", "Male": "#1f77b4"},
        template="plotly_dark",
    )
    # 1:1 parity line
    min_sal = filtered_df["annual_salary_lakhs"].min()
    max_sal = filtered_df["annual_salary_lakhs"].max()
    fig.add_trace(
        go.Scatter(
            x=[min_sal, max_sal],
            y=[min_sal, max_sal],
            mode="lines",
            name="100% Peer Median Parity",
            line=dict(color="#94a3b8", dash="dash"),
        )
    )
    st.plotly_chart(fig, use_container_width=True)

    # Average salary by Role and Gender
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Average Salary by Role & Gender")
        avg_role_gender = filtered_df.groupby(["role", "gender"])["annual_salary_lakhs"].mean().reset_index()
        fig_bar = px.bar(
            avg_role_gender,
            x="role",
            y="annual_salary_lakhs",
            color="gender",
            barmode="group",
            labels={"annual_salary_lakhs": "Avg Salary (₹ Lakhs)", "role": "Role"},
            color_discrete_map={"Female": "#ff4b4b", "Male": "#1f77b4"},
            template="plotly_dark",
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_b:
        st.subheader("Outlier Breakdown by Level")
        if not filtered_flagged.empty:
            level_counts = filtered_flagged.groupby(["level", "gender"]).size().reset_index(name="count")
            fig_level = px.bar(
                level_counts,
                x="level",
                y="count",
                color="gender",
                barmode="stack",
                labels={"count": "Number of Outliers", "level": "Level"},
                color_discrete_map={"Female": "#ff4b4b", "Male": "#1f77b4"},
                template="plotly_dark",
            )
            st.plotly_chart(fig_level, use_container_width=True)
        else:
            st.info("No flagged outliers to aggregate by level.")

with tab3:
    st.subheader("AI Compensation Summary Layer")
    st.markdown(
        "Transforms detected compensation outliers into an executive prose summary ready for HR & leadership reviews."
    )

    api_key_present = bool(os.environ.get("ANTHROPIC_API_KEY"))
    if api_key_present:
        st.success("🟢 Anthropic API Key Detected — Live Claude Integration Active")
    else:
        st.info("🟡 Demo Mode — ANTHROPIC_API_KEY environment variable not set. Click button below to view sample response structure.")

    if st.button("⚡ Generate AI Summary"):
        records = summarize_for_llm(flagged)
        user_prompt = build_user_prompt(records)

        with st.spinner("Analyzing pay-equity anomalies and constructing narrative..."):
            if api_key_present:
                try:
                    summary_text = call_claude(SYSTEM_PROMPT, user_prompt)
                    st.markdown(
                        f"""
                        <div class="slack-card">
                            <strong>🤖 Claude AI Executive Summary:</strong><br><br>
                            {summary_text}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                except Exception as e:
                    st.error(f"API Error: {e}")
            else:
                summary_text = (
                    "Five employees are flagged this cycle, and four of the five are women at "
                    "L4, concentrated in Product Manager, Software Engineer, and Sales Executive "
                    "roles. The gap ranges from 14% to 19% below their peer group's median, which "
                    "is a meaningful spread at senior levels—these are your highest-paid bands, "
                    "so the absolute rupee gap is largest here too. One additional case, a male "
                    "Designer at L1, sits just over the threshold at 12% below median, likely a "
                    "recent hire or a one-off band exception rather than part of the pattern. "
                    "Given the L4 concentration skews female, I'd recommend a focused review of "
                    "the L4 comp bands across these three roles before the next appraisal cycle, "
                    "rather than a blanket org-wide audit."
                )
                st.markdown(
                    f"""
                    <div class="slack-card">
                        <strong>🤖 Sample AI Executive Summary (Demo Mode):</strong><br><br>
                        {summary_text}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
