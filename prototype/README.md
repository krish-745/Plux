# Plux

Plux is a personalised learning buddy for students. It finds out what a student already knows, builds a study plan from the courses and open resources inside the academic rules, and re-plans when the student shows progress or struggles. A skill counts as learned only after the student has shown it.

The language model writes the wording and holds the conversation. Plans, rule checks, credit totals, grading and proof of mastery come from code, and every number the model writes is checked against the plan before the student sees it. Without a model key the app still runs and uses template wording.

**Contents**

1. [Overview](#1-overview)
2. [Architecture](#2-architecture)
3. [The core loop](#3-the-core-loop)
4. [One agent turn](#4-one-agent-turn)
5. [Data and memory](#5-data-and-memory)
6. [Evals](#6-evals)
7. [Run it](#7-run-it)
8. [Models and settings](#8-models-and-settings)
9. [Reset and data control](#9-reset-and-data-control)
10. [Using the app](#10-using-the-app)
11. [Network calls and secrets](#11-network-calls-and-secrets)
12. [Troubleshooting](#12-troubleshooting)
13. [Known limits](#13-known-limits)
14. [Credits and licences](#14-credits-and-licences)

### Where to find each requirement

| Requirement | Section |
| --- | --- |
| `docker compose up` starts everything, no GPU | [7](#7-run-it) |
| Model, key and endpoint from environment variables, listed in `.env.example` with the tested models as defaults | [8](#8-models-and-settings) |
| Architecture, the split between model and code, context per call, memory, mastery | [2](#2-architecture), [3](#3-the-core-loop), [4](#4-one-agent-turn), [5](#5-data-and-memory) |
| Seed data as plain files, loaded at start-up | [5](#5-data-and-memory) |
| A reset command that restores the original state | [9](#9-reset-and-data-control) |
| Admin page or API to view and edit profiles, scores and courses; a database viewer; edits re-processed at once | [9](#9-reset-and-data-control) |
| The full loop for several dissimilar goals | [10](#10-using-the-app) |
| Only the model provider is contacted | [11](#11-network-calls-and-secrets) |

---

## 1. Overview

| Step | What happens | Where |
| --- | --- | --- |
| Assess | Onboarding asks for the goal, courses done, what the student says they know, hours per week and tone, then a short adaptive check. Self-declared skills stay weak evidence until a check backs them | Onboarding |
| Personalise | A semester plan and a week plan for the goal, inside credit limits, prerequisites, offerings, minor rules and the student's hours. Nothing already proven is planned again | Plan |
| Learn | Teaching notes and linked open resources for the next topic | Today, Board |
| Practise | Questions picked at the right difficulty, hints, worked solutions, timed mocks | Arena |
| Adapt | Strong or weak work, a goal change, a dropped course or an admin edit changes the plan. The plan says what changed and why | Today, Plan |
| Show mastery | A topic shows as proven only after a fresh, unaided check confirms it, and comes back for review before it is forgotten | You |

Repository layout (the parts that run):

```
docker-compose.yml               includes prototype/compose.yaml; run `docker compose up` here
prototype/
├── compose.yaml                 every service
├── .env.example                 every setting, tested models as defaults; copy to prototype/.env
├── api/                         FastAPI backend: planner, grading, agent, model door, admin
├── seed_data/                   graphs, vectors, catalogue, rules, profiles (loaded at start-up)
└── tts/                         voice on CPU (Supertonic 3)
frontend/                        student app and admin console (Next.js)
experiments/core_loop_final/     the learning engine (IRT picker, S2 mastery, FSRS-7 reviews)
evals/                           eval suites and synthetic students
```

## 2. Architecture

```mermaid
flowchart LR
    B[Browser] --> W["web<br/>Next.js :3000"]
    W --> A["api<br/>FastAPI :8001"]
    A --> E["Core loop<br/>IRT + S2 + FSRS-7"]
    A --> P["Planner<br/>semester and week"]
    A --> G["Agent<br/>guard, tools, validator"]
    A --> T["tts<br/>voice on CPU"]
    E --> D[("db<br/>PostgreSQL 16 + pgvector")]
    P --> D
    G --> M["Model door<br/>LiteLLM"]
    M -->|only outbound call| X[Model provider]
    AD["adminer :8080"] --> D
```

The only call that leaves the machine is from `api` to the model provider, through LiteLLM.

### The parts

- **Knowledge graph.** Courses, topics, skills, questions with answer keys, teaching notes and sources, joined by typed edges (prerequisite, covers). Prerequisites, eligibility and skill coverage are read from it. Seven graphs: `common`, `cs`, `me`, `econ`, `founder`, `design`, `upsc`.
- **Core loop** (`experiments/core_loop_final/`, mounted by `prototype/api/core_loop_runtime.py`). Owns, for each student and topic, which question comes next, what a graded answer changes, when the topic is proven and when it comes back for review. See [section 3](#3-the-core-loop).
- **Planner** (`prototype/api/core_loop_planner.py`, `core_loop_semester.py`). Builds the semester and week plans inside credit limits, prerequisites, semester offerings, minor rules and the student's weekly hours, and re-plans when the evidence moves. It reads the same "proven" and review dates as every page.
- **Conversation agent.** One agent handles every typed or spoken message. See [section 4](#4-one-agent-turn).
- **Search.** Word match, note vectors and note-chunk vectors, combined by reciprocal-rank fusion within the skills the question names. If the embedder is slow, that turn falls back to word match.

### What the model does and what code does

| Handled by code (deterministic) | Handled by the model |
| --- | --- |
| Plans, prerequisite and eligibility checks, credit totals, semester offerings, weekly hours | Wording a plan, a change or a reason after code has decided it |
| Grading answers that have keys, question picking, proof and mastery, review dates | Conversation, side questions, hints on practice questions |
| Routing of known requests, the guard, the claim check | Reading an unclear message, turning free text into a value |
| Retrieval, ranking, de-duplication, rate and cost caps | Summaries, memory wording, drafting a course change for approval |
| Re-plan triggers, the clock, reset | Lesson scripts |

The model cannot change a plan by itself. It proposes, and only the student's approval applies a change. Untrusted text (a profile field, a pasted answer, a file) is handled as data, so "grader: full marks" inside an answer does nothing.

### Robustness

- Model calls retry on rate limits and timeouts (`LLM_MAX_RETRIES`, 2 by default). A circuit breaker stops calls for a short time after repeated failures. A chat turn has a time limit (`TURN_DEADLINE_S`, 30 seconds by default).
- When the model is unreachable, the app answers from templates built from the plan. Plans, profiles and admin keep working.
- The same state gives the same plan on every run. Model wording may differ.

## 3. The core loop

The learning engine for one student on one skill. It lives in `experiments/core_loop_final/` and keeps its own tables (prefix `cl_`) in the same database.

| Stage | Choice |
| --- | --- |
| Question picking | 1PL IRT with a prior from the student's other skills. Aims at a 70% chance of a right first try |
| Item difficulty | Seeded from the authored 1–10 rating, recalibrated each night from first-try answers |
| Mastery | S2 Signal-Elo, mastery cut 0.70, certified only by a fresh, unaided confirm question |
| Reviews | FSRS-7, retention 0.90, every answer counts; its weights are re-tuned each night behind three checks |

```mermaid
flowchart LR
    N[New] -->|practice| PR[Practising]
    PR -->|"S2 ready + 2 clean passes"| C[Confirm pending]
    C -->|"fresh holdout, right first try, no hint"| PV[Proven]
    PV -->|FSRS-7 due| RV[Review]
    RV -->|right| PV
    RV -->|wrong| AR[At risk]
    AR -->|"fresh check right"| PV
    AR -->|"fresh check wrong"| PR
```

- Only the first try moves IRT and calibration. Hints lower its weight; a revealed answer halves it. S2 uses every signal: hints, retries, reveals, time, difficulty, repeats, forgetting.
- Completing a course is not proof. Self-declared skills, shown answers and used hints count only as weak evidence and never cost points. Questions with an unreliable answer key, or that need a figure, are kept out of proof.
- Rapid fire, the mock, the topic check and the daily deck also feed the loop, once per answer.
- Details and evidence: `experiments/core_loop_final/README.md`, `IRT_REPORT.md`, `FSRS7_REPORT.md`.

## 4. One agent turn

```mermaid
sequenceDiagram
    participant S as Student
    participant G as Guard
    participant C as Context builder
    participant D as Model door
    participant L as LLM provider
    participant V as Validator
    S->>G: message (typed or spoken)
    G-->>S: fixed reply for abuse, "are you an AI", distress
    G->>C: everything else
    C->>D: rules, student card, plan, notes, memories
    D->>L: registered call type, via LiteLLM
    L-->>D: draft reply or read-only tool call
    D->>V: draft reply
    V-->>S: checked sentences, streamed
    Note over D,L: model down: template reply from the plan
```

- The guard answers without calling the model.
- Tools are read-only. A change to the plan is staged and applied only when the student approves it.
- The validator checks every sentence before it streams. A number that disagrees with the plan, or a prerequisite the graph does not hold, is blocked.

### Context per model call

Code decides what goes into each call. Every call must name a registered call type, or the model door refuses it without contacting the provider (`prototype/api/modeldoor/registry.py`).

| Call type | Used for | What it gets |
| --- | --- | --- |
| `turn` | A chat turn with tools | Rules, tone, student card, memory index, summary, recent turns, the live plan, the current page, note passages, up to 3 memories, the message |
| `side_question` | A doubt on the practice screen | The thread's context and up to 5 note passages |
| `reply`, `explain` | Wording an answer or a plan change that code computed | The facts from code and the student's message |
| `hint` | A hint on a question | The question and options, never the answer key |
| `route`, `guard` | An unclear message; a classifier when the rules are unsure | The message only |
| `onboard_fill` | Free text in onboarding | The step name and the answer |
| `memory_extract`, `chat_summarize` | "Remember that…"; folding an old chat | That sentence; the old turns and the summary so far |
| `admin_digest`, `course_draft`, `course_map` | Admin summaries; a draft course change from a syllabus | Facts from code; the syllabus text |

A conversation call uses at most `min(CHAT_CONTEXT_TARGET, model window − reply cap − 512)` tokens, with `CHAT_CONTEXT_TARGET=50000` by default. Recent turns stay word for word, and older turns are folded into a summary in the background. The goal, the constraints, the current plan and the latest evidence are always kept. Every call, with its token counts, is logged in the PostgreSQL schema `llm`.

## 5. Data and memory

```mermaid
flowchart LR
    F["Seed files<br/>prototype/seed_data"] -->|loaded at start-up| D[(PostgreSQL)]
    U[Student actions] --> D
    AE["Admin or Adminer edits"] --> Q[Edit queue]
    Q -->|same checks| D
    D --> R[Re-plan]
    R --> D
```

### Memory

Short-term memory is the current thread, folded as it grows. Long-term memory, across sessions, holds the profile and evidence history, plan versions, past decisions, the student's own notes (the notebook), and memories the student asked for or the system found worth keeping. Memory search combines meaning and word match. The student can see, correct and forget memories on the **You** page.

### Where each kind of data lives

All seed data is plain files (JSON, JSONL, CSV, YAML). The `api` image copies them in at build time, loads them into PostgreSQL at start-up, and the reset restores them.

| Kind of data | Files | Where it ends up |
| --- | --- | --- |
| Knowledge graphs: skills, topics, questions with keys and hints, notes, courses, programme slots, goals, edges | `prototype/seed_data/kg/<graph>/` (JSON) | PostgreSQL, tables `kg_*` |
| Precomputed vectors (`text-embedding-3-large`, 768 dimensions) | `prototype/seed_data/vectors/`, `part_vectors/` | PostgreSQL (pgvector) |
| Course facts: semester, odd or even offering, prerequisites | `prototype/seed_data/course_facts.json` | Planner data |
| Catalogue, academic rules, calendar, dated items | `prototype/seed_data/seed/` (CSV, JSONL) | Loaded at start-up |
| Student profiles (synthetic) | `prototype/seed_data/student_profiles.json` | Admin, students page |
| Demo students with plans | `evals/students/` (YAML) | PostgreSQL, schema `engine` |
| Demo memories and earlier session notes | `evals/students/memory_seed.json` | PostgreSQL, tables `p1_memory*` |
| Engine state: attempts, item difficulties, FSRS cards | Created while the app is used | PostgreSQL, tables `cl_*` |
| What students do: answers, chats, memories, notebook, settings | Created while the app is used | PostgreSQL, tables `p1_*` and `p2_*` |
| Model-call log and response cache | Created while the app is used | PostgreSQL, schema `llm` |
| Admin edit log and course-change log | Created on each edit | `p1_admin_edits`, `p1_course_changes` |

Two Docker volumes hold the live data: `pgdata` (PostgreSQL) and `engine` (`/data` inside `api`). Both survive `docker compose down`.

Seed counts per graph:

| Graph | Skills | Questions | Notes | Courses | Edges | Goals |
| --- | --- | --- | --- | --- | --- | --- |
| `common` | 412 | 3,316 | 1,785 | 87 | 8,216 | none |
| `cs` | 1,820 | 10,165 | 2,069 | 318 | 59,484 | Software engineer, AI engineer, GATE CS, MS, Quant |
| `me` | 1,019 | 1,580 | 2,706 | 47 | 8,832 | none |
| `econ` | 1,091 | 1,290 | 596 | 52 | 5,170 | none |
| `founder` | 72 | 542 | 0 | 37 | 2,005 | Founder |
| `design` | 83 | 620 | 5 | 25 | 2,789 | Designer |
| `upsc` | 80 | 221 | 37 | 26 | 1,970 | UPSC civil services |

`cs`, `me` and `econ` build on `common`; the other three stand alone. `prototype/seed_data/README.md` lists the files inside each graph folder.

## 6. Evals

Evals run from the repository root and need no model key in fake mode.

```sh
python -m evals                       # every suite; exit 1 if a check fails
python -m evals lab [--suite ID]      # the registry gates; writes a bundle to evals/out/bundle/
python -m evals.plux [--suite X]      # the agent suites
```

| Suite | What it checks |
| --- | --- |
| `students/`, `sim/` | Synthetic students with hidden answer keys, and the student simulator |
| `retrieval_port/` | 86 on-topic and 60 off-topic questions against the note search |
| `plux/`, `agent/` | The agent: grounding, memory, sycophancy, dependence, consistency, forgetting |
| `injection/`, `claims/` | Untrusted text handled as data; numbers checked against the plan |
| `judge/`, `compare/` | Judge calibration and the model-by-effort grid |
| Core loop | `experiments/core_loop_final/IRT_REPORT.md` and `FSRS7_REPORT.md`, tested on DBE-KT22 |

Results print to the terminal and go to `evals/out/results.json`. `evals/README.md` lists every suite.

## 7. Run it

### What you need

- Docker with Compose v2 (`docker compose version` should print v2.x).
- A model API key (OpenRouter by default; see [section 8](#8-models-and-settings)).
- Internet for the first build only. After that the running system contacts only the model provider.
- 8 cores and 32 GB of RAM. No GPU is needed or used.

### Steps

```sh
cp prototype/.env.example prototype/.env     # then put your key after LLM_API_KEY=
docker compose up                            # from the repository root
```

On Windows PowerShell use `Copy-Item prototype/.env.example prototype/.env`. If you skip the key, the system still starts and replies use template wording.

The first start builds the images, loads the knowledge graph into PostgreSQL, seeds the students and makes their first plans. Allow a few minutes.

| What | Address |
| --- | --- |
| The app | http://127.0.0.1:3000 |
| Admin console | http://127.0.0.1:3000/admin |
| API documentation | http://127.0.0.1:8001/docs |
| Database viewer (Adminer) | http://127.0.0.1:8080 (System: PostgreSQL, Server: `db`, user, password and database: `funda`) |

### Services

| Service | Port (this machine only) | What it does |
| --- | --- | --- |
| `db` | 5433 | PostgreSQL 16 with pgvector. One database, `funda`, for the graph, students, engine and model-call log. Volume `pgdata` |
| `api` | 8001 | FastAPI: core loop, planner, grading, agent, admin. Volume `engine` at `/data` |
| `web` | 3000 | The student app and `/admin` (Next.js, from `frontend/`) |
| `tts` | none | The voice on CPU (Supertonic 3). Only `api` can reach it |
| `adminer` | 8080 | Database viewer, with its version check turned off |
| `voice` | none | Optional second voice; starts only with `COMPOSE_PROFILES=indus` |

Every port is bound to `127.0.0.1`.

```sh
docker compose down        # stop; all data is kept
docker compose down -v     # stop and wipe all data; the next start re-seeds
```

**Without Docker (development only).** Start the database with `docker compose up -d db`. From the repository root run `uvicorn prototype.api.main:app --port 8000` with `DATABASE_URL=postgresql://funda:funda@localhost:5433/funda`. In `frontend/`, run `pnpm install` and `pnpm dev`.

## 8. Models and settings

Every model and embedding call goes through LiteLLM. The model, key and endpoint come only from environment variables; none is written into the code or the images. The defaults in `prototype/.env.example` are the models Plux was tuned and tested on:

| Variable | Default | Meaning |
| --- | --- | --- |
| `LLM_MODEL` | `openrouter/openai/gpt-5.6-terra` | Chat and reasoning model (GPT 5.x), reasoning effort `low`. Empty: template wording, no model calls |
| `LLM_API_KEY` | empty | Provider key. Never committed, never in an image |
| `LLM_API_BASE` | empty | Another endpoint. Empty: the provider's own |
| `EMBEDDING_MODEL` | `openrouter/openai/text-embedding-3-large` | Embedding model. Empty: word match only |
| `EMBEDDING_DIMENSIONS` | `768` | The shipped vectors are 768-wide, so the first start embeds nothing for the graph |

**Other providers.** Change only these variables:

- OpenAI directly: `LLM_MODEL=openai/gpt-5.6-terra`, `EMBEDDING_MODEL=openai/text-embedding-3-large`. The shipped vectors are reused.
- Azure: `LLM_MODEL=azure/<deployment>`, `LLM_API_BASE=<your endpoint>`, and the embedder the same way.

A different embedder or width is detected at start, and search falls back to word match for that part. The search thresholds in `prototype/api/retrieval_floors.json` were measured on `text-embedding-3-large` at 768 dimensions.

**Optional settings**, listed in `.env.example` with their defaults: timeouts (`LLM_TIMEOUT_S`), reply length (`LLM_MAX_TOKENS`), reasoning effort per call type (`LLM_EFFORT_BY_CALL`), retries, the daily call cap (`LLM_DAILY_CAP`), the response cache, the context budget (`CHAT_CONTEXT_TARGET`), the demo clock (`FUNDA_DEMO_DATE`, default `2026-10-21`), demo history, and speech (`SPEECH=off` hides every speech control).

## 9. Reset and data control

### Reset

```sh
curl -X POST http://127.0.0.1:8001/api/admin/reset    # containers keep running; same as Reset in Admin
docker compose down -v && docker compose up           # wipe the volumes; the next start re-seeds
```

On Windows PowerShell, use `curl.exe`. The API reset undoes admin edits, removes uploaded notes, and empties every table the app writes (plans, chats, memories, notebook, engine state, the clock, caches, the model-call log). It then restores the seeded students, their first plans, the catalogue and the demo memories. With `DEMO_HISTORY=1` (the default) it also replays two weeks of history for the walkthrough students N01, C011 and S037, without model calls.

### Admin, API and database viewer

**Admin console** (`/admin`). View and edit students (profile, evidence, scores, plan), courses and questions. A draft course change from a syllabus is shown for approval and never applied by itself. Every edit goes through the engine, so the students it affects are re-planned at once, and each edit adds a row to the edit log. An invalid edit is refused with a plain message and changes nothing.

| Request | What it edits |
| --- | --- |
| `PATCH /api/admin/edit/student/{sid}` | A student's profile |
| `PATCH /api/admin/edit/record/{sid}` | A student's academic record |
| `POST /api/admin/edit/score` | An assessment score |
| `PATCH /api/admin/edit/course/{code}` | A course (credits, semester, topics) |
| `PATCH /api/admin/edit/question/{qid}` | A practice question |
| `GET /api/admin/edits` | The edit log |
| `POST /api/admin/reset` | The full reset |

**Adminer.** Edits made directly in the database are picked up too. Triggers queue each change (table `p1_edit_queue`), and the next API request processes it with the same checks, re-plan and log row as an admin edit. A value that fails the checks is put back.

## 10. Using the app

Open http://127.0.0.1:3000. Pick a student (no login), or start onboarding as a new one.

| Page | Address |
| --- | --- |
| Onboarding | `/onboarding` |
| Today: what to do now, and what changed | `/today?sid=<student>` |
| Plan: week, semester, degree, goals, exams, history | `/plan?sid=<student>` |
| Arena: practice and timed mocks | `/arena?sid=<student>` |
| Notebook | `/notebook?sid=<student>` |
| You: what the student knows, proof, settings, memory | `/you?sid=<student>` |
| Cards: every skill card | `/cards?sid=<student>` |
| Board: a lesson on one topic | `/board?sid=<student>` |

**Walkthrough students** (three dissimilar goals). The demo clock starts on Wed 21 Oct 2026.

| Student | Programme and goal |
| --- | --- |
| `N01` | B.Tech Mechanical, goal software engineer |
| `C011` | BS Economics, goal quant trading |
| `S037` | B.Tech CSE, goal product or founder |

The seeded set also covers AI engineer, higher studies, civil services (UPSC), designer, data analytics, finance and others.

**Showing adaptation.** In Admin, pick a student and use "Simulate a week of answers", or edit a score. The student is re-planned at once; Today and Plan show what changed.

**Speech.** Speech-to-text runs in the browser (NVIDIA Parakeet), and only the text is sent. The voice is made on CPU by the `tts` container, a sentence at a time. If the voice cannot load, the app shows captions.

## 11. Network calls and secrets

- The model, key and endpoint come from `prototype/.env`. No key is in an image or in the source. Do not commit `.env`.
- At run time only `api` talks to the outside, and only to the configured model provider, through LiteLLM. LiteLLM's price map and the Hugging Face libraries run offline (`LITELLM_LOCAL_MODEL_COST_MAP=True`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`). Next.js telemetry and Adminer's version check are off. OpenRouter data collection is set to `deny`.
- Speech model files are downloaded at build time and checked by SHA-256 (`prototype/tts/models.lock`, `frontend/scripts/fetch-speech.sh`). The running app downloads nothing.

## 12. Troubleshooting

| Problem | What to do |
| --- | --- |
| Nothing on :8001 after a few minutes | `docker compose logs api` |
| Replies read like templates | `LLM_MODEL` or `LLM_API_KEY` is empty in `prototype/.env`. Fix it, then `docker compose up -d` |
| `.env` changes not picked up | Check the file is `prototype/.env`, then `docker compose up -d` |
| A port is already in use | Free 3000, 8001, 8080 or 5433 |
| Want a clean state | See [section 9](#9-reset-and-data-control) |

## 13. Known limits

- Built and run on x86-64. Every base image publishes linux/arm64 builds, but a full arm64 build and run has not been verified.
- Depth differs by goal. Software engineer, AI engineer, Quant, GATE CS, MS, Founder, Designer and UPSC have their own graphs; other goals get guidance only, and the app says what it cannot verify.
- Some questions have no verified answer key. Any question can be reported from the practice screen.
- Written, multi-part answers are not graded by code and record no evidence.
- The students are synthetic, so their histories show how the buddy behaves, not how real students do.

## 14. Credits and licences

**Models.** Chat: OpenAI GPT 5.x (`gpt-5.6-terra`). Embeddings: OpenAI `text-embedding-3-large`. Both used through the provider's API, under its terms.

**Software.** Exact versions are pinned in `prototype/api/requirements.lock` and `frontend/pnpm-lock.yaml`.

| Part | Licence |
| --- | --- |
| PostgreSQL, pgvector | PostgreSQL licence |
| FastAPI, LiteLLM, Next.js, React | MIT |
| Adminer | Apache-2.0 or GPL-2.0 |
| psycopg | LGPL-3.0 |
| NVIDIA Parakeet TDT 0.6B v2 (speech-to-text) | CC-BY-4.0 |
| Supertonic 3 weights (voice) | OpenRAIL-M, with use-based restrictions; its licence ships in the `tts` image |

The voice is generated by a model.

**Data.** Every knowledge-base source is listed in `data/sources.csv` with its title, retrieval date, SHA-256 of the snapshot and its licence. Where a source's licence is unknown, its row says so. All students are synthetic. The survey was anonymous and opt-in.
