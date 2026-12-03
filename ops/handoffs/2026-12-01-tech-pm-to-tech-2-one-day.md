# Handoff to tech-2: your tracks for the one-day build (tech-pm, 2026-12-01)

Read `2026-12-01-tech-pm-one-day-plan.md` first. Your stream is 5 (algorithms: mastery, adaptation, personalisation). Your paths: `app/planner/*`, `app/validator/*`, `experiments/prototype_2/*`, and the lane folder `prototype/api/engine2/` for everything you add to the app (one `include_router` line in the shared app file; tech-pm resolves conflicts there). Branch from the base `wbs/2.5-prototype-1-1` **after tech-pm's step zero is pushed**: step zero merges `wbs/2.2-cohort-150` (the 132 dev and 30 held-out students) and `wbs/5.1-research` (your `experiments/prototype_2/`) into the base, and the base has neither today. Until then, run Track A from your own `wbs/5.1-research` checkout. Trail #3. Tasks already on main: T043, T044, T045, T046. New: T052.

## Track A: the engine comparison (T046, T045). Start it first and let it run in the background.
- Your simulations are slow and independent of everyone else, so start them in the first hour and write code while they run.
- T046: fixed ladder, FSRS-6 defaults, FSRS fitted, a guarded mix, and the proof rules (plain bar plus Elo, fast-K, prototype 2) on the 132 dev profiles, three seeds, held-out untouched. Report false Proven, recall above 0.85 and 0.70, reviews per week.
- T045: the level sweep (passes per level, hard passes for Advanced, band cut-offs) on the same harness.
- **This table is the Q-ENGINE answer.** Default if it is not in by the second window: fast-K plus Elo ships, prototype 2's rule stays in shadow (the PRD's own default in `04e` §1).
- Write results into `ops/insights/` and say plainly they come from simulated students.

## Track B: wire the engine (T052, R-246 to R-252, R-247 with tech-1)
- Order: evidence factors (R-248) and the `p2_*` tables from 04h §5 as idempotent migrations; units as states (R-247, with tech-1; Q-UNIT default yes); one picker (R-249); calibration (R-250); triggers with inputs logged (R-252); the engine in shadow beside the live rule (R-246), never read by a student surface.
- Publish each function as an endpoint listed in the contract file. Ask tech-pm if a shape is missing.
- **Check:** same input, same output on 150 students (R-013, tech-pm runs it); false Proven at most 5% (M-27).

## Track C: plan rules (T043, T044, half the study time)
- T043 grade and CGPA rules into the planner; T044 minor eligibility and seats. **T044 waits on T033's rule and minor tables.** If they are not in the seed when you start, mark T044 blocked and build against a test row (7.5 only as test data).
- The "half the study time" lever is R-007. tech-pm writes the lever test (R-050); you implement the lever.
- **Check:** twin pairs in T043's Done when (lower prerequisite grade gets more time, higher gets less, everything else unchanged).

## Track D: the loop rows (P0), after A and B are moving
Green: rapid fire (R-020), fit band (R-022). Ladder: the teach-a-junior opener (R-021, shared with the product lead), timed mock placement (R-028), re-diagnosis (R-029), cheap restart (R-048), Daily Deck (R-032), streak freezes (R-035), calibration stat (R-033), points maths (R-194). Each needs an endpoint in the contract file. tech-1's trust status (R-026) feeds proof.

## Order and merge
1. Hour 0: start Track A runs. Then Track B in your own worktree. Use a Haiku subagent for reading papers and the existing prototype 2 code.
2. Push at each merge window (W1, W2, W3; tech-pm writes the clock times in the plan).
3. Do not change `engine/review.py` or the proof rule on the base. The switch is a decision (T046 says so).

## Green line (P0 rows marked G for you in the plan): R-024 levels, R-025 fast-K proof, R-030 event schema v2, R-031 confidence tap, R-020 rapid fire, R-022 fit band, R-013 determinism (with tech-pm), the study-time lever (R-007). Plus: Track A table written, Track B shadow wired and passing its check, T043 twin pairs passing.
## Ladder after green: T044 (if unblocked), then the P0 rows marked L for you (R-021, R-028, R-029, R-048, R-032, R-033, R-035), then points maths (R-194).

## Also today: Adobe's eight use cases (T056)
Adobe's evaluation list is mostly planner and engine behaviour, so most of it lands on you. Read `2026-12-01-tech-pm-adobe-eight-use-cases.md` and task T056. Case 3 folds into T043 and T044, so there is no separate task for it. This does not replace your Track A: start the simulation runs first.

## Paste this into your session

```
I am tech-2. Run the team-ops start. Then read ops/handoffs/2026-12-01-tech-pm-one-day-plan.md and ops/handoffs/2026-12-01-tech-pm-to-tech-2-one-day.md on origin/main, and tasks T043, T044, T045, T046, T052 in ops/tasks/. Work in stream 5 paths only (plus the lane folder prototype/api/engine2/). Start the T046 and T045 runs from your wbs/5.1-research checkout now; branch Track B from wbs/2.5-prototype-1-1 once tech-pm says step zero is pushed (it brings in the cohort and experiments/prototype_2). One worktree per track, name wbs/5.<package>-<slug>, run entire trail link to trail 3 when pushed. Start the T046 and T045 simulation runs first and keep them running while you code Track B. Send reading to Haiku subagents. Run /advisor opus at the start and before you call a track done. Write the check before the code. Held-out students stay untouched. Never paste keys, student data or names; no Co-Authored-By lines. Push to the merge windows named in the plan.
```
