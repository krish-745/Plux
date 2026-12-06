# Plux (team 5709)

Plux is a personalised learning buddy for students. It finds out what a student already knows, builds a study plan from the institute's courses and open resources inside the academic rules, and re-plans when the student shows progress or struggles. A skill counts as learned only after the student has shown it.

The language model writes the wording and holds the conversation. Plans, rule checks, credit totals, grading and proof of mastery come from code, and every number the model writes is checked against the plan before the student sees it. Without a model key the app still runs and uses template wording.

**Contents**

1. [What is in the submission](#1-what-is-in-the-submission)
2. [Setup and run](#2-setup-and-run)
3. [Models and settings](#3-models-and-settings)
4. [Architecture](#4-architecture)
5. [Where each kind of data lives](#5-where-each-kind-of-data-lives)
6. [Seed data and knowledge base: two copies](#6-seed-data-and-knowledge-base-two-copies)
7. [Reset](#7-reset)
8. [Data control: admin, API and database viewer](#8-data-control-admin-api-and-database-viewer)
9. [Using the app](#9-using-the-app)
10. [Network calls and secrets](#10-network-calls-and-secrets)
11. [Troubleshooting](#11-troubleshooting)
12. [Known limits](#12-known-limits)
13. [Credits and licences](#13-credits-and-licences)

### Where to find each requirement

| Requirement | Section |
| --- | --- |
| `docker compose up` starts everything, no GPU | [2](#2-setup-and-run) |
| Model, key and endpoint from environment variables, listed in `.env.example` with the tested models as defaults | [3](#3-models-and-settings) |
| Architecture, the split between model and code, context per call, memory, mastery | [4](#4-architecture) |
| Seed data as plain files, loaded at start-up | [5](#5-where-each-kind-of-data-lives), [6](#6-seed-data-and-knowledge-base-two-copies) |
| A reset command that restores the original state | [7](#7-reset) |
| Admin page or API to view and edit profiles, scores and courses; a database viewer; edits re-processed at once | [8](#8-data-control-admin-api-and-database-viewer) |
| The full loop for several dissimilar goals | [9](#9-using-the-app) |
| Only the model provider is contacted | [10](#10-network-calls-and-secrets) |

---

## 1. What is in the submission

After unzipping `5709_endterm_submission.zip` you get this layout:

```
5709_endterm_submission/
├── prototype/                     the complete system (this README)
│   ├── docker-compose.yml         starts every service; run Docker Compose from this folder
│   ├── .env.example               every setting, with the tested models as defaults; copy to .env
│   ├── README.md                  this file
│   ├── backend/                   API, planning engine, knowledge-graph builder, agent (FastAPI, Python)
│   ├── frontend/                  student app and admin console (Next.js)
│   ├── tts/                       voice service on CPU (Supertonic 3)
│   └── seed_data/                 everything the app loads at start-up (copied into the API image)
│       ├── kg/                    the seven knowledge graphs (JSON)
│       ├── vectors/, part_vectors/  precomputed embeddings (text-embedding-3-large, 768 dimensions)
│       ├── seed/                  catalogue, academic rules, calendar, dated items (CSV, JSONL)
│       ├── course_facts.json, resource_solutions.json, student_profiles.json
│       └── generators/            the scripts that built the graphs and vectors
├── data/                          data and knowledge base deliverables
│   ├── knowledge_base/            course catalogue, academic rules, learning-resource tables
│   ├── seed_data/                 a copy of prototype/seed_data/ (see section 6)
│   ├── schema.md                  the knowledge base schema
│   ├── sources.csv                every source, with licence and snapshot hash
│   ├── student_profiles.json      the synthetic student profiles
│   ├── student_profiles_dictionary.md, profile_edge_tags.csv  field meanings and edge-case tags
│   └── survey_summary.pdf         summary of the student survey
├── report/5709_endterm_report.pdf     the technical report
├── product/5709_ux_design.pdf         the UX design
└── demo/5709_demo.mp4                 the 3 to 5 minute demo video
```

## 2. Setup and run

### What you need

- Docker with Compose v2 (`docker compose version` should print v2.x).
- A model API key (OpenAI by default, or OpenRouter; see [section 3](#3-models-and-settings)).
- Internet for the first build only. The build downloads Python and Node packages, the base images and the speech model files. After that the running system contacts only the model provider.
- The target machine is linux/arm64 with 8 cores and 32 GB of RAM. No GPU is needed or used.

### Step 1: go to the `prototype/` folder

Every command in this README runs from the `prototype/` folder, the one that holds `docker-compose.yml`.

```sh
cd 5709_endterm_submission/prototype
```

### Step 2: make the `.env` file from `.env.example`

`.env.example` lists every setting. Copy it to a file named `.env` in the same folder:

```sh
cp .env.example .env              # Linux / macOS
copy .env.example .env            # Windows Command Prompt
Copy-Item .env.example .env       # Windows PowerShell
```

Open `.env` and put your key after `LLM_API_KEY=`. Leave the other values as they are; they are the models Plux was tuned and tested on.

```
LLM_MODEL=openai/gpt-5.6-terra
LLM_API_KEY=<your key here>
LLM_API_BASE=
EMBEDDING_MODEL=openai/text-embedding-3-large
EMBEDDING_DIMENSIONS=768
```

If you skip this step the system still starts. Replies then use template wording, and the app says the model is unavailable.

### Step 3: start everything

```sh
docker compose up
```

Run this in `prototype/` with no extra arguments. Compose reads `docker-compose.yml` and `.env` from the folder you are in. To keep the terminal free, use `docker compose up -d` and follow the API logs with `docker compose logs -f api`.

The first start builds the images, loads the knowledge graph into PostgreSQL, seeds the students and makes their first plans. Allow a few minutes. Later starts are much faster.

### Step 4: open the app

| What | Address |
| --- | --- |
| The app (onboarding, or Today for a chosen student) | http://localhost:3000 |
| Admin console (students, scores, courses, time, reset) | http://localhost:3000/admin |
| API documentation | http://localhost:8001/docs |
| Database viewer (Adminer) | http://localhost:8080 (System: PostgreSQL, Server: `db`, Username: `funda`, Password: `funda`, Database: `funda`) |

### Services that `docker compose up` starts

| Service | Port (this machine only) | What it does | Source |
| --- | --- | --- | --- |
| `db` | 5433 | PostgreSQL 16 with pgvector. One database, `funda`, for the graph, the students, the engine and the model-call log. Volume `pgdata` | image (pinned by digest) |
| `api` | 8001 | The backend (FastAPI): engine, planner, grading, the conversation agent, admin. Volume `engine` at `/data` | `backend/` and `seed_data/` |
| `web` | 3000 | The student app and `/admin` (Next.js) | `frontend/` |
| `tts` | none | The voice, on CPU. Only `api` can reach it | `tts/` |
| `adminer` | 8080 | Database viewer, with its internet version check turned off | image (pinned by digest) |

Every port is bound to `127.0.0.1`, so nothing is exposed to the network.

### Stopping

```sh
docker compose down        # stop; all data is kept
docker compose down -v     # stop and wipe all data; the next start re-seeds (see section 7)
```

### Development without Docker (optional)

Start only the database with `docker compose up -d db`. Then, from `backend/`, run `uvicorn prototype.api.main:app --port 8000` with `DATABASE_URL=postgresql://funda:funda@localhost:5433/funda`. In `frontend/`, run `pnpm install` and `pnpm dev` (the dev server listens on port 5190 and calls the API at `http://127.0.0.1:8000`). Docker is the supported route; this is only for working on the code.

## 3. Models and settings

Every model and embedding call goes through LiteLLM. The model, key and endpoint come only from environment variables. No model name, key or endpoint is written into the code or the images.

The defaults in `.env.example` are the models the solution was tuned and tested on:

| Variable | Default | Meaning |
| --- | --- | --- |
| `LLM_MODEL` | `openai/gpt-5.6-terra` | Chat and reasoning model (GPT 5.x family), reasoning effort `low`. Empty: template wording, no model calls |
| `LLM_API_KEY` | empty | Provider key. Never committed, never in an image |
| `LLM_API_BASE` | empty | Another endpoint. Empty: the provider's own |
| `EMBEDDING_MODEL` | `openai/text-embedding-3-large` | Embedding model. Empty: word match only |
| `EMBEDDING_DIMENSIONS` | `768` | Vectors are cut to this size. The shipped vectors are 768-wide, so the first start embeds nothing for the graph |

**Other providers.** Change only these variables:

- OpenRouter: `LLM_MODEL=openrouter/openai/gpt-5.6-terra`, `EMBEDDING_MODEL=openrouter/openai/text-embedding-3-large`, and an OpenRouter key. This reuses the same precomputed vectors.
- Azure: `LLM_MODEL=azure/<deployment>`, `LLM_API_BASE=<your endpoint>`, and the embedder the same way.

A different embedder or width is detected at start, and the app falls back to word search for that part. The search thresholds in `backend/prototype/api/retrieval_floors.json` were measured on `text-embedding-3-large` at 768 dimensions.

**Optional settings.** `.env.example` lists them with their defaults, commented out: timeouts (`LLM_TIMEOUT_S`), reply length (`LLM_MAX_TOKENS`), reasoning effort, retries, the daily call cap (`LLM_DAILY_CAP`), the response cache, the demo clock (`FUNDA_DEMO_DATE`, default `2026-10-21`), demo history, and the speech options (`SPEECH=off` hides every speech control).

## 4. Architecture

`docker compose up` starts five services on one network. Every port is bound to `127.0.0.1`, and no GPU is used. Code plans, grades and proves. The model only words things, and it is reached through one module, the model door.

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontFamily':'Allo, Inter, sans-serif','fontSize':'15px','primaryColor':'#ece6dc','primaryTextColor':'#16171a','primaryBorderColor':'#e2ddd3','lineColor':'#5a5d63','clusterBkg':'#fbfaf7','clusterBorder':'#e2ddd3','edgeLabelBackground':'#fbfaf7'}}}%%
flowchart LR
  B["Browser<br/>student app<br/>speech to text (Parakeet)"]:::wash
  subgraph net["docker compose network (127.0.0.1 only)"]
    W["web :3000<br/>Next.js app + /admin"]:::wash
    subgraph api["api :8001 (FastAPI)"]
      P["Planner + verifier"]:::code
      E["Learning engine<br/>IRT proof, FSRS-7"]:::code
      A["Agent<br/>guard, context, 15 tools"]:::code
      D["Model door"]:::model
    end
    DB[("db :5433<br/>PostgreSQL 16 + pgvector<br/>~115 tables, 8 groups")]:::wash
    T["tts<br/>voice on CPU (Supertonic 3)"]:::wash
    AD["adminer :8080"]:::wash
  end
  L["LiteLLM"]:::model
  M["Model provider<br/>chat + embeddings"]:::model
  B --> W --> api
  api --> DB
  api --> T
  AD --> DB
  A --> D --> L --> M
  classDef code fill:#d9874a,color:#ffffff,stroke:#d9874a
  classDef model fill:#5a82bd,color:#ffffff,stroke:#5a82bd
  classDef wash fill:#ece6dc,color:#16171a,stroke:#e2ddd3
```

Orange is code that decides. Blue is the model. The model door → LiteLLM → provider path is the only traffic that leaves the machine. Without a key, templates answer, and plans, grading and admin keep working.

### The parts

- **Knowledge graph.** Courses, topics, skills, questions with answer keys, teaching notes and sources, joined by typed edges (prerequisite, covers). Prerequisites, eligibility and skill coverage are read from it. Seven graphs: `common`, `cs`, `me`, `econ`, `founder`, `design`, `upsc`.
- **Learning engine.** Keeps a belief for each skill built from evidence (checks, answers, grades, self-declared skills, each with a source and a strength). It applies the proof rule (see [Mastery](#mastery)) and schedules reviews of proven skills with FSRS-7.
- **Planner and verifier.** Builds the semester and week plans inside credit limits, prerequisites, semester offerings, minor rules and the student's weekly hours. Every plan is verified before it is shown. A change makes a new plan version, tied to the event that caused it, and it can be undone.
- **Conversation agent.** One agent handles every typed or spoken message. A guard runs first and answers abuse, "are you an AI" and distress with fixed replies, without calling the model. The agent then builds the context in code and runs a tool loop. A change to the plan is staged and applied only when the student approves it. A validator checks every sentence before it streams to the student, and a reply that names a prerequisite the graph does not hold is blocked.
- **Search.** Plux searches the student's notes before calling the model. Word match, note vectors and note-chunk vectors are combined by reciprocal-rank fusion within the skills the question names. A main-lane reply that cites no note is labelled *Not from your notes*. Embeddings slower than 2.5 seconds fall back to word match for that turn.
- **Speech.** Speech to text runs in the student's browser (Parakeet), and only the text is sent. Text to speech runs on CPU in the `tts` container (Supertonic 3), which only `api` can reach.

### One agent turn

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontFamily':'Allo, Inter, sans-serif','fontSize':'15px','lineColor':'#5a5d63','primaryTextColor':'#16171a'}}}%%
flowchart TD
  S["Student message<br/>typed or spoken"]:::wash --> G["Guard<br/>fixed reply for abuse or distress, no model"]:::code
  G --> C["Context built by code<br/>target 50,000 tokens"]:::code
  C --> MP["Model proposes<br/>tools offered by lane"]:::model
  MP --> CC["Code computes and checks<br/>validator on every sentence"]:::code
  CC --> K["Card shows what moves<br/>staged, nothing applied"]:::wash
  K --> AP["Student approves<br/>new plan version, undoable"]:::code
  MP -. "remember / recall / forget" .-> MG["Memory gate<br/>40 live notes, 5 saves a turn"]:::wash
  classDef code fill:#d9874a,color:#ffffff,stroke:#d9874a
  classDef model fill:#5a82bd,color:#ffffff,stroke:#5a82bd
  classDef wash fill:#ece6dc,color:#16171a,stroke:#e2ddd3
```

**Context per turn**, rebuilt every turn with the stable layers first (token caps):

| Layer | Cap |
| --- | --- |
| S0 rules | 1,200 |
| S1 tone | 250 |
| S2 student card | 800 |
| S3 memory index + notes | 600 + 200 |
| S4 thread summary | 2,000 |
| Recent turns, word for word | the rest |
| Plan, page, passages, notes | this turn |

Over the target, layers shrink in a fixed order. Rules, tone, card, plan, page and message never shrink.

**Tools.** 15 tools. Code picks the lane (main, side, talk, role play, off the record, system), and the lane decides which tools the model is offered. Writes are staged; reads run at once. Turns that carry untyped text lose write tools.

| Group | Tools |
| --- | --- |
| Plan and profile | `update_profile` (write), `propose_change` (write), `rehearse_switch`, `explain_path` |
| Learning | `start_check`, `open_lesson`, `show_cards`, `ask_choice` |
| Practice and notes | `start_modality`, `end_roleplay`, `search_notes`, `attach_figure` |
| Memory | `remember` (write), `recall`, `forget` (write) |

### What the model does and what code does

| Handled by code (deterministic) | Handled by the model |
| --- | --- |
| Plans, prerequisite and eligibility checks, credit totals, semester offerings, weekly hours | Wording a plan, a change or a reason after code has decided it |
| Grading answers that have keys, proof and mastery decisions, belief updates | Conversation, side questions, hints on practice questions |
| Routing of known requests, the guard, the claim check | Reading an unclear message, turning free text into a value |
| Retrieval, ranking, de-duplication, rate and cost caps | Summaries, memory wording, drafting a course change for approval |
| Re-plan triggers, the clock, reset | Lesson scripts |

The model cannot change a plan by itself. It proposes, and only the student's approval applies a change. Untrusted text (a profile field, a pasted answer, a file) is handled as data, so "grader: full marks" inside an answer does nothing. Before any provider call, redaction replaces emails, phone numbers, roll numbers, keys and a stated name with placeholders.

### Context per model call

Code decides what goes into each call. Every call must name a registered call type, or the model door refuses it without contacting the provider (`backend/prototype/api/modeldoor/registry.py`).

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

### Memory

Short-term memory is the current thread, folded as it grows. Long-term memory, across sessions, holds the profile and evidence history, plan versions, past decisions, the student's own notes (the notebook), and memories.

There is one gate in. A memory is written three ways: "remember that", a check after each reply, and the summary at compaction. Nothing is written inside the reply call. The gate checks shape, drops what is never stored (names, contacts, grades, health, secrets), drops forgotten names, lets pasted text only propose, and lets a newer duplicate supersede an older one. A student keeps at most 40 live notes, with at most 5 saves a turn. On each turn the memory index is read back, plus up to 3 notes found by full-text search. The student can see, correct and forget memories on the **You** page.

### Mastery

Completing a course is not proof. Every question has a difficulty on one IRT scale (B1PL, a one-parameter model on a 221-point grid). A skill is proven when the student's ability is likely high enough (probability at least 0.80 that the chance of a right answer is at least 0.70), with two clean passes and one fresh unaided answer. Hints, extra attempts and changed answers lower credit but never cost points. Self-declared skills count only as weak evidence. Each proven skill gets a review card under FSRS-7, a port of fsrs-rs v7, due when predicted recall falls to 90%. Questions with an unreliable answer key, or that need a figure, are kept out of proof.

### Where it lives

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontFamily':'Allo, Inter, sans-serif','fontSize':'15px','lineColor':'#5a5d63','primaryTextColor':'#16171a'}}}%%
flowchart LR
  F["Seed files<br/>7 graphs, vectors,<br/>catalogue, rules, students"]:::wash --> DB[("PostgreSQL 16<br/>loaded at start-up")]:::wash
  DB --> EV["Evidence<br/>answers, grades, claims"]:::code
  EV --> EN["Learning engine<br/>IRT, proof, FSRS-7"]:::code
  EN --> PL["Planner + verifier<br/>new plan version"]:::code
  PL --> AG["Agent explains<br/>model words, code checks"]:::model
  ED["Admin page or Adminer edit"]:::wash -- "queued, re-plans at once" --> PL
  classDef code fill:#d9874a,color:#ffffff,stroke:#d9874a
  classDef model fill:#5a82bd,color:#ffffff,stroke:#5a82bd
  classDef wash fill:#ece6dc,color:#16171a,stroke:#e2ddd3
```

One database, about 115 tables in eight groups: the course graph (courses, skills, notes), retrieval (pgvector passages), the question bank (items, keys, sources), the learner engine (answers, fits, FSRS), agent memory (notes, log, forgets), conversations (turns, tool calls), plans (versions, calendar) and model calls (call log, cache).

### Robustness

- The model door retries rate limits, timeouts and provider errors at most twice (`LLM_MAX_RETRIES`, 2 by default), honouring `Retry-After`, within 12 seconds for a call the student waits on and 60 for background work.
- A circuit breaker opens for 30 seconds after five provider failures in a minute and sends calls straight to the code fallback. A chat turn has a time limit (`TURN_DEADLINE_S`, 30 seconds by default).
- When the model is unreachable, the app answers from templates built from the plan. Plans, profiles and admin keep working. Writes apply only after checks, so a slow turn never leaves half a change.
- The same state gives the same plan on every run. Model wording may differ.
- Cost is bounded by low reasoning effort, per-call token caps, a daily ceiling of 500 model calls and 5,000 embedding calls (`LLM_DAILY_CAP`), and precomputed embeddings.

## 5. Where each kind of data lives

All seed data is plain files (JSON, JSONL, CSV, YAML) in known folders. The `api` image copies `seed_data/` in at build time, loads it into PostgreSQL at start-up, and the reset restores it.

| Kind of data | Files (paths from `prototype/`) | Where it ends up |
| --- | --- | --- |
| Knowledge graphs: skills, topics, questions with answer keys and hints, teaching notes, courses, programme slots, goals, edges | `seed_data/kg/<graph>/` (JSON), one folder per graph | PostgreSQL, tables `kg_*` |
| Precomputed vectors (`text-embedding-3-large`, 768 dimensions) | `seed_data/vectors/`, `seed_data/part_vectors/` | PostgreSQL (pgvector) |
| Course facts: semester, odd or even offering, prerequisites | `seed_data/course_facts.json` | The planner's data in PostgreSQL |
| Problem-set solutions and their sources | `seed_data/resource_solutions.json` | PostgreSQL |
| Catalogue, academic rules, calendar, dated items (exams, opportunities, projects) | `seed_data/seed/` (CSV, JSONL) | Loaded at start-up |
| Student profiles (the full synthetic set) | `seed_data/student_profiles.json` | Admin, students page |
| Demo students with plans: 132 synthetic (60 + 3 + 64 + 5) | `backend/evals/students/` (`profiles/`, `named/`, `cohort150/profiles/`, `cohort150/named/`, YAML) | PostgreSQL, schema `engine` |
| Demo memories and earlier session notes | `backend/evals/students/memory_seed.json` | PostgreSQL, tables `p1_memory*` |
| Scripts that built the graphs and vectors | `seed_data/generators/` | Not run by the app; kept to show how the data was made |
| What students do: answers, scores, chats, memories, notebook, settings, onboarding | Created while the app is used | PostgreSQL, tables `p1_*` and `p2_*` |
| Model-call log and response cache | Created while the app is used | PostgreSQL, schema `llm` |
| Admin edit log and course-change log | Created on each edit | PostgreSQL, tables `p1_admin_edits`, `p1_course_changes` |

Two Docker volumes hold the live data: `pgdata` (the PostgreSQL files) and `engine` (the engine's working folder, `/data` inside `api`). Both survive `docker compose down` and restarts.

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

`cs`, `me` and `econ` build on `common`; the other three stand alone. `seed_data/README.md` lists the files inside each graph folder.

## 6. Seed data and knowledge base: two copies

The seed data and the knowledge base each appear twice in the submission, once under `prototype/` and once under `data/`. The two copies are identical, file for file.

| Content | Copy the app uses | Copy for reviewers |
| --- | --- | --- |
| Seed data (graphs, vectors, course facts, solutions, student profiles, generators) | `prototype/seed_data/` | `data/seed_data/` |
| Knowledge base (catalogue, academic rules, calendar, dated items, sources) | `prototype/seed_data/seed/` | `data/knowledge_base/` |

Why both:

- The `prototype/` copy is the one the system runs on. `docker compose up` builds from `prototype/` only, so the seed must sit inside it.
- The `data/` copy is there so the data deliverables can be read without opening the prototype. The `data/` folder sits next to `schema.md`, `sources.csv` and the student profiles.

The app reads only the `prototype/` copy. Editing a file under `data/` changes nothing in the running system. To change seed data, edit `prototype/seed_data/` and rebuild with `docker compose up --build`, then reset (section 7). Each copy carries the same README files, so the READMEs inside these folders also appear twice.

## 7. Reset

Either command puts the system back to its original seeded state:

```sh
curl -X POST http://localhost:8001/api/admin/reset    # containers keep running; same as the Reset button in Admin
docker compose down -v && docker compose up           # wipe the volumes; the next start re-seeds from the files
```

On Windows PowerShell, use `curl.exe -X POST http://localhost:8001/api/admin/reset`, or press Reset in Admin.

The API reset undoes admin edits to courses and questions, removes uploaded notes, and empties every table the app writes while it is used (plans, chats, memories, notebook, onboarding, the simulated clock, caches, the model-call log). It then brings back the seeded students, their first plans, the catalogue and the demo memories. The graph and the shipped vectors stay. It takes a few minutes and replies with a short summary.

With `DEMO_HISTORY=1` (the default), a reset also replays two weeks of history for the walkthrough students N01, C011 and S037, without any model calls.

| | `docker compose down` | `docker compose down -v` | `POST /api/admin/reset` |
| --- | --- | --- | --- |
| Containers | Stopped | Stopped | Keep running |
| Students, plans, chats, memories, notebook | Kept | Wiped, re-seeded on next start | Wiped, then seed restored |
| Admin edits to courses and questions | Kept | Wiped | Undone |
| Model-call log and cache | Kept | Wiped | Emptied |
| Graph and shipped vectors | Kept | Reloaded from the seed files | Kept |

## 8. Data control: admin, API and database viewer

**Admin console** (http://localhost:3000/admin). View and edit students (profile, evidence, scores and plan), courses (add, change or move a course; a draft from a syllabus is shown for approval and never applied by itself) and questions. It also shows the edit log, the checks, the model settings and the reset button.

Every edit goes through the engine, so the students it affects are re-planned straight away. Each edit adds one row to the edit log with what changed, the old and new value, and which students were re-planned. An invalid edit is refused with a plain message and changes nothing. The next chat turn already sees the new data.

**API** (documented at http://localhost:8001/docs):

| Request | What it edits |
| --- | --- |
| `PATCH /api/admin/edit/student/{sid}` | A student's profile |
| `PATCH /api/admin/edit/record/{sid}` | A student's academic record (courses, grades) |
| `POST /api/admin/edit/score` | An assessment score |
| `PATCH /api/admin/edit/course/{code}` | A course (credits, semester, topics) |
| `PATCH /api/admin/edit/question/{qid}` | A practice question |
| `GET /api/admin/edits` | The edit log |
| `GET /api/admin/lookup/courses`, `/lookup/questions`, `/lookup/question/{qid}` | Find what to edit |
| `POST /api/admin/reset` | The full reset (section 7) |

**Database viewer** (Adminer, http://localhost:8080). Edits made directly in Adminer are also picked up. Database triggers queue each change (table `p1_edit_queue`) to a course, a question, an answer key, a student profile or an evidence score. The next API request processes the queue first, with the same checks, the same re-plan and the same log row as an admin-page edit. A value that fails the checks is put back.

## 9. Using the app

Open http://localhost:3000. Pick a student from the list (no login), or start onboarding as a new student.

| Page | Address |
| --- | --- |
| Onboarding | `/onboarding` |
| Today: what to do now, and what changed | `/today?sid=<student>` |
| Plan: today, week, semester, degree, goals, exams, history | `/plan?sid=<student>` |
| Arena: practice and timed mock tests | `/arena?sid=<student>` |
| Notebook: the student's notes | `/notebook?sid=<student>` |
| You: what the student knows, proof, settings, memory | `/you?sid=<student>` |
| Cards: every skill card | `/cards?sid=<student>` |
| Board: a lesson on one topic | `/board?sid=<student>` |
| Admin | `/admin` |

**The learning loop:**

| Step | What happens | Where |
| --- | --- | --- |
| Assess | Onboarding asks for the goal, courses done, what the student says they know, hours per week and tone, then a short adaptive check. Self-declared skills stay weak evidence until a check backs them | Onboarding |
| Personalise | A semester plan and a week plan for the goal, inside credit limits, prerequisites, offerings, minor rules and the student's hours. Nothing already proven is planned again | Plan |
| Learn | Teaching notes and linked open resources for the next topic | Today, Board |
| Practise | Questions, hints, worked solutions, timed mocks | Arena |
| Adapt | Strong or weak work, a goal change, a dropped course or an admin edit changes the plan. The plan says what changed and why, and says plainly when a request cannot be met | Today, Plan |
| Show mastery | A topic shows as proven only when repeated checks on different questions support it | You |

**Walkthrough students** (three dissimilar goals, all seeded). The demo clock starts on Wed 21 Oct 2026.

| Student | Programme and goal |
| --- | --- |
| `N01` | B.Tech Mechanical, goal software engineer |
| `C011` | BS Economics, goal quant trading |
| `S037` | B.Tech CSE, goal product or founder |

The seeded set also covers AI engineer, higher studies, civil services (UPSC), designer, data analytics, finance and others.

**Showing adaptation.** In Admin, pick a student and use "Simulate a week of answers", or edit one of their scores. The student is re-planned at once; read Today (what changed) and Plan to see the effect. Reset (section 7) to start again.

**Speech.** Speech-to-text runs in the student's browser (NVIDIA Parakeet), and only the text is sent. The voice is made on CPU by the `tts` container (Supertonic 3), a sentence at a time. Nothing leaves the compose network. If the voice cannot load, the app shows captions.

## 10. Network calls and secrets

- The model, key and endpoint come from `.env`. No key or secret is in an image or in the source. Do not commit `.env`.
- At run time only `api` talks to the outside, and only to the configured model provider, through LiteLLM. LiteLLM's price map and the Hugging Face libraries run offline (`LITELLM_LOCAL_MODEL_COST_MAP=True`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`). Next.js telemetry is off. Adminer's version check is off. OpenRouter data collection is set to `deny`.
- The speech model files are downloaded when the images are built and checked by SHA-256 (`tts/models.lock` for the voice, `frontend/scripts/fetch-speech.sh` for speech-to-text). The running app downloads nothing.

## 11. Troubleshooting

| Problem | What to do |
| --- | --- |
| Nothing on :8001 after a few minutes | `docker compose logs api` and read the last lines |
| Replies read like templates | `LLM_MODEL` or `LLM_API_KEY` is empty in `.env`. Fix it, then `docker compose up -d` again |
| `.env` changes not picked up | Make sure `.env` is in `prototype/`, next to `docker-compose.yml`, then restart with `docker compose up -d` |
| A port is already in use | Free 3000, 8001, 8080 or 5433, or stop the other program using it |
| The first reply after a start is slow | Ask once, then start a new chat |
| Want a clean state | See [section 7](#7-reset) |

## 12. Known limits

- Built and run on x86-64 laptops. Every base image publishes linux/arm64 builds, but a full build and run on arm64 has not been verified.
- Depth differs by goal. Software engineer, AI engineer, Quant, GATE CS, MS, Founder, Designer and UPSC have their own graphs; other goals get guidance only, and the app says what it cannot verify.
- Some questions have no verified answer key. Any question can be reported from the practice screen, and reports show in Admin.
- Written, multi-part answers are not graded by code and record no evidence.
- The students are synthetic, so their histories show how the buddy behaves, not how real students do.

## 13. Credits and licences

**Models.** Chat: OpenAI GPT 5.x (`gpt-5.6-terra`). Embeddings: OpenAI `text-embedding-3-large`. Both are used through the provider's API, under its terms.

**Software.** Exact versions are pinned in `backend/prototype/api/requirements.lock` and `frontend/pnpm-lock.yaml`.

| Part | Licence |
| --- | --- |
| PostgreSQL, pgvector | PostgreSQL licence |
| FastAPI, LiteLLM, Next.js, React | MIT |
| Adminer | Apache-2.0 or GPL-2.0 |
| psycopg | LGPL-3.0 |
| NVIDIA Parakeet TDT 0.6B v2 (speech-to-text) | CC-BY-4.0 |
| Supertonic 3 weights (voice) | OpenRAIL-M, with use-based restrictions; its licence ships in the `tts` image |

The voice is generated by a model.

**Data.** Every source of the knowledge base is listed in `data/sources.csv` with its title, retrieval date, SHA-256 of the snapshot and its licence. Open material is used under its published licence. Where a source's licence is unknown, its row says so. All students are synthetic; none is a real record. The survey was anonymous and opt-in.
