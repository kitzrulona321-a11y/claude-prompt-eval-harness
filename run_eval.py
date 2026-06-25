"""
Prompt Evaluation & Improvement Harness.

Runs every test case through every prompt variant, scores the outputs, and writes
a before/after comparison — so a prompt change can be proven to *improve*
performance, not just change it.

Scoring is two-part:
  * Deterministic  — did category / urgency / escalate match the expected label?
    (No model needed; this is the objective core.)
  * LLM-as-judge   — a separate Claude call scores reply tone & helpfulness 1-5
    against a fixed rubric (for the fuzzy criteria that have no single right answer).

Target task: the Demo 1 service-triage prompt. Variants live in /variants.

Usage:
    python run_eval.py            # all cases x all variants -> RESULTS.md + results.csv
    python run_eval.py --no-judge # skip the LLM-judge pass (deterministic only, faster/cheaper)
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from claude_client import ClaudeClient

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = Path(__file__).parent

GEN_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ["booking", "quote", "parts", "complaint", "other"]},
        "urgency": {"type": "string", "enum": ["low", "medium", "high"]},
        "escalate": {"type": "boolean"},
        "reply": {"type": "string"},
    },
    "required": ["category", "urgency", "escalate", "reply"],
    "additionalProperties": False,
}

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "tone": {"type": "integer"},
        "helpfulness": {"type": "integer"},
        "comment": {"type": "string"},
    },
    "required": ["tone", "helpfulness", "comment"],
    "additionalProperties": False,
}


def load_cases() -> list[dict]:
    return json.loads((HERE / "cases" / "cases.json").read_text(encoding="utf-8"))


def load_variants() -> dict[str, str]:
    variants = {}
    for path in sorted((HERE / "variants").glob("*.txt")):
        variants[path.stem] = path.read_text(encoding="utf-8")
    return variants


def judge_reply(client: ClaudeClient, message: str, reply: str) -> dict:
    judge_prompt = (HERE / "prompts" / "judge.txt").read_text(encoding="utf-8")
    user = f"Customer message:\n{message}\n\nReply to evaluate:\n{reply}"
    return client.complete_json(system=judge_prompt, user=user, schema=JUDGE_SCHEMA)


def run(use_judge: bool = True) -> None:
    client = ClaudeClient()
    cases = load_cases()
    variants = load_variants()
    print(f"[mode: {client.mode}]  {len(variants)} variants x {len(cases)} cases"
          f"{' + judge' if use_judge else ''}\n")

    rows = []          # per (variant, case) detail for the CSV
    summary = {}       # per-variant aggregates

    for vname, vprompt in variants.items():
        agg = {"cat": 0, "urg": 0, "esc": 0, "tone": 0, "help": 0, "n": 0, "judged": 0}
        for case in cases:
            gen = client.complete_json(
                system=vprompt,
                user=f"Customer message:\n{case['message']}",
                schema=GEN_SCHEMA,
            )
            exp = case["expect"]
            cat_ok = gen.get("category") == exp["category"]
            urg_ok = gen.get("urgency") == exp["urgency"]
            esc_ok = gen.get("escalate") == exp["escalate"]
            agg["cat"] += cat_ok; agg["urg"] += urg_ok; agg["esc"] += esc_ok; agg["n"] += 1

            tone = help_ = None
            if use_judge:
                j = judge_reply(client, case["message"], gen.get("reply", ""))
                tone, help_ = j.get("tone"), j.get("helpfulness")
                agg["tone"] += tone or 0; agg["help"] += help_ or 0; agg["judged"] += 1

            rows.append({
                "variant": vname, "case_id": case["id"],
                "category": gen.get("category"), "category_ok": cat_ok,
                "urgency": gen.get("urgency"), "urgency_ok": urg_ok,
                "escalate": gen.get("escalate"), "escalate_ok": esc_ok,
                "tone": tone, "helpfulness": help_,
            })
            mark = "ok" if (cat_ok and urg_ok and esc_ok) else "MISS"
            print(f"  {vname:18} case {case['id']}: {mark}"
                  + (f"  tone={tone} help={help_}" if use_judge else ""))
        summary[vname] = agg

    _write_csv(rows)
    _write_results(summary, cases, use_judge)
    print(f"\nWrote results.csv and RESULTS.auto.md  (curated write-up lives in RESULTS.md)")


def _pct(n, d):
    return f"{round(100 * n / d)}%" if d else "—"


def _write_csv(rows: list[dict]) -> None:
    fields = ["variant", "case_id", "category", "category_ok", "urgency",
              "urgency_ok", "escalate", "escalate_ok", "tone", "helpfulness"]
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def _write_results(summary: dict, cases: list[dict], use_judge: bool) -> None:
    n = len(cases)
    lines = ["# Results — Prompt Evaluation Harness", "",
             f"_Target: the service-triage prompt. {len(summary)} variants × {n} cases. "
             "Category / urgency / escalate are scored against expected labels; "
             "tone / helpfulness are scored 1–5 by an LLM judge against a fixed rubric._", ""]
    header = "| Variant | Category | Urgency | Escalate | Overall (3 fields)"
    sep = "|---|---|---|---|---|"
    if use_judge:
        header += " | Avg tone | Avg help"
        sep += "---|---|"
    lines.append(header + " |")
    lines.append(sep)
    for v, a in summary.items():
        overall = _pct(a["cat"] + a["urg"] + a["esc"], 3 * a["n"])
        row = f"| `{v}` | {_pct(a['cat'], a['n'])} | {_pct(a['urg'], a['n'])} | {_pct(a['esc'], a['n'])} | {overall}"
        if use_judge and a["judged"]:
            row += f" | {a['tone']/a['judged']:.1f} | {a['help']/a['judged']:.1f}"
        lines.append(row + " |")
    lines += ["", "_Auto-generated table from the latest run. The curated readout "
              "(which variant won and why) lives in RESULTS.md._"]
    (HERE / "RESULTS.auto.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    run(use_judge="--no-judge" not in sys.argv)


if __name__ == "__main__":
    main()
