# Results — Prompt Evaluation Harness

Target: the service-triage prompt. **3 variants × 8 cases.** Category / urgency /
escalate are scored against expected labels; tone / helpfulness are scored 1–5 by
an LLM judge against a fixed rubric. (Numbers below from a live `claude -p` run;
re-running writes a fresh table to `RESULTS.auto.md`.)

| Variant | Category | Urgency | Escalate | Overall (3 fields) | Avg tone | Avg help |
|---|---|---|---|---|---|---|
| `v1-baseline` | 75% | 88% | 100% | **88%** | 4.6 | 4.8 |
| `v2-with-examples` | 88% | 88% | 100% | **92%** | **5.0** | 4.8 |
| `v3-with-rubric` | 75% | **100%** | 100% | **92%** | 4.9 | 4.5 |

## Readout

Both engineered variants beat the baseline on overall label accuracy (**88% →
92%**), but **no single variant dominates** — which is exactly the kind of finding
this harness exists to surface:

- **v1 (baseline)** — weakest overall. It misread urgency on the routine oil-change
  (case 1: "low" instead of "medium") and miscategorised both safety messages
  (cases 5 & 8) as "complaint". Replies were fine but slightly flatter (tone 4.6).
- **v2 (+ few-shot examples)** — best category accuracy (88%) and **perfect tone
  (5.0)**. The worked brakes example taught it that a safety message is a "booking",
  fixing case 5. It still inherited the baseline's "low vs medium" urgency slip on
  case 1.
- **v3 (+ explicit rubric)** — **perfect urgency (100%)**: the rule "a normal booking
  is medium urgency" fixed case 1. But without a worked example it slipped back on
  case 5's category, and replies were marginally more procedural (helpfulness 4.5).

**Conclusion & next step:** examples and a rubric fix *different* failure modes —
examples nail categorisation and tone, the rubric nails urgency. The obvious
improvement is a **v4 that combines both** (worked examples *and* the explicit
rubric), which should capture v2's category/tone and v3's urgency at once. That is
the whole point: change the prompt, measure, and let the evidence point at the next
change — instead of guessing.

## Honest caveats (methodology)

- **One ambiguous label.** Case 8 (overheating — "what should I do?") is counted as a
  category miss for all three variants because the test set labels it "booking", but
  "other" is just as defensible. It's an ambiguous label, not a model error — it
  lowers every variant's category score equally, so the *comparison* still holds, but
  a clean eval set would relabel or split it. (A noisy test set produces noisy
  conclusions.)
- **LLM-as-judge limits.** Tone/helpfulness come from a single Claude call per reply
  against a fixed rubric. They are directionally useful, not ground truth: the judge
  skews lenient here (most replies scored 4–5), so don't read the averages to 0.1
  precision. The deterministic category/urgency/escalate metrics are the objective
  core; the judge is a supplement for the fuzzy criteria that have no single right
  answer.
- **Small sample.** 8 cases is enough to demonstrate the method and catch clear
  regressions; a production eval would use dozens to hundreds and report per-case
  diffs on every prompt change.
