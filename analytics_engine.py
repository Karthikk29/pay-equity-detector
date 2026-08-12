"""
Analytics Engine for Enterprise Compensation Intelligence

Provides multivariable Ordinary Least Squares (OLS) regression modeling,
statistically controlled gender pay gap analysis, unexplained disparity calculation,
and budget-constrained remediation optimization.
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.linear_model import LinearRegression


def run_regression_analysis(df: pd.DataFrame):
    """
    Fits an OLS regression model:
    annual_salary ~ gender + performance_rating + tenure_years + total_experience_years + role + level + location
    Returns model metrics, controlled gap, and employee predictions dataframe.
    """
    df = df.copy()

    # Calculate unadjusted gender pay gap
    male_mean = df[df["gender"] == "Male"]["annual_salary_lakhs"].mean()
    female_mean = df[df["gender"] == "Female"]["annual_salary_lakhs"].mean()
    unadjusted_gap_pct = ((male_mean - female_mean) / male_mean) * 100 if male_mean else 0.0

    # Prepare features for regression
    feature_df = pd.get_dummies(
        df[["role", "level", "location", "gender"]],
        drop_first=True,
        dtype=float
    )
    feature_df["performance_rating"] = df["performance_rating"]
    feature_df["tenure_years"] = df["tenure_years"]
    feature_df["total_experience_years"] = df["total_experience_years"]

    X = sm.add_constant(feature_df)
    y = df["annual_salary_lakhs"]

    # Fit OLS model
    model = sm.OLS(y, X).fit()

    # Predict fair salary based on merit/tenure/cohort
    df["predicted_salary_lakhs"] = model.predict(X).round(2)
    df["unexplained_gap_lakhs"] = (df["annual_salary_lakhs"] - df["predicted_salary_lakhs"]).round(2)
    df["unexplained_gap_pct"] = (
        (df["annual_salary_lakhs"] - df["predicted_salary_lakhs"]) / df["predicted_salary_lakhs"] * 100
    ).round(1)

    # Controlled gender gap coefficient (if gender_Female exists in features)
    gender_col = [col for col in X.columns if "gender_Female" in col]
    if gender_col:
        controlled_gap_lakhs = model.params[gender_col[0]]
        controlled_gap_pvalue = model.pvalues[gender_col[0]]
    else:
        controlled_gap_lakhs = 0.0
        controlled_gap_pvalue = 1.0

    # Flag unexplained anomalies: salaries >10% below model prediction
    df["is_unexplained_outlier"] = df["unexplained_gap_pct"] < -10.0

    summary_metrics = {
        "r_squared": round(model.rsquared, 3),
        "adj_r_squared": round(model.rsquared_adj, 3),
        "unadjusted_gap_pct": round(unadjusted_gap_pct, 1),
        "controlled_gap_lakhs": round(controlled_gap_lakhs, 2),
        "controlled_gap_pvalue": round(controlled_gap_pvalue, 4),
        "total_employees": len(df),
        "unexplained_outliers_count": int(df["is_unexplained_outlier"].sum()),
        "female_unexplained_outliers_count": int(
            ((df["is_unexplained_outlier"]) & (df["gender"] == "Female")).sum()
        ),
    }

    return df, summary_metrics, model


def simulate_remediation(df: pd.DataFrame, max_budget_lakhs: float, target_gender_only: bool = False):
    """
    Simulates optimal remediation budget allocation to close unexplained pay gaps.
    Prioritizes highest performance & largest percentage underpaid anomalies first.
    """
    df = df.copy()
    
    # Filter candidates for pay bump (negative unexplained gap)
    if target_gender_only:
        candidates = df[(df["gender"] == "Female") & (df["unexplained_gap_pct"] < 0)].copy()
    else:
        candidates = df[df["unexplained_gap_pct"] < 0].copy()

    if candidates.empty:
        return df, {"budget_spent": 0.0, "remediated_count": 0, "remaining_budget": max_budget_lakhs}

    # Priority score = abs(unexplained_gap_pct) * performance_rating
    candidates["remediation_needed_lakhs"] = candidates["predicted_salary_lakhs"] - candidates["annual_salary_lakhs"]
    candidates["priority_score"] = abs(candidates["unexplained_gap_pct"]) * candidates["performance_rating"]
    candidates = candidates.sort_values("priority_score", ascending=False)

    df["adjusted_salary_lakhs"] = df["annual_salary_lakhs"]
    df["remediation_amount_lakhs"] = 0.0

    spent = 0.0
    remediated_count = 0

    for idx, row in candidates.iterrows():
        cost = row["remediation_needed_lakhs"]
        if spent + cost <= max_budget_lakhs:
            spent += cost
            remediated_count += 1
            df.loc[df["employee_id"] == row["employee_id"], "adjusted_salary_lakhs"] = row["predicted_salary_lakhs"]
            df.loc[df["employee_id"] == row["employee_id"], "remediation_amount_lakhs"] = cost
        else:
            # Partial allocation if budget remaining
            partial = max_budget_lakhs - spent
            if partial > 0:
                spent += partial
                remediated_count += 1
                df.loc[df["employee_id"] == row["employee_id"], "adjusted_salary_lakhs"] += partial
                df.loc[df["employee_id"] == row["employee_id"], "remediation_amount_lakhs"] = partial
            break

    df["post_remediation_gap_pct"] = (
        (df["adjusted_salary_lakhs"] - df["predicted_salary_lakhs"]) / df["predicted_salary_lakhs"] * 100
    ).round(1)

    remediation_summary = {
        "budget_spent": round(spent, 2),
        "remediated_count": remediated_count,
        "remaining_budget": round(max_budget_lakhs - spent, 2),
        "total_required_for_full_parity": round(candidates["remediation_needed_lakhs"].sum(), 2),
    }

    return df, remediation_summary


if __name__ == "__main__":
    test_df = pd.read_csv("hr_data.csv")
    df_results, summary, model = run_regression_analysis(test_df)
    print("=== OLS Regression Pay Equity Analysis ===")
    for k, v in summary.items():
        print(f"{k}: {v}")

    rem_df, rem_summary = simulate_remediation(df_results, max_budget_lakhs=15.0)
    print("\n=== Remediation Simulation (Budget: INR 15 Lakhs) ===")
    for k, v in rem_summary.items():
        print(f"{k}: {v}")
