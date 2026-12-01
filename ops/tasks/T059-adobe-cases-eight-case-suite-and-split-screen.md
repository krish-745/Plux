---
id: T059
type: task
owner: tech-pm
status: open
stream: 2
feeds: [5, 4, 6, 1]
assigned_by: tech-pm
links: [R-013, R-050, R-051, R-053, JDG-04, JDG-05, JDG-06, JDG-07, JDG-08, JDG-11, T055]
updated: 2026-12-01
---
# T059: One suite of eight Adobe cases, and the split screen

Adobe's eight evaluation use cases are the evaluator's own list. The single table (case, JDG row, PRD rows, owners, what the plan must show) is `ops/handoffs/2026-12-01-tech-pm-adobe-eight-use-cases.md`; read it first and do not copy it here. Proposal for the leads to confirm.

**Why:** the evaluator runs these live. We need them to run on demand and be repeatable.

**Do:**
1. One suite under `evals/`: each of the eight cases starts from one snapshot of one student, applies one edit, and diffs the plans. It checks the five invariants in the table (valid, changed only where it should, reason names the edit, same input same plan, no model computes it).
2. Extend the R-050 lever suite and take R-053 judge presets from six to eight. R-053 moves from the ladder to green in the plan.
3. The split screen for cases 5 and 6 from one snapshot, strong beside weak. The admin "twins" view (weak and strong copies of one student) is the starting point.
4. Eight presets in the admin that a judge can run in under a minute each, with the reason shown. Add a label that live presets change the real record, and an undo.
5. Cases that wait on data (2 and 3 until T033) report `blocked` with the reason, so the suite is honest.
6. Fake mode by default. No live model spend without the tech lead's yes.

**Done when:**
- The suite runs all eight cases and prints pass, fail or blocked for each.
- The same snapshot and edit give the same result twice.
- The split screen shows both plans from one snapshot with the diff and the change card.
- The eight presets run in the admin, from a snapshot, without a manual reset.

## PRD v2 delivery check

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

## Score correction replay, 2026-12-01

Runtime `099f4dc9` adds `prototype/api/tests/test_assessment_score_replay.py`. It records a real graded response to a trusted item for a synthetic learner, then uses the admin API to correct the same answer to 10 or 95 from identical snapshots. Each arm is repeated after a seed reset. The test reopens the SQLite ledger to verify that just the score changed, checks that retries preserve the ledger and plan version, and checks that the independent verifier rejects an over-budget control.

The 10 correction updates the target estimate without changing the valid plan. The 95 correction changes only the weekly plan and records one passed item with a change reason. The single item is below the proof threshold. Guided support at the intervention threshold and the stronger arm's dependent-card move still need their own fixtures before cases 5 and 6 can pass.

Runtime `9f9d64fe` closes the question-selection gap in that replay. For synthetic learner S026, the prerequisite check for `memory_hierarchy` used to repeat one of two passed questions even though a third trusted, gradable MCQ was in the catalogue. The API test now opens the check, submits the third question, and confirms three distinct passes and a valid plan in the persisted ledger. The current proof rule still requires stronger evidence to cross its threshold. The test leaves guided support and dependent-card movement open.

Runtime `479802db` exercises the threshold and guided support through the assessment and score-edit APIs. S026 completes nine graded weekly checks across three simulated weeks, with three distinct trusted passes. From identical stored snapshots at 50, a correction to 10 puts `memory_hierarchy` in the week with guided support. A correction to 95 proves it and brings the dependent `cache_basics` into the week. Both plans pass the programme-scoped verifier. The histories name the score edit, and a retry preserves the ledger and plan version. This receipt covers the backend. T064 still owns the judged split screen and presets.

## Goal change replay, 2026-12-01

Runtime `6dae39d3` replays AI engineer → Software engineer → AI engineer twice on the same seeded learner after a simulated week. Each request writes a new plan version and a change reason naming both goals. The replay reads the profile, evidence ledger, skill states and plans back from SQLite. Both plans pass the independent verifier, and the return to AI restores the original plan. The higher-studies runway and sourced dates still need a separate fixture.

## First-plan and infeasible request replay, 2026-12-01

Runtime `3b14a825` exercises the empty-plan route for a synthetic learner with an existing profile. Choosing a goal after the API offers that first step writes a plan that passes the independent verifier. A synthetic one-credit cap conflicting with existing registration produces a typed `409` with the cap identifier. An injected solver timeout produces a distinct `503`. Both preserve the profile and empty plan state. A repeat request to move the registered course returns the same `409` and names its verified current placement as the nearest option.

## Eight-case backend replay, 2026-12-01

Runtime `105f16cb` adds `python -m evals.adobe --json`. Two fake-mode PostgreSQL 16.16 runs returned identical [case results](../handoffs/2026-12-01-adobe-backend-results.json). The report contains snapshot and result hashes, stored change reasons and independent verifier findings. All seven selected tests passed in both runs. An unavailable database reports blocked. A deliberately failed assertion reports fail and exits 1. `--require-all` exited 2 for the four acceptance dependencies.

| Case | Backend result |
| --- | --- |
| 1 | **Blocked.** The hours-only PATCH persisted a cut from 3 to 1.5 hours. The plan went from 179 to 89 minutes with nine topics deferred. The verifier accepted the plan and the stored goal and proof were preserved. The 8h → 5h required-load fixture, exam protection, residual shortfall and per-card cost remain open. |
| 2 | **Blocked.** The runtime returns a typed `503 missing_source`. Verified T033 credit and elective-slot limits are pending. |
| 3 | **Blocked.** T033 still needs an authoritative threshold with verified programme applicability, comparator and effective term. |
| 4 | **Blocked.** One learner’s placement trial and invalid-semester response replayed. Actual offerings and a persisted update across affected learners are still required. |
| 5 and 6 | **Pass.** The two score corrections start from the same persisted learner snapshot. A score of 10 schedules guided `memory_hierarchy`. A score of 95 proves it and moves `cache_basics` into the week. Both plans pass the verifier and retry preserves the version and ledger. |
| 7 | **Pass.** AI engineer → Software engineer → AI engineer preserves the learner record and restores the original plan. Higher-studies runway and dates await sourced inputs. |
| 8 | **Pass.** The first plan passes the verifier. The runtime reports distinct credit-conflict, timeout and missing-source outcomes. Retrying the blocked course move leaves the verified plan in place. The credit conflict uses a synthetic cap and the timeout uses an injected solver result. |

T064 can consume the matched case 5 and 6 receipts and the typed case 8 samples. The judged split screen and presets remain with T064.

## Deferred study cost, 2026-12-02

Runtime `2dd50704` stores each deferred topic and its previously scheduled study minutes in the plan delta. The change-card API returns the same numbers and renders them from code. The 3h → 1.5h fixture deferred nine topics containing 94 minutes of previously scheduled work. The persisted week went from 179 to 89 minutes and passed independent verification. All seven executable Adobe checks passed. The legacy planner suite passed 67 tests in a separate process. The 8h → 5h mandatory and exam-load fixture and its residual shortfall remain open.
