---
id: T024
type: task
owner: tech-1
status: superseded
superseded_by: [T136]
stream: 4
feeds: [2, 5, 6]
assigned_by: tech-pm
links: [T023, D017, D019, I-502]
updated: 2026-11-15
---
# T024: Mastery evaluation: understand it properly and say how to reach full marks (15%)

> **Superseded on 2 Dec 2026 by [T136](T136-decision-packet-for-levels-proof-and-review-timing.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Rubric row** (`docs/PS.md` section 7): *Can the system determine whether the target skill was acquired? Is the diagnostic short and adaptive, are generated questions and grading reliable, and is mastery based on tested evidence?*

**What:** after T023, study how mastery works today and write a proposal for what to change so a judge can score it 15 out of 15. Start with:
- Belief per topic and the proof rule: `experiments/prototype_1/kt_engine.py` (Beta buckets, HMM, gates), `kt_bench.py`, `kt_variants.py`; D017 and D019 for the rule in use and why.
- The diagnostic: how short is it, is it adaptive, does it stop early when sure?
- Questions and grading: where questions come from (graph, generated), who checked the answer keys, what code grades and what it does not (written and multi-part answers record no evidence today; see the known gaps in `prototype/README.md`).
- "Shown answers don't count as evidence": confirm it holds everywhere.

**Output:** a report in your own words and your own format, in one file `ops/insights/I-5xx-mastery-report.md`: what you understood, what you would change and why, and what you tried. No fixed template. Do the small experiments you think are worth it, and say what each showed, even if it failed. If you propose cutting something, say what it costs and saves.

**Done when** the insight file is on main and tech-pm and tech-lead have each read it. Turn the top changes into tasks after they say yes. Do not edit `experiments/prototype_1` yourself; it is stream 5's path (file a task to tech-2).

**Rules that bind:** keep the PS section 5 limits (the only outbound call is the LLM provider through LiteLLM). The model words things; grading and proof stay code.

## Notes

- 2026-11-15 (tech-pm): assigned. Do T023 first, then this.
