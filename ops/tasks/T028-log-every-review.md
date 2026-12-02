---
id: T028
type: task
owner: tech-2
status: superseded
superseded_by: [T137]
stream: 5
feeds: [2, 7]
assigned_by: tech-2
links: [I-505, T020, T018]
updated: 2026-11-16
---
# T028: Log every review so a fitted memory model is possible later

> **Superseded on 2 Dec 2026 by [T137](T137-daily-review-and-calibration.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** I-505 found that a fitted retention model cannot be built, or judged, from the logs a ladder produces unless they carry the right fields, and we have none from real students yet. The pilot is the only chance to get them.

**What:** for every revision answer, record: card and leaf, item id, `at`, passed, the grade bucket (see below), the gap in days since the last assessed evidence, the rung and due date the scheduler used, and the "bucket level" it would have shown at that moment. Keep it append-only and separate from the plan. Check first what `engine.types.Evidence` and the stream-2 event schema already hold, and add only what is missing; a field in another stream's path is a request to its owner, not an edit.

Open question for tech-pm: do events already carry `time_spent_mins` and `expected_time_mins` (the I-502 handoff says so)? If yes, reuse them.

**Done when:** a test replays one simulated student's reviews from the log alone and reproduces the due dates `schedule_review` gave; the log carries every field above; I-505's tuner code (`experiments/retention/memory.py`) can read it with no change to its replay function.

**Not in scope:** fitting anything, changing the ladder, or the Revision block itself (needs the leads, see I-505).

Note: the grade bucket is pass/fail now. A 4-grade scale (again, hard, good, easy) is what FSRS expects; decide it with tech-pm before the pilot or the fitted model starts with half its inputs.
