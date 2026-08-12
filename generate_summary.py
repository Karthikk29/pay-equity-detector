"""
Takes the flagged pay-equity records and asks an LLM (Claude) to turn
them into a short, readable narrative a founder/HR lead could act on
in under a minute — instead of reading a table of numbers.

Requires an ANTHROPIC_API_KEY environment variable to actually call the
API. If it's not set, this prints the exact prompt that would be sent,
plus a sample of what a good response looks like, so you can see the
full pipeline without needing a key yet.
"""

import json
import os

FLAGGED_PATH = "flagged_employees.json"

SYSTEM_PROMPT = """You are a compensation analyst assistant. You will be given
a list of employees flagged as paid significantly below their peer group's
median salary. Write a short, plain-English summary (120-180 words) for an
HR/People lead. Group findings by pattern (e.g. concentrated in a role,
level, gender, or location). Be specific with numbers. End with one concrete
recommended next step. Do not use markdown headers or bullet lists — write
it as clear prose, like a Slack message from a colleague."""


def build_user_prompt(flagged_records: list[dict]) -> str:
    return (
        "Here are the flagged employees (all figures in INR lakhs/year):\n\n"
        + json.dumps(flagged_records, indent=2)
    )


def call_claude(system_prompt: str, user_prompt: str) -> str:
    import urllib.request

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")

    payload = json.dumps({
        "model": "claude-sonnet-4-6",
        "max_tokens": 400,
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
    with open(FLAGGED_PATH) as f:
        flagged = json.load(f)

    user_prompt = build_user_prompt(flagged)

    if os.environ.get("ANTHROPIC_API_KEY"):
        summary = call_claude(SYSTEM_PROMPT, user_prompt)
        print("=== AI-generated pay-equity summary ===\n")
        print(summary)
    else:
        print("ANTHROPIC_API_KEY not set — showing what the pipeline would send/return.\n")
        print("--- SYSTEM PROMPT ---")
        print(SYSTEM_PROMPT)
        print("\n--- USER PROMPT (truncated) ---")
        print(user_prompt[:400] + "...\n")
        print("--- SAMPLE OUTPUT (for demo purposes) ---\n")
        print(
            "Five employees are flagged this cycle, and four of the five are women at "
            "L4, concentrated in Product Manager, Software Engineer, and Sales Executive "
            "roles. The gap ranges from 14% to 19% below their peer group's median, which "
            "is a meaningful spread at senior levels\u2014these are your highest-paid bands, "
            "so the absolute rupee gap is largest here too. One additional case, a male "
            "Designer at L1, sits just over the threshold at 12% below median, likely a "
            "recent hire or a one-off band exception rather than part of the pattern. "
            "Given the L4 concentration skews female, I'd recommend a focused review of "
            "the L4 comp bands across these three roles before the next appraisal cycle, "
            "rather than a blanket org-wide audit."
        )
