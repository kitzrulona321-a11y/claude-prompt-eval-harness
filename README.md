# Prompt Evaluation & Improvement Harness

*A Claude prompt-engineering tool — by Kitz Rulona*

> Takes the Demo 1 service-triage task, runs realistic automotive messages through
> **competing prompt versions**, scores the outputs, and produces a **before/after
> comparison** — so a prompt change can be *proven* to improve performance, not just
> change it. This is the "analyze outputs and continuously improve" responsibility,
> made into a repeatable tool.

## Why this exists

The triage prompt works — but when I tweak it, is it getting *better*, or just
*different*? Vibes can't answer that. This harness answers it with evidence: change
the prompt, re-run, read the delta.

## How it works

```
cases/cases.json   (labelled automotive messages: expected category/urgency/escalate)
variants/*.txt     (competing system prompts: v1 baseline, v2 +examples, v3 +rubric)
        │
        ▼
run_eval.py  ──for each variant × case──►  Claude  →  {category, urgency, escalate, reply}
        │
        ├─ deterministic score: did category / urgency / escalate match the label?
        └─ LLM-as-judge: a separate Claude call scores reply tone & helpfulness 1–5
                          against a fixed rubric (prompts/judge.txt)
        ▼
results.csv (per-case detail)   +   RESULTS.auto.md (table)   +   RESULTS.md (curated readout)
```

## The three variants (a real, explainable progression)

- **`v1-baseline`** — a minimal prompt: role, the fields, "write a reply". No examples,
  no rubric.
- **`v2-with-examples`** — baseline + two few-shot examples (a routine booking and a
  safety case).
- **`v3-with-rubric`** — baseline + an explicit category/urgency/escalation rubric and
  brand-voice rules.

## Results (summary)

| Variant | Category | Urgency | Escalate | Overall | Tone | Help |
|---|---|---|---|---|---|---|
| v1-baseline | 75% | 88% | 100% | 88% | 4.6 | 4.8 |
| v2-with-examples | 88% | 88% | 100% | **92%** | **5.0** | 4.8 |
| v3-with-rubric | 75% | **100%** | 100% | **92%** | 4.9 | 4.5 |

Both engineered variants beat the baseline, and they fix *different* failure modes
(examples → category + tone; rubric → urgency). Full analysis and honest caveats in
[RESULTS.md](RESULTS.md).

## Run it

```bash
python run_eval.py             # all cases x all variants, with the LLM-judge pass
python run_eval.py --no-judge  # deterministic scoring only (faster / cheaper)
```

No API key needed if Claude Code is installed (uses `claude -p`, pinned to a
standard-context model for the Pro plan). For API mode: copy `.env.example` to
`.env`, add a key, `pip install -r requirements.txt`.

## Extend it

- **Add a test case:** append an object to `cases/cases.json` with `message` and an
  `expect` block (`category`, `urgency`, `escalate`). Prefer unambiguous labels.
- **Add a prompt variant:** drop a new `variants/vN-name.txt`. It must instruct the
  model to return `{category, urgency, escalate, reply}`. Re-run — it appears in the
  table automatically.

## Methodology — honest limits

- **Deterministic vs judged:** category/urgency/escalate are checked against the
  expected labels (objective). Tone/helpfulness are scored by an LLM judge against a
  fixed rubric — directionally useful, not ground truth, and it skews lenient. Treat
  the judge as a supplement, not a verdict.
- **Label quality matters:** one ambiguous case (overheating → "booking" vs "other")
  penalises every variant equally; see RESULTS.md. A noisy test set gives noisy
  conclusions — curating the cases is part of the job.
- **Sample size:** 8 cases demonstrates the method; production would use far more.
