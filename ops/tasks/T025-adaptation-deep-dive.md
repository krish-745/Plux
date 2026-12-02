---
id: T025
type: task
owner: tech-2
status: superseded
superseded_by: [T136]
stream: 5
feeds: [2, 4, 6]
assigned_by: tech-pm
links: [T023, D017, D019, I-502, T020]
updated: 2026-11-15
---
# T025: Adaptation: understand it properly and say how to reach full marks (15%)

> **Superseded on 2 Dec 2026 by [T136](T136-decision-packet-for-levels-proof-and-review-timing.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Rubric row** (`docs/PS.md` section 7): *Does the system appropriately change the plan over multiple semesters based on behaviour, goal changes, interest-evidence mismatch and student overrides (e.g. rejecting a recommended course), and explain the trade-offs? Does it say clearly when a request is not possible and offer the best valid option? Does it move the student toward the goal efficiently, without redundant content?* The PS also asks for simulated personas: the same persona after a strong versus a weak mid-semester quiz ("Demonstrating adaptation").

**What:** after T023, take each clause of the rubric row and trace it through the code: `triggers.py` (what fires a change), `orchestrator.py` (the one re-plan per block), `micro.py` (weekly plan, remediation), `macro.py` (multi-semester solver and minimal conflicts for impossible requests), `narrate.py` (explaining the change). Run the cases in `evals/sim` and `evals/cohort` and read what the plan did.

Check in particular:
- Goal change, student override (rejecting a course), interest-evidence mismatch: is each one a trigger, and can a judge see it?
- "Not possible": does the app say so and offer the best valid option?
- Efficiency: does a student with proof skip content? Is anything redundant?
- Multi-semester: does a change in semester 2 carry into 3 and 4?

**Output:** a report in your own words and your own format, in one file `ops/insights/I-5xx-adaptation-report.md`: what you understood, what you would change and why, and what you tried. No fixed template. Do the small experiments you think are worth it, and say what each showed, even if it failed. If you propose cutting something, say what it costs and saves.

**Done when** the insight file is on main and tech-pm and tech-lead have each read it. You own `experiments/prototype_1`, so after a yes you may build the top change on your branch behind a setting, so evals can compare.

**Rules that bind:** plans and changes come from code, the model only words them; every number the model writes is checked against the plan.

## Notes

- 2026-11-15 (tech-pm): assigned. Do T023 first, then this.
