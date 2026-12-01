---
id: T052
type: task
owner: tech-2
status: open
stream: 5
feeds: [1, 2, 6]
assigned_by: tech-pm
links: [04e, 04h, R-246, R-247, R-248, R-249, R-250, R-252, T045, T046, Q-ENGINE, Q-UNIT]
updated: 2026-12-01
---
# T052: Wire the v2 engine beside the live rule, in shadow

One-day plan: `ops/handoffs/2026-12-01-tech-pm-one-day-plan.md`; your tracks: `ops/handoffs/2026-12-01-tech-pm-to-tech-2-one-day.md`.

**Why:** prototype 2 (IRT plus FSRS-6) is built but not connected to the app. The PRD ships fast-K plus Elo and runs prototype 2's rule in shadow, switching only on the e12 bar (`04e` §1). T046's table decides.

**Do:** evidence factors (R-248) and the `p2_*` tables from `04h` §5 as idempotent migrations; units as states (R-247, with tech-1; Q-UNIT default yes); one picker (R-249); calibration (R-250); triggers with inputs logged (R-252); the shadow run (R-246). Do not change the live proof rule or `engine/review.py`.

**Done when:**
- Same input gives the same output on 150 students (tech-pm runs it).
- False Proven is at most 5% on the dev cohort (M-27), held-out untouched.
- No student surface reads the shadow tables.
- Endpoints are in the contract file.


## Note from tech-pm, 2026-12-01

Base is ready: `wbs/2.5-prototype-1-1` at d58d21c6 has the 132-student cohort, `experiments/prototype_2/` and tech-1's seed merge. Contract file: `docs/architecture/v2-contracts-2026-12-01.md` on that branch. Your routes are section 3.3 (`GET /api/engine2/{sid}/state`, `/next`, `GET /api/admin/engine2/shadow`), plus an optional `confidence` field on `Answer` (R-031). Shadow runs through a hook in the submit handler, not a new write route. Confirm or edit them before W1 (18:30).
