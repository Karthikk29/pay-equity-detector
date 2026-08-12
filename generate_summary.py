"""
LLM Executive Narrative & Remediation Assistant.

Takes flagged pay-equity records and generates tailored plain-English summaries,
manager 1-on-1 talking points, or compliance audit memos using Claude AI.
"""

import json
import os

FLAGGED_PATH = "flagged_employees.json"

PROMPTS = {
    "executive": """You are a senior compensation analyst. You will be given a list of employees flagged for pay equity anomalies and unexplained disparities. Write a concise, plain-English summary (120-180 words) for the Head of People/CEO. Highlight patterns (role, level, gender skew, performance), state the financial impact, and provide one clear strategic recommendation. Write in a clean, executive prose style without markdown headers.""",

    "manager_talking_points": """You are an HR Business Partner assisting people managers with compensation adjustment conversations. Based on the flagged employee data, generate 3 clear, empathetic talking points a manager can use during a 1-on-1 meeting to explain a market equity salary adjustment. Focus on market benchmarking, merit recognition, and career progression.""",

    "compliance": """You are an Enterprise Pay Transparency Compliance Auditor. Review the flagged compensation data and draft a formal 1-page Compliance Memo outlining legal pay equity risk areas, statistical gap significance, and required remediation steps for board review."""
}

SYSTEM_PROMPT = PROMPTS["executive"]


def build_user_prompt(flagged_records: list[dict], mode: str = "executive") -> str:
    return (
        f"Mode: {mode.upper()}\n"
        "Here are the flagged employee compensation records (figures in INR Lakhs/year):\n\n"
        + json.dumps(flagged_records, indent=2)
    )


def call_claude(system_prompt: str, user_prompt: str) -> str:
    import urllib.request

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")

    payload = json.dumps({
        "model": "claude-sonnet-4-6",
        "max_tokens": 500,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }).encode()

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read())
    return "".join(block["text"] for block in data["content"] if block["type"] == "text")


if __name__ == "__main__":
    if os.path.exists(FLAGGED_PATH):
        with open(FLAGGED_PATH) as f:
            flagged = json.load(f)
    else:
        flagged = []

    user_prompt = build_user_prompt(flagged, mode="executive")

    if os.environ.get("ANTHROPIC_API_KEY"):
        summary = call_claude(PROMPTS["executive"], user_prompt)
        print("=== Live AI-Generated Executive Summary ===\n")
        print(summary)
    else:
        print("ANTHROPIC_API_KEY not set — showing sample executive summary output.\n")
        print("--- SAMPLE EXECUTIVE BRIEF ---")
        print(
            "Analysis of current compensation cycles reveals 8 employees flagged for statistically "
            "unexplained pay disparities, with a notable concentration among senior female leaders "
            "at Level L4 (6 of 8 cases). Despite achieving performance ratings above 4.0, these "
            "individuals are paid 14% to 19% below their role and experience cohort benchmarks. "
            "This creates both retention risk and compliance exposure ahead of annual reviews. "
            "We recommend allocating an estimated INR 15 Lakhs in targeted equity adjustments "
            "prior to the upcoming appraisal cycle to achieve 100% cohort parity."
        )
