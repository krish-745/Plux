---
id: T059
type: task
owner: tech-pm
status: superseded
superseded_by: [T140]
stream: 2
feeds: [5, 4, 6, 1]
assigned_by: tech-pm
links: [R-013, R-050, R-051, R-053, JDG-04, JDG-05, JDG-06, JDG-07, JDG-08, JDG-11, T055]
updated: 2026-12-01
---
# T059: Independently replay the eight Adobe cases

> **Superseded on 2 Dec 2026 by [T140](T140-adobe-eight-case-suite-on-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

Adobe's eight evaluation use cases are the evaluator's own list. The single table (case, JDG row, PRD rows, owners, what the plan must show) is `ops/handoffs/2026-12-01-tech-pm-adobe-eight-use-cases.md`; read it first and do not copy it here. Proposal for the leads to confirm.

**Why:** the evaluator runs these live. We need them to run on demand and be repeatable.

**Do:**
1. One suite under `evals/`: each of the eight cases starts from one snapshot of one student, applies one edit, and diffs the plans. It checks the five invariants in the table (valid, changed only where it should, reason names the edit, same input same plan, no model computes it).
2. Reuse the R-050 lever suite under T055. Give [T064](T064-product-owned-presets-weak-strong-split-and-eval-lab.md) the replay results for the split screen and judge presets.
3. Cases that wait on data (2 and 3 until T033) report `blocked` with the reason.
4. Fake mode by default. Live model spend requires tech-lead approval.

**Done when:**
- The suite runs all eight cases and prints pass, fail or blocked for each.
- The same snapshot and edit give the same result twice.
- Cases 5 and 6 share a starting snapshot and report their plan diffs and change cards.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T054](T054-contracts-freeze-and-daily-integration.md) pin/[T056](T056-adobe-cases-planner-and-engine-behaviour.md) (each case), [T057](T057-adobe-cases-data-behind-the-plan.md) fixtures and [T058](T058-adobe-cases-explanations-and-infeasible-reply.md) verified words, not [T064](T064-product-owned-presets-weak-strong-split-and-eval-lab.md)

**Independently replay the eight Adobe cases**

**Rows:** Adobe 1–8 runner; R-053 UI acceptance moves to T064; R-050/051 independent suites stay T055. **Owner:** tech-pm; no frontend assignment. Approvers confirm taxonomy and candidate.
- Goal/boundary: executable pass/fail/blocked per case on persisted state, regardless of split screen. Reuse lever suite and one-run snapshot tools; don't let the planner or UI grade its own output.
- Paths/base: `evals/*`, T054 candidate, T055 support, T056–T058; separate baseline per case, same evidence cursor/clock/goal/seed/bank/rules/policy for siblings. Fixture commands below are protocols until runner is named in ticket. Use release/no-key/fake mode; verify after edit and after reload; retain reason, hashes/verifier results and skips.
- Check S: record the table outcomes, independently verify altered and untouched facts, reject intentionally invalid outputs, replay twice with same canonical result. Negative controls alone don't clear real data blockers. Pass justified nonbinding no-op; don't force arbitrary churn. CI green without successful case output is not closure.
- Handoff: Adobe/Engineering. Eight-row result bundle and typed samples to T064; independent replay can close without UI. Fallback run case 1 alone and continue suite fixtures; keep other results unverified/blocked.

| Case | Persisted fixture, independent result and counterexample |
| --- | --- |
| 1 Hours | Real admin PATCH only hours; 7h required at 8h→5h, mandatory/exam time protected and check each week's load or residual shortfall. 4h load→5h bound can stay; proof/goal fixed. Existing test mixed hours and goal (`d58d21c6:prototype/api/tests/test_c1_edits.py:52`). |
| 2 Remaining credits or slots | Separate 3-credit elective vs 2-credit headroom and enough credits but zero eligible slots, exact half-credit boundary. Wrong-category and outside non-credit course cannot satisfy slot; no published rule gives blocked. Not course-credit edit. |
| 3 CGPA | Source/applicability/effective-term comparator, below/equal/above and reverse at actual precision. Expired/foreign/unpublished row is not eligibility; eligibility isn't award. Report blocked without authoritative row, regardless of synthetic boundary pass. |
| 4 Offering | Move A from term 1 to 2 where B requires A in an earlier term; verify all affected outstanding plans, alternative or honest partial; students who passed A retain credit/history; no obsolete term remains. |
| 5 Low evidence | Same target/instrument/snapshot as 6; low mapped aggregate cannot diagnose an unnamed subskill, weak signal can trigger controlled support/next check, prerequisite only from eligible evidence/edge. Retry once and no double credit. |
| 6 Stronger evidence | Same inputs as 5 except score/responses, same assisted status; stronger evidence doesn't worsen target estimate; crossing a boundary changes next action, non-crossing control may not. Strong aggregate can prompt test-out, not mint item passes; trusted unseen item case exercises approved proof rule separately. |
| 7 Goal | A→B→A same learner, no intervening events. Evidence and transcript digest unchanged; overlapping proof/rejections kept; new template cannot import a different persona's history. Higher studies runway and dates only if sourced. |
| 8 None/infeasible | `previous_plan=null` with valid first plan and with genuine constraint conflict. Check distinct typed missing-source and timeout controls; only valid nearest options offered, no invalid replacement or silent success. |
