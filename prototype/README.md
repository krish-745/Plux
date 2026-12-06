# Plux

A study plan that re-plans on what a student has shown, and says why. The model only words things: plans, grades and proof come from code, and every number the model writes is checked against the plan. Without a model key the app still runs, with template wording.

**Contents:** [1 Quick start](#1-quick-start) · [2 Configuration](#2-configuration) · [3 Architecture](#3-architecture) · [4 Data and reset](#4-data-and-reset) · [5 Development](#5-development-tests-tracing) · [6 Troubleshooting](#6-troubleshooting-and-limits)

## 1. Quick start

You need Docker and a model key. The target is linux/arm64 (8 cores, 32 GB, no GPU); the base images also have amd64 builds. No GPU is used.

```sh
cp prototype/.env.example prototype/.env   # then put your key in LLM_API_KEY
docker compose up                          # at the repo root; it includes prototype/compose.yaml
```

The first start builds the images, loads the graph and makes the first plans: allow a few minutes. Then open:

| What | Where |
| --- | --- |
| The app | http://localhost:3000 |
| Admin console | http://localhost:3000/admin |
| API docs | http://localhost:8001/docs |
| Database viewer (Adminer) | http://localhost:8080 (server `db`, user and password `funda`) |

`sh prototype/up.sh` does the same and waits until the API answers.

## What you'll see

Plux has five screens plus onboarding: **Today**, **Notebook**, **Plan**, **Arena** and **You**. Their code is in `frontend/app/riffs/`.
| | |
| --- | --- |
| ![Onboarding](docs/img/onboarding.png) | ![Today](docs/img/today.png) |
| Onboarding: the chat that sets up the student | Today: what to do now |
| ![Plan](docs/img/plan.png) | ![Arena](docs/img/arena.png) |
| Plan: the semester and week, with the reason | Arena: practice and mock tests |
| ![Notebook](docs/img/notebook.png) | ![You](docs/img/you.png) |
| Notebook: the student's notes | You: beliefs, proof, settings and memory |
| ![Talk](docs/img/talk.png) | |
| Talk: ask the Professor | |

Screenshots show one synthetic student. TO CHECK: a full `docker compose up` on a clean `v2-final` checkout (T288), and an Admin screenshot.
 TODO (T288): say here how `docker compose up` serves them; today compose's `web` service builds `prototype/web`.

**Speech.** Speech in runs in the student's browser (Parakeet); the voice is made by the `tts` container (Supertonic 3) on CPU. Nothing leaves the compose network. `SPEECH=off` hides every speech control.

**Images.** Base images (`python:3.12-slim`, `node:22-slim`, `pgvector/pgvector:pg16`, `adminer:4`) all publish linux/arm64. TODO: the pip and npm packages and the speech model downloads are not yet checked on arm64.

## 2. Configuration

Models are set by environment variables only (PS section 5): nothing is hard-coded. The defaults below are the models the prototype was tuned and tested on; they are the values in `prototype/.env.example`. Every call goes through LiteLLM.

| Variable | Default in `.env.example` | Meaning |
| --- | --- | --- |
| `LLM_MODEL` | `openrouter/openai/gpt-5.6-terra` | Chat model. Empty: template wording, no model calls |
| `LLM_API_KEY` | empty | Provider key. Never committed |
| `LLM_API_BASE` | empty | Other endpoint, such as a local server. Empty: the provider's own |
| `EMBEDDING_MODEL` | `openrouter/openai/text-embedding-3-large` | Embedder. Empty: word match only |
| `EMBEDDING_DIMENSIONS` | `768` | Vectors cut to this size. The graph's vectors at 768 ship in `seed_data/vectors/`, so a first start embeds nothing new |

`LLM_FAKE=1` fakes every model call offline. Retrieval floors in `prototype/api/retrieval_floors.json` were measured on the embedder above; for another model, measure again (`python -m evals.retrieval_port --write`). The file lists the other settings.

## 3. Architecture

![How a student turn flows through Plux](docs/img/architecture.svg)

| Part | What it does | Where |
| --- | --- | --- |
| Graph | Courses, topics, questions with keys, worked solutions | `seed_data/kg/`, loaded into Postgres |
| Engine | Belief per topic, proof rule, semester and week plans, one re-plan per block | the learning engine (code path: TODO confirm for v2) |
| Professor | Answers questions, words each change, proposes changes the student approves | `prototype/api/professor.py`, `explain.py` |

![What docker compose up starts](docs/img/compose-map.svg)

| Service | Port (this machine only) | Role |
| --- | --- | --- |
| `db` | 5433 | Postgres 16 with pgvector, database `funda`, volume `pgdata` |
| `api` | 8001 | The backend |
| `web` | 3000 | The app and `/admin`. TODO: compose builds `prototype/web`; confirm whether the five-screen v2 front end (`frontend/`) is served here |
| `adminer` | 8080 | Database viewer, version check to the internet removed |
| `tts` | none | Server voice, reachable only by `api` |

The only outbound call is to the model provider, from `api`, through LiteLLM. A test enforces it (section 5).

## 4. Data and reset

| Kind of data | Where it lives | How to view or edit |
| --- | --- | --- |
| Graph, vectors, course facts | `seed_data/` (JSON), loaded at startup | Admin, data and coverage pages |
| 132 synthetic demo students, plans, demo memories | Postgres `funda`, volume `pgdata`; seeded from the YAML under `evals/students/` (`profiles`, `named`, `cohort150/profiles`, `cohort150/named`: 60 + 3 + 64 + 5) | Admin, students page; `/api/admin/`; Adminer |
| Model call log and cache | Postgres schema `llm` | Admin, cost page; Adminer |

The 132 are the app's demo students. The 169-profile cohort in the submission ZIP (`data/student_profiles`) is a separate file, not what the app seeds.

An edit in Admin is logged and re-plans every affected student (the edit log shows how many were re-planned). Data survives `down` and restarts.

Two settings shape the seed (env vars on the `api` service in `prototype/compose.yaml`):

- `FUNDA_DEMO_DATE` (default `2026-10-21`, a teaching day after the mid-semester exams; 19 and 20 Oct are holidays): the real date every student's calendar starts on at seed or reset. Empty means the machine's date. Outside steps hide in exam weeks, so an exam-week date shows fewer of them. A change reaches existing students at the next reset.
- `FUNDA_DEMO_STUDENTS` (default `N01,C011,S037`): the walk-through students, first in lists and followed by the Board; `GET /api/demo/students` reads them.
- `DEMO_HISTORY` (default `1` in compose): each reset replays the walk-through students' two weeks before `FUNDA_DEMO_DATE` through their own routes (`prototype/api/demo_history.py`): Notebook saves, evening checks with a few evenings missed, and Arena rounds on their track, each row dated to its replayed evening. No model calls. Unset or `0` leaves them as seeded.

```sh
sh prototype/up.sh reset     # wipe the volume; the next start re-seeds
curl -X POST http://localhost:8001/api/admin/reset   # same as Admin, System, Reset: keeps containers, restores seed state
```

## 5. Development, tests, tracing

```sh
docker compose -f prototype/compose.yaml up -d db     # db only
uvicorn prototype.api.main:app --port 8000            # from the repo root
npm run dev                                           # in prototype/web
pytest prototype/api/tests                            # needs the db service; includes the egress test
```

Dev tracing is never in the submission: set the `LANGFUSE_*` keys in `prototype/.env` and see `prototype/compose.tracing.yaml`.

## 6. Troubleshooting and limits

- No answer on :8001 after a few minutes: `docker compose logs api | tail -30`.
- Replies look templated: `LLM_MODEL` or `LLM_API_KEY` is empty in `prototype/.env`.
- Ports bind to 127.0.0.1 only.
