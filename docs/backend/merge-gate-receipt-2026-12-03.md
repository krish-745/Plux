# Merge-gate receipt, 3 Dec 2026 (lane Q2, no key spend)

Base SHA at start: `499fd842` (`wbs/6.4-unified-backend`). Branch `wbs/6.14-merge-gate-receipt`.

## 1. Legacy copy (B-1, Merge-2): done
Grep for `from/import experiments.prototype_1` (not `_1_3`) in code, tests and evals found no importer outside the copy itself
(the other hits are `experiments/prototype-v1/` and `experiments/deterministic_engine/`, which hold their own copies, plus comments).
`experiments/prototype_1` (61 files) is removed with `git rm -r`.
Path references that remain, none an import: `engine/tests/test_real_graph.py:26-27` and `evals/professor_gold/gold_professor.py:37`
point at `experiments/prototype_1/data/real/...`. That folder was not in git, so both already skip or treat the file as absent
(`gold_professor.py` reports `alias_file_present`). Open for the tech lead: point them at `prototype_1_3` or leave.

## 2. Codex tests that import `prototype_1_3` (B-1.8): FAIL, 11 failures
Run through the runner (heavy, test DB `funda_t_q2`), on a tree that differs from the base only by the deletion in section 1.
| File | Result |
| --- | --- |
| test_assessment_score_replay.py | 5 failed (lower/stronger score corrections, prerequisite check, proposed answer, d019 rebuild, proof crossing) |
| test_goal_graphs_progress.py | 1 failed (`test_goal_round_trip_preserves_the_learner_record`); the rest passed (16 passed across both files) |
| test_levers_router.py | 3 failed (twin lower prerequisite grade, offering lever, first plan vs infeasible move) |
| test_programme_goal_matrix.py | passed (25 passed across both files) |
| test_study_hours_edit.py | 2 failed: `AttributeError: 'World' object has no attribute 'path'` at line 76; the test opens `sqlite3.connect(w.path)`, but the base keeps the engine store in Postgres (pgshim) |
Only the study-hours and one levers failure (`registered_courses` empty, `test_levers_router.py:179`) were read; the other causes were not.
I did not run these on an untouched base, so "pre-existing" is *inferred* (the deletion has no importers), not shown.
The study-hours failure is a test that assumes the SQLite store; the rest need a look by the owner.

Hand-diff of `prototype/api/onboarding.py` against Codex's `5df5de7a`:
| Item | Codex | Base | Difference |
| --- | --- | --- | --- |
| Imports | `experiments.prototype_1` | `prototype_1_3`, plus `goal_graphs, pg_graph, programmes` | intended (Merge-2) |
| `profile_update` blocked reply | no handling: a failed re-plan propagates | catches `RuntimeError`, restores the profile, replays, returns 422 with `infeasible_words` | base adds the blocked answer (Adobe case 8) |
| `nearest_headroom` | not in this file's Codex version (the grep of `5df5de7a` found no match) | new; halves from `credit_headroom+1` to 40 on a copy student, returns the lowest valid limit or None | base only |
Codex's own blocked-answer logic, if any, lives elsewhere; not diffed.

## 3. Fake-mode evals (B-1.7)
Run with the fake model from a throwaway copy of the tree inside the container, with `funda_conv` replaced by `funda_t_q2` in the copy only. No `.sqlite` file appeared in the worktree.
| Eval | Gate line |
| --- | --- |
| `evals.behaviour` | 21 of 21 right -> PASS |
| `evals.memory` | updates, time, privacy_zero, poisoning_zero, forget_zero, student_wins_zero, across_sessions: all PASS |
| `evals.routing` | 38 of 38 right; plan as notes 0; unclear acted on 0 -> PASS |

## 4. Open, not mine
Vector-gap approval; the `prototype/web` type check; the full suites (the merger's regression); the section 2 failures.
