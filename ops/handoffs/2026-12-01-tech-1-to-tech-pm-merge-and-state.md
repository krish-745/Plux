# Handoff: tech-1 to tech-pm, what to merge and what is open (2026-12-01, 20:10)

## Merge this one branch

`wbs/4.1-base-reconcile` at `e9a6d702`. It already holds everything stream 4 has for the base, so you merge one branch:

- the base `wbs/2.5-prototype-1-1` at `d58d21c6`
- 4.1 at `a4caa35f` (release v33, hints in the seed, trust columns, `needs_figure`)
- the `kg/load_pg.py` path fix, so the prototype can load the seed
- `prototype/api/ground/` and its one `include_router` line in `prototype/api/main.py` (contract §3.2)
- the prototype fixes from the tech lead's session: the hint endpoint serves the stored hints (R-034) and `retrieve.questions_for` and `pg_graph.load` skip `needs_figure` questions (R-039)

Merge it as the stream 4 merge in the order of the plan (data and docs first).

## Test results on `e9a6d702` (Postgres up)

- `kg` and `bank`: 401 passed, 43 skipped. All 43 skips are the 1,000-seed sweep, which runs only with `FUNDA_SLOW=1`; every family passed it before it was added.
- `kb/tests`: 113 passed (own test database).
- `prototype/api/tests` plus the ground router: the real-database run on the current head is still going (about 50 minutes). On the earlier tree it gave 240 passed, 2 failed. One failure, `test_c1_edits::test_year_edit_moves_her_semester_and_replans`, **fails on the pristine base `d58d21c6` too**, so it is not from this merge. The other, `test_onboarding` (mechanical student), is not yet checked against the base. I will add the result of the current run to the bottom of this file.

## Known gaps that are not stream 4 paths

- `prototype/api/Dockerfile` and its `.dockerignore` do not copy `bank/out`, so `raw_difficulty` stays NULL inside the image. Questions still load from `seed_data`.
- Docker Desktop had stopped on this laptop. Prototype tests that need a database skip or error without it, so a green run needs `docker start kb-db-1`.

## Numbers (release v33)

6,365 machine-checked questions. Units with 3 or more machine-checked questions: Quant 63%, Designer 63%, Founder 61%, GATE 330 of 738 (45%), AI 69 of 316 (22%), SWE 47 of 253 (19%). Every one of the 10,830 questions has a stored nudge and step; `kg/hint_check.py` finds no leak.

## Open

- G-EDGE (first pass by an agent session, 4 sets all at or above the bar) and G-TAG (first pass, 19 of 20, on `wbs/4.1-gtag`) both wait for tech-1 to confirm.
- T051: `ground()` is done and tested; its note is in `ops/tasks/T051-ground-and-retrieval-api-for-the-agent.md`. The embedding wait is 0.6 s, not the 1 s in R-262, because word search takes up to about 0.5 s on the full seed. A lead can overturn it.
- Four more GATE families (OS, networks, maths and logic, architecture: 330 questions) are on branches `wbs/4.1-gate-os`, `-net`, `-math`, `-arch`. They are not in 4.1 or the seed yet. They are not needed for the base.
- A regen from a clean worktree loses the derived questions' answers; it only works from the main checkout that holds the closed session's work. Do not regenerate the seed from another checkout.

## Skip review (2026-12-01)

The recorded `kg` and `bank` run skipped the 1,000-seed sweep for each family because `FUNDA_SLOW` was not set. Ten inspected cases were `ai_numeric`, `ai_numeric2`, `cs_automata`, `cs_core2`, `cs_logic`, `cs_numeric`, `cs_systems`, `design_cases`, `design_mcq`, and `design_numeric`; all use the same `test_thousand_seeds` skip condition in `bank/test_families.py`. The run reported 401 passed and 43 skipped.

## Update (2026-12-01, about 23:20)

**GATE families: do not merge `wbs/4.1-gate-os`, `-net`, `-math` or `-arch` one by one.** This corrects the "Four more GATE families" line above.

- `gate-net`: the Go-Back-N keys are wrong (for example window 6, delay 1 is keyed 0.857; it is 1.0).
- `gate-net`, `gate-os` and `gate-arch` reuse generic hints across their skills. The rest of their keys are not fully checked.
- `origin/wbs/4.1-gate-math` still has 5 skills whose answer never changes.
- Use `wbs/4.1-families-v2` instead (check it is on origin). It is 4.1 plus `cs_gate_ds`, `cs_gate_math` without those 5 skills, the G-TAG first pass, and `ai_units1` and `ai_units2` (24 AI skills, 144 questions). `kg` and `bank` on it: 424 passed, 47 skipped. The 1,000-seed sweep did not finish on this branch. The seed is not rebuilt.

**Prototype real-database run on `e9a6d702`: not complete.** It was stopped at about 91% because the machine ran low on memory: 220 passed, 5 failed. `test_c1_edits::test_year_edit_moves_her_semester_and_replans` also fails on the base. The other four are not diagnosed and not compared with the base: `test_goal_graphs_progress::test_a_submit_reports_what_it_earned_and_the_same_question_never_pays_twice`, `test_onboarding::test_options_offer_goals_cores_and_checkable_subjects`, `test_pg_graph::test_an_admin_edit_to_credits_changes_the_next_plan`, `test_retrieve::test_past_questions_carry_exam_and_year_sources`. `DATABASE_URL` pointed at an older local database whose seed version was not checked.

## Late update (tech-1, 2026-12-02): the figure filter and the prototype failures

- **Four prototype tests fail on `wbs/4.1-base-reconcile` (`e9a6d702`) but pass on the clean base.** Cause: the R-039 filter hides 1,093 questions that mention a figure, table or parent question (about 73% of common assignment questions and about 30% of common and ME past papers). Tests that expect those questions now find fewer checkable subjects (2, expected at least 4). The fifth failure, `test_year_edit_moves_her_semester_and_replans`, also fails on the base. Decision for the leads: keep the filter strict and update the tests, or loosen it. Loosening frees about half of the hidden questions but also lets real figure-dependent ones through.
- **Why the figures are missing.** The OCR did extract the figures (4,196 image files under `work/<graph>/02_ocr/<document>/images/`, not in git). For most hidden questions the question text holds only the OCR's text description of the figure (`> **Figure:** ...`), not an image link, and a figure above a problem heading often attached to the previous item. `wbs/4.1-figures` holds a repair script (`kg/repair_figures.py`) and report; it placed no figure with confidence, so it repaired 0 of 1,088. Next step: map each description to its image file using the OCR's structured output, then ship `seed_data/images/` and serve it from the app (tech-pm's side).
- 4.1 is `0aac00bc` (families, hints and the founder multiplication-sign fix). The seed is not rebuilt for the new families.
