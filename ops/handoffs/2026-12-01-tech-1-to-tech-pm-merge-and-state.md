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
