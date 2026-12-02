---
id: T037
type: task
owner: tech-pm
status: open
stream: 2
feeds: [5, 7]
assigned_by: product-lead
links: [R-344, R-345, R-346, R-347, JDG-17]
updated: 2026-12-01
---
# T037: Dynamic profiles over 3 semesters, and the data quality suite

**Why:** the rubric scores adaptation "over multiple semesters", including goal changes and interest that conflicts with evidence. Profiles fix the goal, and the simulator covers one semester. The guidelines also want a data quality report with real checks. PRD v2: `02` §2.4b and §2.6, `06` §6.10, `05d` R-344 to R-348.

**Do:**
1. **[done 2026-11-29 by the product lead's session, branch `wbs/2.2-cohort-150`, for tech-pm to review and merge]** Add `interest_true`, `interest_phase` (triggered, maintained, emerging, well-developed) and `goal_events` (a dated timeline) to the hidden truth. At least 10 profiles drift, 2 of them return. Grow the cohort to 150 (120 dev, 30 held out).
   - Built as `evals/students/cohort150.py` beside the frozen 63 (no v1 byte moves): 69 new dev students plus 30 held-out from a second seed. `check_cohort150.py` is step 1d of `python -m evals` and passes.
   - It also adds the PS's own examples (S1024 and two more), Arjun, Sana, Dev, Kiran and Tara, the IVE twins (step 3's 8 + 2 + 1) and the rest of the one-lever twins as fixtures, and the 16 deep-goal cards the product lead froze on 2026-11-29, keyed to the T041 map (`cards_deep_goals.yaml`).
   - Review: the 10 pattern-anchored students (traits from coded patterns only), the IVE thresholds (0.6 and 0.55, untested), and whether the cohort should get events and layer-4 text like v1.
2. Extend the simulator to 3 semesters:
   - outcomes come from the truth;
   - mastery decays;
   - hours vary by term;
   - goal events fire on their dates;
   - the plan is replanned at each boundary and event.
   Its output feeds the admin timeline (R-346, stream 7).
3. Write the evals:
   - IVE twins: 8 one-lever, 2 invariance, 1 override;
   - the multi-semester suite;
   - DQ-01 to DQ-16 as `python -m evals data_quality`, with the report (scorecard, checks, known issues, changelog, Croissant manifest).

**Done when:** the `06` §6.9 rows for interest vs evidence, multi-semester and the data quality suite run green, or fail with a named owner.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T055](T055-eval-lab-admin-and-blocking-evals.md) split, [T034](T034-kg-kb-endterm.md)/[T035](T035-data-quality-human-audit.md)/[T057](T057-adobe-cases-data-behind-the-plan.md) seed, [T038](T038-interest-vs-evidence-engine.md) IVE seam

**Replay across three semesters and report data quality**

**Rows:** R-344 R-345 R-347. **Owner:** tech-pm; tech-2 supplies deterministic transition and independent planner check; product lead supplies human samples.
- Goal/boundary: a goal switch or new term never invents proof or history. Reuse the branch-verified generator and T005 harness. Simulator reads truth; planner/tutor never sees it.
- Paths/base: `evals/*` at T054, T055 sealed split, T038 policies, exact T033/T034/T035/T057 seed outputs. Timeline UI moves to T042.
- Check B→S: `python evals/students/check_cohort150.py` confirms ≥10 drifters and ≥2 returns; then fixed 20-dev/three-semester A→B→A scenario with failure, rejected elective, changed offering/clock, no future data or duplicate credits, no evidence lost. Verify every term against raw rules; a wrong-term mutation fails. `python -m evals data_quality` writes DQ-01–16 report, scorecard, known issues, changelog and Croissant manifest; one failing/missing gate blocks.
- Handoff: Adaptation/Data. Per-term snapshots/typed changes to T042, exact quality report to T093. Fallback: synthetic calendar fixture with explicit assumptions; mark data gate blocked.

## Learning-loop eval note (2026-12-02)

The cross-branch census found 163 distinct visible fixtures, comprising 63 frozen v1 profiles, 69 additional cohort profiles, and 31 ordinance transcript records. Thirty separate sealed holdouts are documented. The original PostgreSQL learner-loop replay used the 132 v1/cohort profiles. The transcript lane specifically covers the nine AI & Data Science fixtures the original cohort missed. Keep this lane separate from the three-semester simulator and its hidden truth. Evidence branch `codex/prd-v2-learning-loop` at `60132607`.
