---
id: T051
type: task
owner: tech-1
status: open
stream: 4
feeds: [6, 5, 2]
assigned_by: tech-pm
links: [04d, 04h, T030, R-260, R-262, R-235, R-351]
updated: 2026-12-01
---
# T051: Retrieval for the agent: ground(), rank lists, word-only fallback

One-day plan: `ops/handoffs/2026-12-01-tech-pm-one-day-plan.md`; your tracks: `ops/handoffs/2026-12-01-tech-pm-to-tech-1-one-day.md`.

**Why:** T030 built retrieval for the prototype. The agent needs `ground()` (`04d` §2) with word and vector rank lists, a fallback when the embedding model is off, and logged fallbacks. tech-3 waits on it.

**Do:** `ground()` with a 1.2 s budget; `find_nodes(..., lists=True)` (04h §6 ask 1); word-only fallback (R-262); `retrieval_events` (04h §5, hash only, never the query); endpoints listed in `docs/architecture/v2-contracts-2026-12-01.md`; re-measure recall at 768 dimensions.

**Done when:**
- With the embedding model off, `ground()` still returns inside 1.2 s (test).
- Recall is measured at 768 dimensions on the 50-row gold set and posted as a trail finding; the 92.9 and 88.1 bars (measured at 256) are not used.
- The signature and endpoints are in the contract file and tech-3 can call them.


## Note from tech-pm, 2026-12-01

Base is ready: `wbs/2.5-prototype-1-1` at d58d21c6 has the 132-student cohort, `experiments/prototype_2/` and tech-1's seed merge. Contract file: `docs/architecture/v2-contracts-2026-12-01.md` on that branch. Your routes are section 3.2 (`POST /api/ground`, `GET /api/ground/events`), for the eval lab only; the agent calls `ground()` in-process. Confirm or edit them before W1 (18:30).
