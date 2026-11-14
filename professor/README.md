# professor/ (stream 6)

The Professor's FastAPI server. Today it holds:

- **The model door** (`src/professor/llm/door.py`): the only place Funda calls a model, through LiteLLM only
  (PS section 5, T008). Model from env vars and an allowed list, a fake model, a cache, a daily cap, retries that
  honour Retry-After, and one log row per call. It never raises on a provider failure; it returns `ok=False`.
- **The lab API** behind the frontend's `/admin-test` page: send a prompt, list models, the call log, one saved
  reference per test, and reset.

- **Graph lookups**: reads stream 4's built graph files (`kg/<programme>/out/graph.json`) and answers search and
  "show me this item" questions: a skill's prerequisites, goals, notes and questions; a goal's skills by course.
  Read-only. Two sources: the JSON files (no database), or the real database (`PROFESSOR_GRAPH_SOURCE=postgres`),
  stream 4's `kg_*` tables loaded from `kg/seed/kg.seed.gz`, which adds question text, answer keys, worked
  solutions, difficulty, past-paper details, note text and skill aliases.

The engine panel comes next, through the same server.

## Run it

```bash
cd professor
cp .env.example .env        # then put your own key and model names in .env (never commit it)
pip install -e ".[dev]"
uvicorn professor.server:create_app --factory --port 8000 --reload
```

Then run the frontend (`cd frontend && pnpm dev`) and open http://localhost:5190/admin-test.

No key yet? Set `LLM_FAKE=1`: everything works with the fake model, offline and free.

## Settings (all env vars, see `.env.example`)

| Variable | What |
|---|---|
| `LLM_MODEL` | Default model, LiteLLM format, e.g. `openrouter/<provider>/<model>` |
| `LLM_MODELS` | Other models the lab may switch to, comma-separated |
| `OPENROUTER_API_KEY` | Read by LiteLLM itself |
| `OPENROUTER_DATA_COLLECTION` | `deny` asks OpenRouter for providers that don't store or train on prompts |
| `LLM_REASONING_EFFORT` | `low`, `medium`, `high` or `xhigh` for reasoning models; sent instead of temperature 0. Empty = model default |
| `LLM_FAKE` | `1` = fake model only |
| `LLM_TIMEOUT`, `LLM_MAX_RETRIES`, `LLM_DAILY_CAP` | Limits |
| `PROFESSOR_DATA_DIR` | Where the call log, cache and references live (default `.data/`, git-ignored) |
| `PROFESSOR_KG_DIR` | Folder holding `<programme>/out/graph.json` (default the repo's `kg/`) |
| `PROFESSOR_GRAPH_SOURCE` | `files` (default) or `postgres` |
| `DATABASE_URL` | The graph database, same as `kb/` (e.g. `host=127.0.0.1 port=5432 dbname=kb user=kb password=kb`) |
| `PROFESSOR_KG_RELOAD_CMD`, `PROFESSOR_KG_RELOAD_CWD` | What "reset everything" runs to reload the seed, e.g. `uv run --project kb python kg/build.py --load-seed --reset` from the repo root. Unset: the database is left as it is |
| `PROFESSOR_CORS_ORIGINS` | Frontends allowed to call the API (default the dev server on 5190) |

## Tracing with Langfuse (dev only, D015)

Every request is one trace in the team's Langfuse. Each model call is a generation nested inside it (model,
effort, tokens, OpenRouter's billed cost, time; retries, the daily cap and failures as levels), and each graph
search or lookup is a retriever step. Reset is traced too. The contract is the team's `app/tracing.py`, copied
into `src/professor/tracing.py`.

- **Off unless** `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_HOST` are all set, `pip install -e
  ".[tracing]"` is done, and the host answers within 2 seconds. Off means `langfuse` is not imported and nothing
  leaves the machine. `FUNDA_TRACING=off` forces it off.
- **No prompt or reply text** goes to Langfuse unless `FUNDA_TRACE_CONTENT=1`, and only on made-up data. Never
  real student data or exam text.
- The keys go in your own `professor/.env`, never in `.env.example` and never in the submitted build.
- The lab page shows whether tracing is on.

## The real database

```bash
docker compose -f kb/compose.kb.yaml up -d          # or any Postgres 16 with pgvector
uv run --project kb python kg/build.py --graph cs --load-seed  # stream 4's seed: the whole graph with its text
```

Then set `PROFESSOR_GRAPH_SOURCE=postgres` and `DATABASE_URL`. The server only reads the `kg_*` tables. On start it
creates the `student_*` tables next to them (`migrations/001_students.sql`, re-runnable): test students only, with
graph ids kept as text and no foreign keys, so the seed reload (which deletes every `kg_*` row) never blocks on or
deletes student data.

## Guidance in the chat

One conversation is one test student. The chat asks back for goal, programme and semesters finished, saves them,
then runs a **placement check** on finished courses (`guidance.py`: goal topics, core first, 2 per course, 10 in all;
a right answer proves that topic, and all right in a course proves its other goal topics). The plan then comes from
saved evidence (`plan.py`: step 1 is real, later steps preview the order if each goes well). "test me" runs a
**prove-it**, the engine's `test_out` (up to 3 questions of rising difficulty, stops at the first miss), on the first
plan step that has checkable questions. "skip" stops any check.

Answers are checked by code (`checker.py`: MCQ letter, multi-select set, number within 1%). A written answer is judged
by the model only for questions written from our notes; past-paper, tutorial and assignment text never leaves the
server. Questions written from notes are preferred, since past-paper text often carries scan noise.

Lab endpoints: `POST /api/lab/chat`, `GET /api/lab/chats[/{id}]`, `GET /api/lab/students[/{id}]` (profile, courses
done, proof per goal topic, checks with answers, plan history).

## The Professor, Claude-style

The chat runs the way Claude runs (agreed 2026-11-14), in `agent.py` and `context.py`:

| Claude | The Professor |
| --- | --- |
| Fixed instructions at the top | `context.SYSTEM`: identical on every call, no student data, so the provider can cache it |
| Memory index loaded every session | Every turn: the profile, the memory index (one line per memory), the running summary and the live state |
| Memory files, one fact each | `student_memories`: four types (about, learning, goals, pointers), update by name, bodies read with `recall` |
| Recent conversation | The newest turns that fit `CHAT_RECENT_TOKENS` (at least `CHAT_RECENT_MIN_TURNS`), word for word |
| Auto-summary when long | Past `CHAT_SUMMARY_TRIGGER`, older turns fold into a running summary; every turn stays in the database |
| Tools | `update_profile`, `make_plan`, `start_check`, `search_notes`, `remember`, `recall`, `forget`, at most 4 rounds |

The model picks tools and words replies. Code runs and checks every tool: profile values, the engine's plan,
placement before the first plan, answer checking, memory rules (`memory.py` refuses names, contact details, roll
numbers, grades and profile facts), citations and numbers in the reply. A check question is shown as stored and never
sent to the model. The student sees, adds, edits and deletes their memories; the Professor says when it saved one.
With the fake model, `PROFESSOR_CHAT_MODE=code`, or a failed model call, the code-led flow in `chat.py` runs instead.

## Tests

```bash
cd professor && pytest
```

Tests never call a real model: they pass a stand-in for `litellm.completion`. The database tests
run only when `PROFESSOR_TEST_DATABASE_URL` points at a database with the seed loaded, and the planning and chat tests
also need the engine (`PROFESSOR_ENGINE_DIR`, or a tree with `engine/` at the root). **The chat tests wipe the
`student_*` tables in that database**, so give them their own database, not the one the lab uses.

## Reset

"Reset students" wipes every `student_*` row (profiles, checks, evidence, plans, conversations); the graph is never
touched. "Reset everything" also wipes the call log and cache, and reloads the graph from the seed. The graph is built offline and only reloaded,
never rebuilt. Saved references are kept unless you tick "also clear references".
