---
id: T060
type: task
owner: tech-2
status: open
stream: 5
feeds: [2]
assigned_by: tech-pm
links: [R-050, D009, T055]
updated: 2026-12-01
---
# T060: The engine gets a nearer-exam sprint lever

tech-pm's lever suite (R-050, `evals/metamorphic/`, on `wbs/2.5-prototype-1-1`) checks "a nearer exam → sprint" on all 132 dev students. The v1 engine has no exam date and no sprint, so the suite reports this lever as not implemented today.

**Do (smallest version):** add an exam date (or days to exam) to `StudentProfile` (`experiments/prototype_1/schemas.py`); add `Orchestrator.exam_near(sid, days)`, modelled on `reject_course`, that sets it and replans; when 10 days or fewer remain, the week is marked `sprint` with core cards only, as `evals/events.yaml` ADP case `exam_near` (`propose_sprint`) expects. In engine v2 (`prototype/api/engine2/`) if that is where it fits better.

**Done when:** `python -m evals --suite metamorphic` shows `nearer_exam` checked (not "not implemented") and passing on the dev students. The suite's checker turns on by itself once the hook exists.
