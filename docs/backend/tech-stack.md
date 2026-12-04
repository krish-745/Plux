# Tech stack (backend branch `wbs/6.4-unified-backend`, 1 Dec 2026)

What runs today, not a design.

## Runtime (docker compose, project `funda`)

| Part | What | Port |
| --- | --- | --- |
| API | Python 3.12, FastAPI + Uvicorn (`prototype/api`) | 8001 |
| Database | PostgreSQL 16 with pgvector (`pgvector/pgvector:pg16`), one database `funda` | 5433 |
| DB viewer | Adminer 4 | 8080 |
| Web | Next.js (React, TypeScript) in `prototype/web` (not built in the current run) | 3000 |
| Voice | Separate service, CPU torch + pocket-tts; in the browser, kokoro-js (deferred, not in use) | 8010 |

## Data: one Postgres database, three parts

- `public`: the knowledge graph (`kg_*`: courses, skills, topics, notes, questions, resources, vectors), the app's `p1_*` tables (chat turns, threads, memory, proposals, jobs, sessions, course changes), the question bank.
- `engine`: students, evidence log, skill states, plan versions, admin log (moved from SQLite).
- `llm`: every model call, fallbacks, cache, token ratio (moved from SQLite).
- Seed: plain JSON in `seed_data/` (6 graphs, 25,147 vectors), loaded at start. Reset: `POST /api/admin/reset`.
- A small bridge (`pgshim.py`) runs the engine's SQLite-style queries on Postgres.

## AI

| What | Choice |
| --- | --- |
| LLM library | LiteLLM 1.109.1 (every model and embedding call, per the PS) |
| Provider | OpenRouter |
| Chat model | `openrouter/openai/gpt-5.6-terra` |
| Embeddings | `openrouter/openai/text-embedding-3-large`, size 768, stored as pgvector `halfvec` |
| Model wrapper | "Model door" (`modeldoor/`): retries, timeouts, cache, daily cap, cost log, concurrency slots (Postgres advisory locks), fallback templates |
| Search | kb hybrid search (word match + vectors, RRF) over notes and resources, cosine floors per model |

## Planning and learning engine (deterministic)

- Planner: Google OR-Tools CP-SAT (multi-semester course plan, institute rules, minimal conflicts for impossible requests).
- Mastery: knowledge-tracing skill states from evidence (`experiments/prototype_1_3`).
- Open-answer marking by code (`open_marks.py`), not by the model.

## Libraries

psycopg 3 (Postgres), Pydantic (data models), httpx, ortools, litellm, pytest (tests), plus evals in `evals/`.

## Tooling

Docker / docker compose, Git branches `wbs/<stream>.<package>-<slug>`, Entire (session checkpoints, brain memory), test lab pages at `/lab` and `/lab/plan`.
