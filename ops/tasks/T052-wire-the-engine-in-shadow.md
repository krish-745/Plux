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

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T054](T054-contracts-freeze-and-daily-integration.md) pin, [T057](T057-adobe-cases-data-behind-the-plan.md) bank and [T045](T045-levels-are-tested-not-guessed.md)/[T046](T046-review-timing-fsrs-vs-irt-vs-fastk-vs-ladder.md) approved seams, don't wait to build safe shadow

**Prove the evidence path and run v2 in shadow**

**Rows:** R-023 R-025 R-030 R-031 R-130 R-136 R-233 R-246 R-247 R-248 R-249 R-250 R-252 R-254. **Owner:** tech-2. Tech lead and product lead approve live rule, unit choice, grade/coverage meaning, shadow promotion; T045 settles levels.
- Goal/boundary: one trusted event yields one checked state transition and a useful next item. Reuse branch-merged `experiments/prototype_2` as shadow, not the active planner; existing base imports prototype 1 (`prototype/api/engine.py:19–26`). D019 proposed vs R-025/R-246 fast-K: no live switch without signed rule ID. Code grades checkable answers, preserves proof provenance and assigns next action; model never mints verdicts.
- Paths/base: stream 5 `experiments/*`, `engine/*`, `prototype/api/engine2/*` and only approved active submit hook at T054; T047/T057 item tags/families, T045/T046; T055 independent eval. Keep readiness denominator/coverage semantics as separate approved product choice (R-229); disclose bank coverage changes, no capability gained from removing items.
- Check B→S: replay a fixed batch with `n/a` fields logged; named evidence factors, same target and source across twins, normalized 3 skill weights sum to 1 and update each unit once, order independent; unit eligibility/hash, max 6 skills and minimum bank size per R-130. Correct confidence pair changes weight, neither confidence alone nor note/hint/repeat/aggregate/guess creates proof. Picker determinism on 120 dev (cohort gate resolved in T055), proves only eligible recent-unseen/released inputs, excludes fig/item/family exposure and saved answer; empty set yields reason; one-item unit stays not checkable. CUSUM, gaps and due triggers show inputs; explicit pause suppresses; plan score names factors, tied cases compare opens; calibration replay and no percentile at four calibrated items; confirm Q-PCT scope before showing percentile. Run same event live and shadow; shadow writes no student-facing decisions, recorded both, e12 both cohorts ≤5% false Proven and checks/proof ≤ arm c before promotion. Try asymmetric fast guessing, missing signals, duplicate event and planted invalid item as independent non-pass controls.
- Handoff: Mastery/Adaptation. Return live/shadow policy IDs, result and confidence/eligibility reasons, immutable event, coverage and fixture report to T056/T065. Fallback do read-only shadow and deterministic safety replays without live-policy change.

## Learning-loop eval note (2026-12-02)

`codex/prd-v2-learning-loop` at `1a3444c2` compares the same 62 learner, prerequisite, and goal-switch cases across the released bank and staged drafts. The full candidate reached proof plus a fresh due review for 32 learners under perfect answers. Of 339 original holds cleared, 264 still had another prerequisite, 73 were deferred, and two were scheduled in the immediate replan. These counts measure reachability. For shadow evaluation, keep false Proven, release trust, fresh evidence, and actual scheduled progression as separate metrics.

The 688-draft replay preserved those 62-case proof and scheduling results. In a separate three-case trial at `6259b78e`, checking C structs as a second prerequisite moved scheduled dependents from zero after first proof to 19 with stock selection and 20 with fresh eligible selection. That trial still needs cumulative study-time and due-review accounting before drawing scheduling or release conclusions.
