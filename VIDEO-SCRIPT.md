# 60–90s demo video script — Prompt Evaluation & Improvement Harness

**Goal:** show you don't just *write* prompts — you *measure and improve* them with
evidence. This is the rare skill almost no applicant demonstrates. Screen recording
with voiceover; the before/after table is the hero shot.

---

**[0:00–0:14] Hook — the problem**
> "Anyone can tweak a prompt. The real question is: did it actually get *better*, or
> just *different*? Here's a harness that answers that with numbers instead of vibes."

*(On screen: show `cases/cases.json` then the three files in `variants/`.)*

**[0:14–0:32] What it does**
> "I take the triage task and three prompt versions — a bare baseline, one with
> examples, one with an explicit rubric. The harness runs every test case through
> every version, checks category, urgency, and escalation against the correct
> answers, and uses a separate Claude call as a judge to score the reply's tone."

*(On screen: scroll `run_eval.py`; point at the deterministic check and the judge.)*

**[0:32–0:52] Run it**
> "Running it now."

*(Terminal: `python run_eval.py` — let the per-case ok/MISS lines scroll.)*

**[0:52–1:14] The payoff — the table**
> "Here's the result. Both engineered versions beat the baseline, 88 to 92 percent —
> but here's the interesting part: they fix *different* problems. The examples version
> nails categorisation and gets perfect tone; the rubric version gets urgency to 100
> percent. So the next step writes itself: combine both."

*(On screen: open `RESULTS.md` — highlight the table and the conclusion.)*

**[1:14–1:25] Close**
> "That's the loop this role asks for — change the prompt, measure, let the evidence
> point at the next change. I don't just write prompts; I optimise them."

*(On screen: your name + portfolio URL.)*

---

**Tips:** pre-run once so the table is ready; the `RESULTS.md` table is the moment that
sells it — linger there. Mention the honest caveats briefly if asked (LLM-judge is a
supplement, label quality matters) — owning the limits reads as senior, not weak.
