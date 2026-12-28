<p align="center">
  <img src="docs/brand/png/09_readme_banner_1600.png" alt="Plux" width="100%">
</p>

<p align="center"><b>Learn anywhere, prove here.</b><br>
An AI learning buddy that plans a student's degree around their goal, checks what they can actually do, and re-plans when the evidence changes.</p>

Plux was built for Adobe's problem statement at Inter IIT Tech Meet 15.0, *Personalised Learning Buddy for Students*. The brief asks for a system that understands a student and their goal, finds the skill gaps, plans courses and open resources within the institute's academic rules, adapts as the student progresses, and tells "completed the course" apart from "demonstrated the skill".

The main design rule is that **the model proposes and code decides**. The language model reads free text, explains decisions and holds the conversation. Plans, eligibility, grading and mastery are computed by code, so a persuasive chat message can't change them. Without a model key the app still runs, with template wording.

<table>
  <tr>
    <td align="center" width="50%"><img src="report-src/img/journey-b-today.png" alt="Today screen"><br><b>Today</b><br>One next step</td>
    <td align="center" width="50%"><img src="report-src/img/journey-c-plan.png" alt="Plan screen"><br><b>Plan</b><br>From tonight to the whole degree</td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="report-src/img/journey-d-arena.png" alt="Arena screen"><br><b>Arena</b><br>Timed proofs and mocks</td>
    <td align="center" width="50%"><img src="report-src/img/journey-g-talk.png" alt="Talk screen"><br><b>Talk</b><br>Spoken practice</td>
  </tr>
</table>

> These screens are from the newer interface, which is on the [`final-demo-presentation-done`](../../tree/final-demo-presentation-done) branch. The stack on `main` serves an earlier interface from `prototype/web`. See [Run it](#run-it) for both.

## How it works

```mermaid
flowchart LR
    A[Assess] --> B[Personalise] --> C[Learn] --> D[Practise] --> E[Adapt] --> F[Demonstrate mastery]
    E -->|new evidence or goal| B
```

| Step | What Plux does |
| --- | --- |
| Assess | Runs an adaptive check of at most 8 questions over at most 4 subjects. What students say about themselves only sets a starting estimate. |
| Personalise | Plans the remaining semesters with a constraint solver (OR-Tools CP-SAT) under credit, prerequisite, offering and eligibility rules. A separate verifier re-checks each plan. |
| Learn and practise | Builds a week that fits the student's free hours, with notes, open resources, hints and server-graded questions. |
| Adapt | Re-plans on proof, struggle, a goal switch, a rejected course or an edited course fact. Each version records what changed and why. |
| Demonstrate mastery | Needs more than one independent correct answer to call a skill proven, then schedules reviews. Finishing a module never counts as proof. |

If a request is impossible, Plux names the rule that blocks it and offers the nearest valid alternative.

## Architecture

One Compose stack, one PostgreSQL store, and one guarded exit to a language model. Behind it are 170+ API routes, 80+ tables and 1,300+ test functions.

### 1. System map

```mermaid
flowchart TB
    subgraph CLIENT["CLIENT · Next.js, React, TypeScript"]
        direction LR
        ONB["Onboarding<br/>and adaptive check"]
        TODAY["Today<br/>and weekly plan"]
        PRACT["Practice<br/>and timed mocks"]
        DOCK["Conversation dock<br/>SSE stream"]
        VOICE["On-device speech<br/>Whisper + Kokoro"]
        CONSOLE["Admin console<br/>students, data, time machine"]
    end

    PROXY["Next.js API proxy :3000"]

    subgraph API["API · FastAPI :8001"]
        direction TB
        subgraph CONV["Conversation"]
            direction LR
            GUARD["Safety guard"]
            LANES["Lane router"]
            CTX["Context builder<br/>and compaction"]
            AGENT["Agent loop<br/>14 typed tools"]
            VALID["Sentence validator<br/>and claim check"]
            LEDGER["Write ledger"]
        end
        subgraph LEARN["Learning and planning"]
            direction LR
            DIAG["Adaptive<br/>diagnostic"]
            GRADE["Server-side<br/>grading"]
            KT["Knowledge tracing<br/>Beta + HMM"]
            TRIG["Trigger<br/>switchboard"]
            CPSAT["Semester solver<br/>OR-Tools CP-SAT"]
            WEEK["Week planner<br/>and remediation"]
            VERIFY["Independent<br/>plan verifier"]
        end
        subgraph KNOW["Knowledge and memory"]
            direction LR
            RETR["Hybrid retrieval<br/>full text + vectors, RRF"]
            MEM["Long-term memory<br/>gate, recall, forget"]
            CHANGE["Course-change pipeline<br/>preview, apply, revert"]
        end
        subgraph OPS["Operations"]
            direction LR
            PROPOSE["Proposals<br/>dry run, approve, undo"]
            JOBS["Durable job queue<br/>retries, SKIP LOCKED"]
            SIM["Simulator<br/>and time machine"]
            RESET["Seed and reset"]
        end
    end

    subgraph DOOR["MODEL DOOR · the only way out"]
        direction LR
        REG["Call registry"] --> REDACT["PII<br/>redaction"] --> CACHE["Cache and<br/>daily cap"] --> SLOTS["Concurrency<br/>slots"] --> BREAK["Circuit breaker<br/>and retries"] --> LITE["LiteLLM"]
    end

    subgraph STORE["POSTGRESQL 16 + PGVECTOR"]
        direction LR
        KG[("Knowledge graph<br/>and question bank")]
        VEC[("Vectors<br/>768 dimensions")]
        EVID[("Evidence log<br/>and skill states")]
        PLANS[("Plan versions<br/>and change log")]
        CHAT[("Threads, turns<br/>and memory")]
        CALLS[("Model call log<br/>and fallbacks")]
    end

    PROVIDER(["Configured model provider"])
    TEMPLATE["Template fallback<br/>keeps the app working offline"]
    ADMINER["Adminer :8080"]

    CLIENT --> PROXY --> API
    CONV <--> LEARN
    CONV <--> KNOW
    LEARN <--> KNOW
    OPS --> LEARN
    CONV --> DOOR
    KNOW --> DOOR
    API <--> STORE
    DOOR --> CALLS
    LITE --> PROVIDER
    BREAK -. "model down or no key" .-> TEMPLATE
    ADMINER --> STORE

    classDef client fill:#1e3a5f,stroke:#7fb2e5,color:#ffffff
    classDef conv fill:#4a2c6b,stroke:#b794e0,color:#ffffff
    classDef learn fill:#1f5140,stroke:#7ed0ab,color:#ffffff
    classDef know fill:#5c4413,stroke:#e0b95c,color:#ffffff
    classDef ops fill:#3d4451,stroke:#a3adbf,color:#ffffff
    classDef door fill:#6b2430,stroke:#ec94a2,color:#ffffff
    classDef store fill:#17494f,stroke:#74cbd4,color:#ffffff
    class ONB,TODAY,PRACT,DOCK,VOICE,CONSOLE,PROXY client
    class GUARD,LANES,CTX,AGENT,VALID,LEDGER conv
    class DIAG,GRADE,KT,TRIG,CPSAT,WEEK,VERIFY learn
    class RETR,MEM,CHANGE know
    class PROPOSE,JOBS,SIM,RESET,ADMINER,TEMPLATE ops
    class REG,REDACT,CACHE,SLOTS,BREAK,LITE,PROVIDER door
    class KG,VEC,EVID,PLANS,CHAT,CALLS store
```

### 2. One conversation turn

The model picks tools and words the reply. Code picks the lane, runs every tool, checks every sentence and decides what is saved.

```mermaid
sequenceDiagram
    autonumber
    actor S as Student
    participant W as Web
    participant G as Guard and lanes
    participant C as Context builder
    participant A as Agent loop
    participant D as Model door
    participant T as Tools
    participant V as Validator
    participant L as Ledger
    participant P as PostgreSQL

    S->>W: Message, by text or voice
    W->>G: POST /api/plux/turn
    alt Abuse, distress or "are you human?"
        G-->>S: Fixed reply, no model call
    else Normal turn
        G->>C: Lane chosen by code
        C->>P: Plan, page, memory, recent turns
        P-->>C: Student state
        C->>A: Prompt cut to the token budget
        loop At most 4 rounds, 20 s deadline
            A->>D: Registered call type
            D->>D: Redact, check cap, take a slot
            D-->>A: Tool calls or reply
            A->>T: Checked arguments
            T->>P: Read data
            T->>L: Stage any write
            T-->>A: Result, treated as data
        end
        A->>V: Reply, sentence by sentence
        V->>V: Check claims, citations and leaks
        V-->>S: Streamed over SSE
        L->>P: Commit staged writes
    end
    Note over A,L: If the model fails, staged writes are dropped and code writes the reply
```

### 3. Planning and adaptation engine

Each event goes through the same pipeline. A plan that fails verification is never saved.

```mermaid
flowchart LR
    subgraph IN["EVENTS"]
        direction TB
        E1["Diagnostic answer"]
        E2["Practice, project<br/>or exam result"]
        E3["Goal switch"]
        E4["Course rejected<br/>or hours changed"]
        E5["Admin edits<br/>a course fact"]
    end

    NORM["Normalise<br/>source weight, attempts,<br/>time, difficulty"]
    LOG[("Append-only<br/>evidence log")]
    STATE["Skill state<br/>Beta belief + HMM"]

    subgraph TRIGGERS["TRIGGER SWITCHBOARD"]
        direction TB
        T1["T1 Skill proven"]
        T2["T2 Struggle"]
        T3["T3 Completed, not proven"]
        T4["T4 Interest and<br/>evidence disagree"]
        T5["T5 Student override"]
        T6["T6 Goal switch"]
        T7["T7 Admin edit"]
    end

    subgraph SOLVE["PLANNERS"]
        direction TB
        MACRO["Semester planner<br/>CP-SAT, named rule groups"]
        MUS["Minimal conflict search<br/>and closest valid plan"]
        MICRO["Week planner<br/>reviews, repairs, lessons"]
    end

    CHECK{"Independent<br/>verifier"}
    SAVE[("New plan version<br/>with its diff")]
    WHY["Explanation<br/>model wording, checked by code"]
    STOP["Rejected<br/>never saved"]

    E1 & E2 --> NORM --> LOG --> STATE
    LOG -. "replay rebuilds state" .-> STATE
    STATE --> T1 & T2 & T3 & T4
    E4 --> T5
    E3 --> T6
    E5 --> T7
    TRIGGERS --> MACRO
    TRIGGERS --> MICRO
    MACRO -- "impossible" --> MUS --> CHECK
    MACRO --> MICRO --> CHECK
    CHECK -- "valid" --> SAVE --> WHY
    CHECK -- "invalid" --> STOP

    classDef ev fill:#1e3a5f,stroke:#7fb2e5,color:#ffffff
    classDef st fill:#17494f,stroke:#74cbd4,color:#ffffff
    classDef tr fill:#5c4413,stroke:#e0b95c,color:#ffffff
    classDef so fill:#1f5140,stroke:#7ed0ab,color:#ffffff
    classDef bad fill:#6b2430,stroke:#ec94a2,color:#ffffff
    class E1,E2,E3,E4,E5 ev
    class NORM,LOG,STATE,SAVE,WHY st
    class T1,T2,T3,T4,T5,T6,T7 tr
    class MACRO,MUS,MICRO,CHECK so
    class STOP bad
```

### 4. Knowledge and question pipeline

This runs offline. Students never wait on it.

```mermaid
flowchart LR
    subgraph SRC["SOURCES"]
        direction TB
        S1["Course catalogue<br/>and academic rules"]
        S2["Notes, papers<br/>and tutorials"]
        S3["Open resources"]
    end

    subgraph BUILD["GRAPH BUILD"]
        direction TB
        B1["Clean, OCR<br/>and chunk"]
        B2["Build topic trees<br/>and tag skills"]
        B3["Link prerequisites<br/>and goals"]
        B4["Reject cycles and<br/>broken links"]
        B1 --> B2 --> B3 --> B4
    end

    subgraph QGEN["QUESTION FACTORY"]
        direction TB
        Q1["Context pack"]
        Q2["Generate"]
        Q3["Code checks<br/>key, leak, numeric,<br/>licence, duplicate"]
        Q4["Blind solver<br/>and checklist judge"]
        Q5["Code counts votes"]
        Q1 --> Q2 --> Q3 --> Q4 --> Q5
        Q3 -. "one targeted repair" .-> Q2
    end

    GRAPH[("Course → Topic → Skill<br/>typed edges")]
    EMB["Embed notes,<br/>parts and skills"]
    BANK[("Question bank")]
    SEED["Seed files<br/>JSON + vectors"]
    PG[("PostgreSQL<br/>loaded at first start")]

    S1 --> B2
    S2 & S3 --> B1
    B4 --> GRAPH
    GRAPH --> EMB --> SEED
    GRAPH --> Q1
    GRAPH --> SEED
    Q5 -- "verified" --> BANK --> SEED --> PG

    classDef src fill:#1e3a5f,stroke:#7fb2e5,color:#ffffff
    classDef build fill:#5c4413,stroke:#e0b95c,color:#ffffff
    classDef q fill:#4a2c6b,stroke:#b794e0,color:#ffffff
    classDef out fill:#17494f,stroke:#74cbd4,color:#ffffff
    class S1,S2,S3 src
    class B1,B2,B3,B4 build
    class Q1,Q2,Q3,Q4,Q5 q
    class GRAPH,EMB,BANK,SEED,PG out
```

### Subsystems

| Subsystem | What it does | Code |
| --- | --- | --- |
| Agent | Guard, lanes, 14 typed tools, staged writes, sentence-level validation | [`prototype/api/plux`](prototype/api/plux) |
| Model door | Call registry, redaction, cache, caps, concurrency slots, circuit breaker | [`prototype/api/modeldoor`](prototype/api/modeldoor) |
| Live engine | Knowledge tracing, triggers, CP-SAT semester planner, week planner, verifier | [`experiments/prototype_1_3`](experiments/prototype_1_3) |
| Shadow engine | Item-response mastery and FSRS memory, run beside the live engine for comparison | [`prototype/api/engine2`](prototype/api/engine2) |
| Retrieval | Graph lookup, full-text and vector search fused by reciprocal rank | [`kb/src/kb`](kb/src/kb) |
| Memory | Gated writes, hybrid recall, session notes, and a forget that covers every store | [`memory_store.py`](prototype/api/memory_store.py), [`forget.py`](prototype/api/forget.py) |
| Course changes | Preview, apply, revert and replay catalogue edits, then re-plan affected students | [`course_changes.py`](prototype/api/course_changes.py) |
| Question factory | Generation, code checks, blind solving and judging | [`app/qgen`](app/qgen) |
| Speech | Speech recognition and voice, both in the browser by default | [`prototype/api/speech`](prototype/api/speech) |
| Evaluation | Scripted suites, synthetic students, simulator and time machine | [`evals`](evals), [`timemachine.py`](prototype/api/timemachine.py) |

### Who decides what

| The model | Code |
| --- | --- |
| Conversation, explanations, hints | Credits, prerequisites, offerings, eligibility, hours |
| Turning free text into schema fields | Checking those fields, or asking a clarifying question |
| Writing questions offline | Checking questions, grading answers |
| Summaries and memory suggestions | Mastery, proof, planning, what memory may keep |

More detail: [LLM or deterministic, feature by feature](docs/LLM_VS_DETERMINISTIC.md).

## Run it

You need Docker with Compose. A GPU isn't needed. The full history is about 2 GB, so use a shallow clone.

### This branch

```sh
git clone --depth 1 https://github.com/krish-745/Plux.git
cd Plux
cp prototype/.env.example prototype/.env    # then set LLM_API_KEY
docker compose up --build
```

The first start builds the images and loads the seed data, so allow a few minutes.

| What | Where |
| --- | --- |
| App | http://localhost:3000 |
| Admin console | http://localhost:3000/admin |
| API docs | http://localhost:8001/docs |
| Database viewer | http://localhost:8080 (server `db`, user and password `funda`) |

To restore the original seed data:

```sh
curl -X POST http://localhost:8001/api/admin/reset
```

### The newer interface

```sh
git clone --depth 1 --branch final-demo-presentation-done https://github.com/krish-745/Plux.git plux-demo
```

Then follow `DEMO-SETUP.md` in that folder.

## Configuration

Settings are read from `prototype/.env`. These are the ones the brief asks for, with the models Plux was tuned on as defaults:

| Variable | Default |
| --- | --- |
| `LLM_MODEL` | `openrouter/openai/gpt-5.6-terra` |
| `LLM_API_KEY` | empty; without it, replies use template wording |
| `LLM_API_BASE` | empty; set it for Azure or a self-hosted endpoint |
| `EMBEDDING_MODEL` | `openrouter/openai/text-embedding-3-large` |
| `EMBEDDING_DIMENSIONS` | `768`, matching the vectors in `seed_data/` |

[`prototype/.env.example`](prototype/.env.example) documents the rest, including speech, memory and context limits.

## Repository guide

| Path | What it holds |
| --- | --- |
| [`prototype/`](prototype) | The running app: `api/` (FastAPI), `web/` (Next.js), Compose file |
| [`app/`](app) | Course planner, plan validator, free-text parsing, question generation |
| [`engine/`](engine) | Review scheduling and next-step selection |
| [`kg/`](kg), [`kb/`](kb), [`pipeline/`](pipeline) | Course graph, search over notes, and the scripts that build them |
| [`bank/`](bank) | Question generators and their output |
| [`seed_data/`](seed_data) | Graph and vectors loaded at first start |
| [`evals/`](evals) | Evaluation suites and synthetic students |
| [`docs/`](docs) | Product definition, architecture, decisions |
| [`report/`](report) | End-term report and visual companion |
| [`experiments/`](experiments) | The live planning engine (`prototype_1_3`) and earlier prototypes |

To develop without Docker, follow [`docs/dev-setup.md`](docs/dev-setup.md). For the older app's walk-through, speech options and component licences, see [`prototype/README.md`](prototype/README.md).

## License

**Proprietary. All rights reserved. Not for public use.**

This repository, including its code, data, question bank, designs and documents, is private work of the Plux team. Being able to view it here does not grant a licence. You may not copy, modify, distribute, publish, sell or train models on any part of it without the team's written permission.

Third-party libraries, models and source material remain under their owners' own terms.
