---
id: handoff-2026-11-11-tech-2
type: handoff
owner: tech-2
date: 2026-11-11
branch: SpiderMan (pushed, head d83962b)
feeds: [personalisation, adaptation, agent-and-engineering, data-and-knowledge]
---

# Handoff: baseline Personalise pipeline (PS 2.3) on SpiderMan

tech-2 built the deterministic planning core from a build brief they supplied, on its own branch, kept apart from the tech lead's `kb/v1`. It covers phases 0–8 of the brief and the end-to-end pipeline. 83 tests pass (1 live-LLM test skipped) and ruff is clean.

## What changed

- **Pipeline**: `app/pipeline.py: personalise(student, text)` runs parse → plan or minimal conflict → independent validator → store → narrative. It counts LLM calls and checks the closed world on every output.
- **Planner**: CP-SAT over pruned candidates (`app/planner/`). Every hard rule is a named group with an assumption literal. The solver runs on one worker with seed 0 and a deterministic time limit, so the same input gives byte-identical output.
- **Infeasibility**: QuickXPlain over those groups gives a minimal conflict (`app/planner/conflicts.py`), and every repair is re-solved before it is offered.
- **Validator**: `app/validator/check.py`, which a test keeps from importing the planner, the graph or OR-Tools. It has a perturbation test for each violation kind and a 40-request property test.
- **Re-planning**: rolling horizon with a fixed end term, versioned plans and diffs (`app/service.py`).
- **LLM edge**: LiteLLM only, configured by env vars. Goal and rule parsing use enums from the graph; there is offline tagging, and narratives are checked against the plan facts. Each has a no-model fallback (keyword parser, template).
- **Data**: SQLAlchemy + Alembic schema, invented sample seed (`seed/`, marked SAMPLE), `make reset`, NetworkX GraphStore.
- **Docs**: `docs/DECISIONS.md` (34 numbered choices) and `docs/LLM_VS_DETERMINISTIC.md`.

## Half-done or not started

- **Not run**: `docker compose up` (no Docker on the dev machine). `Dockerfile` and `docker-compose.yml` are written but untested.
- **Skipped at tech-2's call**: the HTTP API (brief phase 9), the admin page, and the eval harness and `make eval` (phase 10). `make eval` points at an `evals/run.py` that doesn't exist yet.
- **No live LLM run** and no tested model in `.env.example`. The live test is `tests/test_parse.py::test_live_parse_goal` (needs `RUN_LIVE_LLM=1`).
- **Template copy** in `app/llm/explain.py` needs a `/humanizer` pass.

## Drift to resolve before any merge (tech lead)

The branch keeps NetworkX on relational tables with Alembic. The team decisions are Postgres + AGE (D005) and raw-SQL migrations plus the multi-level KG (D001/D004 on `kb/v1`). The reconciliation path is in `docs/DECISIONS.md` under "Drift": only `GraphStore.from_session` and the table mapping would change.

## Do first next time

1. Run `docker compose up` on a machine with Docker, then `make reset` and `make test`. Fix whatever breaks on Postgres.
2. Set `LLM_MODEL`/`LLM_API_KEY` in `.env` and run the live test and the demo sentence. Put the model that passes in `.env.example`.
3. Ask the tech lead how the planner should read kb/v1's catalogue (D004/D005) before building the API on top.

## What each stream gets

- **Personalisation**: a valid first plan from free text, with a reason on every item and on every uncovered skill.
- **Adaptation**: `replan()`, which takes evidence, a rule change or a term advance and returns a new version with a diff.
- **Agent and engineering**: a pipeline function ready for the API, plus the closed-world and validator gates.
- **Data and knowledge**: the schema and the CSV seed format the planner needs. Real catalogue data would replace `seed/`.
