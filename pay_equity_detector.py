"""
Pay-equity & compensation anomaly detector engine.

Groups employees by role + level cohorts for peer median detection, and performs
multivariable regression analysis to flag statistically unexplained pay gaps
controlling for performance, tenure, and experience.
"""

import json
import pandas as pd
from analytics_engine import run_regression_analysis

THRESHOLD_PCT = 12  # flag if paid >12% below peer group median


def detect_outliers(csv_path: str = "hr_data.csv"):
    if isinstance(csv_path, str):
        df = pd.read_csv(csv_path)
    else:
        df = csv_path.copy()

    # Peer group = same role + level
    df["peer_median"] = df.groupby(["role", "level"])["annual_salary_lakhs"].transform("median")
    df["pct_below_median"] = ((df["peer_median"] - df["annual_salary_lakhs"]) / df["peer_median"]) * 100

    # Peer cohort outliers
    flagged = df[df["pct_below_median"] > THRESHOLD_PCT].copy()
    flagged = flagged.sort_values("pct_below_median", ascending=False)

    # Statistical OLS regression model
    reg_summary = {}
    if set(["performance_rating", "tenure_years", "total_experience_years"]).issubset(df.columns):
        df, reg_summary, _ = run_regression_analysis(df)

    # Gender gap breakdown per role & level
    gender_gap = (
        df.groupby(["role", "level", "gender"])["annual_salary_lakhs"]
        .mean()
        .unstack("gender")
    )

    return df, flagged, gender_gap, reg_summary


def summarize_for_llm(flagged: pd.DataFrame) -> list[dict]:
    """Convert flagged rows into a compact structure to hand to the LLM."""
    records = []
    for _, row in flagged.iterrows():
        record = {
            "employee_id": row["employee_id"],
            "role": row["role"],
            "level": row["level"],
            "gender": row["gender"],
            "location": row["location"],
            "salary_lakhs": row["annual_salary_lakhs"],
            "peer_median_lakhs": round(row["peer_median"], 2),
            "pct_below_median": round(row["pct_below_median"], 1),
        }
        if "performance_rating" in row:
            record["performance_rating"] = row["performance_rating"]
        if "tenure_years" in row:
            record["tenure_years"] = row["tenure_years"]
        if "unexplained_gap_pct" in row:
            record["unexplained_gap_pct"] = round(row["unexplained_gap_pct"], 1)
        records.append(record)
    return records


if __name__ == "__main__":
    df, flagged, gender_gap, reg_summary = detect_outliers("hr_data.csv")

    print(f"Total employees analyzed: {len(df)}")
    print(f"Flagged peer-median pay outliers (>{THRESHOLD_PCT}% below median): {len(flagged)}\n")

    if reg_summary:
        print(f"OLS Regression Fit (R^2): {reg_summary.get('r_squared')}")
        print(f"Statistically Unexplained Outliers Count: {reg_summary.get('unexplained_outliers_count')}\n")

    records = summarize_for_llm(flagged)
    with open("flagged_employees.json", "w") as f:
        json.dump(records, f, indent=2)

    print(f"Saved {len(records)} flagged records -> flagged_employees.json")
