# Prototype 1.1 build: brief for every worker (tech-pm, 17 Nov)

Read this first. Then read only the plan sections your task names.

## Where things are

- The plan: `docs/architecture/prototype-1-1-README.md`. The order in force is Part 8 section F (`prototype-1-1-part8-review-and-revised-order.md`). The done-when lines are Part 8 section H. A step's content is in the part it comes from (Parts 3–7).
- The prototype: `prototype/api` (FastAPI, psycopg, Postgres in Docker), `prototype/web` (Next.js), `prototype/compose.yaml`, `prototype/up.sh`.
- The graph: five graphs in Postgres (`common`, `cs`, `me`, `founder`, `design`), `kg_*` tables from `kb/migrations` and `kg/load_pg.py` (tech-1's, don't edit). Our tables are `p1_*`, declared in `prototype/api/db.py` `P1_SCHEMA`.
- tech-pm decided on 17 Nov to build all of Part 8's slices, including S1–S6 and tech-3's door port, as tech-pm's call (recorded in `ops/status.md`).

## Rules

- **Stay inside your file allowlist.** If you need a change in a file outside it (especially `prototype/api/main.py`, `views.py`, `professor.py`, `kg_read.py`, `db.py`, the web pages), prefer a new module plus a small, clearly marked hook, and list every hook in your report so the integrator can merge it.
- New `p1_*` tables go in your own module as a `SCHEMA` string, plus one line in `db.py`'s `migrate()` that executes it. Never renumber `kb/migrations`.
- Every LLM or embedding call goes through LiteLLM, config only from env vars (`LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`, `EMBEDDING_MODEL`). No model names in code. No outbound call except the provider.
- Model proposes, code checks: anything with a right answer is computed in code.
- No raw engine codes (`NO_TRIGGER`, `T<n>_`) on any student-facing screen.
- Never print, log or commit keys; never `git add -A` (untracked folders exist that aren't yours). Add files by path.
- **Commit messages: no `Co-Authored-By`, no "Generated with", no Claude or Anthropic attribution of any kind.** Prefix messages with `p1.1 <step>:`.
- Don't push, don't merge, don't message anyone. Commit on your branch only.
- Write files with regex in them using the Write tool, not shell heredocs (heredocs drop backslashes here).

## Running things (Windows, Git Bash)

- **First step in a new worktree:** it may be cut from `main`. Run `git reset --hard wbs/2.5-prototype-1-1` (the local branch). Then copy the git-ignored files tests need from the main checkout (`D:/Professional Work/Business/Adobe_interiit/funda-interiit`): `experiments/prototype_1/data/real/course_alias.json` and the folder `experiments/kg/base/`.
- **Tests:** set `P1_TEST_DB=funda_test_<your step, e.g. b2>` so parallel runs don't share a database.

- Python: `V=/c/Users/Predator/AppData/Local/Temp/claude/12c1109fc1cb0443/00d9ec75-9fdd-430e-862c-aa2a3e9f00a7/scratchpad/venv/Scripts/python.exe`, run from the repo root (your worktree) with `PYTHONPATH=.`. Host python has a starlette mismatch, so don't use it.
- Unit tests: `PYTHONPATH=. $V -m pytest prototype/api/tests -q`.
- The Docker stack (`funda-p1`, ports 5433, 8000, 3000, 8080) is **shared and owned by the integrator**. Don't run `up.sh`, `docker compose up` or `reset`. Tests that need Postgres may read it at `postgresql://funda:funda@localhost:5433/funda`, read only. If your check needs your own API, run it on the host: `PYTHONPATH=. DATABASE_URL=postgresql://funda:funda@localhost:5433/funda $V -m uvicorn prototype.api.main:app --port <8100 + your number>`.
- Offline model: `LLM_FAKE=1` once the door (A2) is in; until then leave `LLM_API_KEY` unset, so every reply uses the template fallback.

## Your report (final message, under 40 lines)

1. What you built, file by file.
2. The done-when check: the exact command you ran and its output's key lines. Say plainly what you couldn't run.
3. The hooks into hot files that the integrator must merge.
4. Open questions and what you left out, with the reason.
