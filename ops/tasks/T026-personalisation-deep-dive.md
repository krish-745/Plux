---
id: T026
type: task
owner: tech-3
status: superseded
superseded_by: [T136]
stream: 7
feeds: [1, 2, 5]
assigned_by: tech-pm
links: [T023, D017, I-502, T025]
updated: 2026-11-15
---
# T026: Personalisation: understand it properly and say how to reach full marks (15%)

> **Superseded on 2 Dec 2026 by [T136](T136-decision-packet-for-levels-proof-and-review-timing.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Rubric row** (`docs/PS.md` section 7): *Does the plan reflect the student's skills, gaps, goal and preferences, weighing evidence by its reliability? Is it valid against all constraints and realistic for the semester calendar and weekly time? Does it recommend only courses that exist in the knowledge base, citing course codes?*

**What:** after T023, study how a plan is built for one student and why it differs from another's: `experiments/prototype_1/PERSONALISATION_PIPELINE.md` first, then `schemas.py` (the profile), `realdata.py`, `ordinance.py` and `verify.py` (rules and the independent verifier), `macro.py` (semester plan) and `micro.py` (week). Compare two dissimilar students in the prototype (for example S028 and a second goal) and write down which inputs changed which parts of the plan.

Check in particular:
- Evidence weighting: are grades, self-report and interest weighed by reliability? How are conflicting signals handled (the PS asks us to define this)?
- Preferences: which are used, which are only collected?
- Validity: does `verify_plan` cover every rule, and does the weekly plan fit the hours the student gave?
- Course codes: can the plan name a course that is not in the knowledge base? Is every recommendation cited?
- Goals with no topic map yet (the designer goal in the prototype): what does a judge see?

**Output:** a report in your own words and your own format, in one file `ops/insights/I-5xx-personalisation-report.md`: what you understood, what you would change and why, and what you tried. No fixed template. Do the small experiments you think are worth it, and say what each showed, even if it failed. If you propose cutting something, say what it costs and saves.

**Done when** the insight file is on main and tech-pm and tech-lead have each read it. Do not edit `experiments/prototype_1` (stream 5) or the graph (stream 4); file a task to the owner for any change there.

**Rules that bind:** recommend only from the knowledge base; no student names or roll numbers in the note.

## Notes

- 2026-11-15 (tech-pm): assigned. Do T023 first, then this. Stream 7 starts about 17 Nov (`ops/status.md`); this is research, so it can start now.
