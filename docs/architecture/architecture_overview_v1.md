# Funda: architecture overview (v1)

> **For everyone:** product, design, frontend, backend, data/KG, and whoever presents the demo. Read the one-picture diagram first, then the student's journey. The engineering detail is in [architecture_deep_v1.md](architecture_deep_v1.md).
> **Status:** proposed, 12 Nov 2026; the tech lead signs off. Where this disagrees with a dated decision in `ops/decisions/`, the decision wins.
> **Scope:** every box here is part of **Funda product V1**. "Plan 1, plan 2…" are versions of one student's plan inside that release, not new releases of Funda.
> **Status labels:** `EXISTS (branch)` = code seen on that branch on 12 Nov (not on main yet); `TO BUILD` = required V1 work; `PILOT` = kept only if it beats the baseline on the gold set; `OPEN` = waiting on a call (OQ-n in [part 4 §16](deep/4-contracts-ops-build.md#16-open-items-for-sign-off)).

## A. The whole app in one picture

```mermaid
flowchart TB
    PERSON["1. Student or Admin"] --> UI["2. Funda website<br/>Next.js + React + TypeScript (D011)"]
    UI --> API["3. FastAPI backend (app/)<br/>receives requests, coordinates work"]
    API --> KNOW["4A. Knowledge<br/>courses, skills, notes, questions"]
    API --> LEARN["4B. Professor turn<br/>lessons, checks, conversation"]
    API --> PLAN["4C. Engine (no LLM)<br/>rules, plan, mastery, next step, changes"]
    KNOW --> STORE[("5. ONE PostgreSQL 16<br/>SQL + hybrid search<br/>(keyword FTS + dense vector, cosine)<br/>+ graph: plain tables, recursive SQL<br/>(I-403; D005 update pending)")]
    LEARN --> STORE
    PLAN --> STORE
    LEARN --> AI["6. LiteLLM gateway (app/llm/)<br/>the only way to reach a model"]
    KNOW -->|"search embeddings"| AI
    AI --> MODEL["Configured AI provider<br/>(the only outbound connection)"]
```

**In one sentence:** the website is what the student sees; FastAPI coordinates; PostgreSQL holds the institute's knowledge and the student's progress; the graph connects skills; vector and text search find notes; LiteLLM powers the Professor's words; **code** (not the model) decides what is allowed, correct and proven.

**Why three backend boxes:** they are modules of **one** FastAPI app (D009's layers), not microservices.

```text
                 +------------------------------+
                 |        STUDENT / ADMIN       |
                 +---------------+--------------+
                                 v
                 +------------------------------+
                 |     FRONTEND (Next.js)       |
                 | Desk | Plan | Board | You    |
                 | Fork | Admin                 |
                 +---------------+--------------+
                                 | API calls
                                 v
                 +------------------------------+
                 |        FASTAPI (app/)        |
                 +-------+----------+-----------+
                         |          |
           +-------------+          +--------------+
           v                                       v
 +----------------------------+         +-------------------------+
 | ENGINE + KNOWLEDGE         |         | PROFESSOR TURN          |
 | check | plan | next_step   |         | guard, route, context,  |
 | update_mastery | adapt     |         | validate -> LiteLLM     |
 | retrieval | graph          |         +-------------------------+
 +-------------+--------------+
               v
 +----------------------------------------------------+
 |                    POSTGRESQL 16                   |
 | SQL: students, rules, plans, Evidence, Change,     |
 |      Fact, events                                  |
 | Graph: kg_nodes + kg_edges, recursive SQL          |
 | Hybrid search: keyword (Postgres FTS)              |
 |   + dense vectors (pgvector, cosine)               |
 |   over notes, windows, questions                   |
 +----------------------------------------------------+
```

## B. The student's journey, start to finish

```mermaid
flowchart LR
    START["Join + choose goal"] --> CHECK["Quick skill check"]
    CHECK --> GAP["Proven vs missing skills"]
    GAP --> MAKE["Build a valid plan"]
    MAKE --> TODAY["Show ONE next step"]
    TODAY --> DO["Learn + practise"]
    DO --> PROOF["Check answer + save proof"]
    PROOF --> UPDATE["Update mastery and plan"]
    UPDATE --> TODAY
```

| Student sees | Backend does | Where |
|---|---|---|
| "I want a software role" | Maps the goal to reviewed required skills | goals, goal → skill map |
| "I already know arrays" | Records a **claim** (weak), then picks a check | Fact, questions |
| A short diagnostic | Grades it and saves evidence; it does **not** prove everything | Evidence (`diagnose`, EXP A3) |
| "Here's your path" | Skill gaps from the graph; official rules checked by the planner | graph, rules, `plan` + `check` |
| "You have 10 minutes, do this" | A fixed rule picks one step; it never waits on a model (HOME-07). The rule order is still being settled (OQ-14) | `next_step` |
| Professor teaching | Fetches approved notes, LiteLLM explains | notes, chunks, lesson run |
| Student answers | Graded by code where there's a key; hints recorded | Evidence |
| "Your plan changed because…" | Re-checks the plan; applies (with Undo) or proposes a change | events, Change records |

The student never deals with graphs, vectors or the solver. They see one loop: **Plan → Do → Prove → Adapt**.

## C. What already exists, and how it reaches the app

```mermaid
flowchart LR
    RAW["Institute PDFs<br/>papers + notes + slides"] --> PIPE["EXISTS (wbs/4.1, wbs/3.1)<br/>inventory, OCR, clean, chunk"]
    PIPE --> GRAPH["EXISTS (wbs/4.1)<br/>tag, link, validate, kg/build.py"]
    GRAPH --> JSON["Reviewed kg JSON<br/>(seed truth, in git)"]
    JSON --> LOAD["TO BUILD (T006)<br/>versioned DB load"]
    LOAD --> PG[("PostgreSQL")]
    PG --> WEB["FastAPI serves<br/>Desk, Board, Plan, engine"]
```

This runs **offline**, before shipping and again on admin edits. It never runs when a student opens the app. Keep the existing scripts. Still to build: the DB load, the graph query functions, query APIs, **embeddings routed through LiteLLM** (today they run in-process; OQ-3) and **windowed note vectors** (section G). Rerank and RAPTOR remain **PILOTS**. Detail: [part 1 §2](deep/1-stack-scope-status.md#2-current-state-vs-remaining-v1-work), [part 2](deep/2-knowledge-retrieval.md).

## D. A lesson on the Board

```mermaid
flowchart TD
    OPEN["Student opens today's skill"] --> LOOKUP["Graph: skill + approved prerequisites"]
    LOOKUP --> SEARCH["Hybrid search: keyword (FTS)<br/>+ dense vector (cosine):<br/>notes and questions"]
    SEARCH --> PROF["Professor (LiteLLM)<br/>explains and demonstrates"]
    PROF --> TRY["Student tries an exercise"]
    TRY --> GRADE["Grader (code) checks it"]
    GRADE -->|"Needs work"| HELP["Feedback + fresh variant"]
    HELP --> TRY
    GRADE -->|"Qualifying proof"| EVID["Save Evidence + update mastery"]
    EVID --> NEXT["Desk picks the next step"]
```

The graph finds relationships, search finds material, the **LLM teaches**, a **grader checks** and the engine updates mastery. `/btw` saves the exact lesson step, answers the side question, then returns to that step. One correct answer doesn't always mean "proven"; the mastery policy (EXP A1) decides. Detail: [part 3 §8](deep/3-learning-planning-adaptation.md#8-professor-turn-and-the-board-lesson).

## E. How the planner makes a legal recommendation

```mermaid
flowchart TD
    GOAL["Goal + missing skills"] --> NEED["Graph: required skill path"]
    RULES["Official rules<br/>credits, CGPA, prerequisites, offerings"] --> SOLVER["plan(): CP-SAT (EXP R1)"]
    NEED --> SOLVER
    TIME["Hours + preferences"] --> SOLVER
    SOLVER --> VERIFY["check(): re-checks every hard rule"]
    VERIFY -->|"Valid"| PLANOK["Show plan + reasons"]
    VERIFY -->|"Blocked"| ALT["Name the blocker + best valid option"]
```

**Example:** a minor needs a higher CGPA than the student has, so Funda says **"not possible yet"** and offers a permitted route. The LLM can't override rules. A skill-to-skill `requires` edge is advice; it is **not** an official course prerequisite.

## F. How a quiz or a schedule change updates the plan (inside V1)

```mermaid
flowchart LR
    CHANGE["Quiz result / fewer hours<br/>goal change / rejected elective"] --> SAVE["Save Evidence or Fact<br/>+ write an event"]
    SAVE --> RECHECK["Worker: update mastery,<br/>re-check plan"]
    RECHECK --> CANDIDATE["adapt(): Change + reason + cost"]
    CANDIDATE --> CARD["Change card on the Desk (max 3)"]
    CARD -->|"Approve / keep"| NEW["New plan version"]
    CARD -->|"Not this / Undo"| KEEP["Keep the valid plan,<br/>record the decision"]
```

```text
Funda Product V1 (one release)
    Student plan #1  -- weaker quiz -->  proposed plan #2
    Student approves ----------------->  active plan #2
    Fewer study hours ---------------->  proposed plan #3
    Student approves ----------------->  active plan #3
These are versions of the STUDENT'S PLAN, not Funda V2/V3.
```

Evidence updates mastery straight away. A change to courses or goals is proposed, or applied with Undo, depending on the autonomy tier (D009). If a rule change makes the plan invalid, Funda says so and shows safe options. Events are D009's 11 (`evidence_recorded`, `hours_changed`, `kb_changed`, …). Detail: [part 3 §9](deep/3-learning-planning-adaptation.md#9-adaptation-and-plan-versions-all-inside-product-v1).

## G. How the Professor answers a question (RAG)

```mermaid
flowchart LR
    QUESTION["Student asks"] --> CONTEXT["FastAPI knows goal,<br/>lesson and skill"]
    CONTEXT --> GRAPH["Graph picks related skills"]
    GRAPH --> KW["Keyword search (Postgres FTS)<br/>on full notes"]
    GRAPH --> DENSE["Dense vector search<br/>(pgvector, cosine) on note WINDOWS"]
    DENSE --> COLLAPSE["Windows collapse to their note<br/>(best window wins)"]
    KW --> FUSE["Hybrid merge (RRF)<br/>keyword + dense rankings"]
    COLLAPSE --> FUSE
    FUSE --> GATE["Small cited context"]
    GATE --> AI["LiteLLM writes the explanation"]
    AI --> ANSWER["Answer with citations"]
```

**Why windows (new in v1):** by default the search model (MiniLM) reads only the first 256 word pieces (~200 words) of a text (model card). Our notes run up to 600 words, so the second half of a long note is likely invisible to vector search. A quick test confirms the cap of the embedder we actually run. Each note is cut into ~150-word overlapping windows with one vector each, and any matching window brings back the whole note. Text search still covers the full note. How many notes are affected is **not measured yet**. Detail and checks: [part 2 §5.3](deep/2-knowledge-retrieval.md#53-the-embedding-window-limit-windowed-note-vectors-new-in-v1).

**Not every question needs AI.** "How many credits remain?" is SQL. "Can I take this minor?" is the rule checker. "Explain recursion simply" is the Professor with sources. "Why did my plan change?" is the stored Change record, optionally worded by the Professor.

## H. When an admin edits a course or rule

```mermaid
flowchart LR
    ADMIN["Admin proposes an edit"] --> PREVIEW["Impact preview<br/>'this affects 12 plans'"]
    PREVIEW --> CHECK["Validate + save a new version"]
    CHECK --> SYNC["kb_changed → refresh graph/index<br/>→ re-check affected plans"]
    SYNC --> ALERT["Affected students get change cards"]
```

A skill-edge edit flows through the reviewed KG into a new graph version; a credit-rule edit updates the official SQL rules. Admin actions need a role and leave an audit record.

## I. Every screen talks to one API

Navigation is **Today, Plan, Board, You**; the Professor dock is on every screen; Admin is separate (`docs/product/surfaces.md`). The Fork opens at checkpoints.

```mermaid
flowchart TB
    subgraph FE["NEXT.JS FRONTEND"]
        A["Onboarding"]
        B["Today / Desk"]
        C["Plan: journey / degree / skills"]
        D["Board"]
        E["You"]
        F["Fork · Admin · Professor dock"]
    end
    A --> API["FASTAPI: one API for all screens"]
    B --> API
    C --> API
    D --> API
    E --> API
    F --> API
    API --> STUDENT["Student: Evidence, Fact, Change"]
    API --> KNOW["KG + searchable content"]
    API --> PLAN["Rules + engine + adaptation"]
    STUDENT --> DB[("PostgreSQL + pgvector + FTS")]
    KNOW --> DB
    PLAN --> DB
```

| Screen | The student asks | Main backend action | Detail |
|---|---|---|---|
| **Welcome** | "Who am I, what can I already do?" | Profile + diagnostic + Evidence | part 3 §6 |
| **Desk** | "What do I do in 5/10/30 minutes?" | `next_step` + up to 3 change cards | part 3 §7, §9 |
| **Plan** | "Which skills and courses lead to my goal?" | Graph + rules + plan versions | parts 2, 3 |
| **Board** | "Teach me, let me try, check me." | Professor turn + questions + grader | part 3 §8 |
| **You** | "What does Funda know about me?" | Sourced, editable Facts; test-out | part 3 §6 |
| **Fork** | "Which journey should lead?" | `fork` / `forecast` | part 3 §7 |
| **Admin** | "What changes if I edit this?" | Impact preview + re-check | part 4 §14 |

## J. Where each kind of data lives

```mermaid
flowchart TB
    DB[("ONE PostgreSQL server")]
    DB --> SQL["SQL tables<br/>students, courses, rules, Evidence,<br/>Change, Fact, plans, events"]
    DB --> GR["Graph: plain kg_nodes / kg_edges,<br/>recursive SQL (I-403)<br/>skills, topics, prerequisites,<br/>question and note links"]
    DB --> VECTOR["Hybrid search: keyword (FTS)<br/>+ dense vector (pgvector, cosine)<br/>notes, note windows, chunks, questions"]
```

- PostgreSQL is the one database. pgvector is an **extension inside it**, and the graph is plain tables queried with recursive SQL (I-403), so there is no separate graph server and no second graph copy.
- The browser never queries the database; FastAPI does.
- LiteLLM connects to the AI model for explanations **and embeddings**. It is never the source of rules or of proof.
- Reviewed `kg/**/*.json` in git is the seed. Postgres is its runtime copy plus versioned admin edits. Student data lives only in Postgres.
- Every image together stays **under 5 GB** (organisers' written answer, I-401). The slim Postgres image is 626 MB.

## K. A 90-second explanation for teammates

> "Funda is a website, a backend and one database. The website is Next.js. The backend is FastAPI: every action goes through it. The database is PostgreSQL. Inside it, a graph connects courses, topics and skills, and vector and text search find the right notes and past-paper questions.
>
> We already have the offline scripts that read course material and build a reviewed skill graph. Now we load it into the database and connect it to the app. When a student joins, Funda asks their goal, checks a few skills and finds what's missing. The planner picks a path that obeys the institute's real rules, and the Desk shows one next step.
>
> On the Board, the Professor teaches from approved notes through LiteLLM. The model never decides whether an answer is right or a course is allowed; our grading and rule-checking code does. Each check adds evidence. When evidence or time changes, Funda proposes a better plan, and the student approves it and sees why.
>
> All of it, from onboarding to teaching, proof, changing plans and admin edits, is **our first product version**."

**Where next:** [part 1](deep/1-stack-scope-status.md) stack and status · [part 2](deep/2-knowledge-retrieval.md) KG and retrieval · [part 3](deep/3-learning-planning-adaptation.md) learning, planning, adaptation · [part 4](deep/4-contracts-ops-build.md) API, deployment, build order, open items.
