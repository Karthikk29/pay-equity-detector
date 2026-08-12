"""
Pay-equity outlier detector.

Groups employees by role + level (their peer group), computes the peer
group's median salary, and flags anyone paid more than a threshold %
below that median.
"""

import pandas as pd
import json

THRESHOLD_PCT = 12  # flag if paid >12% below peer group median

def detect_outliers(csv_path: str):
    df = pd.read_csv(csv_path)

    # Peer group = same role + level
    df["peer_median"] = df.groupby(["role", "level"])["annual_salary_lakhs"].transform("median")
    df["pct_below_median"] = ((df["peer_median"] - df["annual_salary_lakhs"]) / df["peer_median"]) * 100

    flagged = df[df["pct_below_median"] > THRESHOLD_PCT].copy()
    flagged = flagged.sort_values("pct_below_median", ascending=False)

    # Also compute a gender-gap view per role+level (useful summary stat)
    gender_gap = (
        df.groupby(["role", "level", "gender"])["annual_salary_lakhs"]
        .mean()
        .unstack("gender")
    )

    return df, flagged, gender_gap


def summarize_for_llm(flagged: pd.DataFrame) -> list[dict]:
    """Convert flagged rows into a compact structure to hand to the LLM."""
    records = []
    for _, row in flagged.iterrows():
        records.append({
            "employee_id": row["employee_id"],
            "role": row["role"],
            "level": row["level"],
            "gender": row["gender"],
            "location": row["location"],
            "salary_lakhs": row["annual_salary_lakhs"],
            "peer_median_lakhs": round(row["peer_median"], 2),
            "pct_below_median": round(row["pct_below_median"], 1),
        })
    return records


if __name__ == "__main__":
    df, flagged, gender_gap = detect_outliers("hr_data.csv")

    print(f"Total employees analyzed: {len(df)}")
    print(f"Flagged as pay outliers (>{THRESHOLD_PCT}% below peer median): {len(flagged)}\n")

    print(flagged[["employee_id", "role", "level", "gender", "location",
                    "annual_salary_lakhs", "peer_median_lakhs" if "peer_median_lakhs" in flagged else "peer_median",
                    "pct_below_median"]].to_string(index=False))

    records = summarize_for_llm(flagged)
    with open("flagged_employees.json", "w") as f:
        json.dump(records, f, indent=2)

    print(f"\nSaved {len(records)} flagged records -> flagged_employees.json")
