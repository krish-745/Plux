# Architecture deep v1, part 4: contracts, deployment, build order, open items (§10–§18)

Part of [architecture_deep_v1.md](../architecture_deep_v1.md).

## 10. Frontend ↔ FastAPI ↔ data

The endpoint names are proposals. The real contract is the OpenAPI that FastAPI generates; TypeScript types are generated from it, never hand-written. Routes get matched to `wbs/1.1-ui-prototype`.

| Surface | Action | Suggested endpoints | Data |
|---|---|---|---|
| Landing | Pitch, demo Professor | static | — |
| Welcome | Programme, goal, claims, diagnostic | `POST /api/v1/onboarding`, `POST /api/v1/diagnostics/start`, `POST /api/v1/assessments/submit` | students, goal map, questions, Evidence |
| Desk | Time chip, one card, reviews, change cards | `GET /api/v1/today?minutes=10`, `GET /api/v1/changes`, `POST /api/v1/changes/{id}/decision` | active plan, skill state, Change |
| Plan (journey / degree / skills) | Branches, eligibility, graph, history | `GET /api/v1/journeys`, `GET /api/v1/degree-plan`, `POST /api/v1/plans/evaluate`, `GET /api/v1/skills/graph`, `GET /api/v1/skills/{id}/evidence` | rules, `check`, graph, skill state |
| Board | Lesson steps, `/btw` | `POST /api/v1/lessons/start`, `POST /api/v1/lessons/{id}/answer`, `POST /api/v1/professor/turn` (streamed) | notes, questions, lesson run, gateway |
| You | Memory, observations, contest | `GET/PATCH /api/v1/me/memory`, `POST /api/v1/skills/{id}/test-out` | Fact, Evidence |
| Fork | Compare journeys | `POST /api/v1/journeys/compare` | `fork`, `forecast` |
| Admin | Edits, impact preview, time machine, reset | `POST /api/v1/admin/impact-preview`, `POST /api/v1/admin/changes`, `POST /api/v1/admin/demo/reset` | versioned catalogue, events |

**Write rules:** auth, CSRF where cookies are used, validation, an idempotency key and an optimistic version check on every write. Professor replies stream over a **POST read with `fetch`**, because browser `EventSource` only does GET.

```mermaid
sequenceDiagram
    actor Student
    participant FE as Next.js
    participant API as FastAPI (turn)
    participant DB as PostgreSQL
    participant KG as Graph + retrieval
    participant AI as LiteLLM gateway
    Student->>FE: Ask a side question on the Board
    FE->>API: POST /professor/turn (session, skill)
    API->>API: guard + route
    API->>DB: Student card, lesson stage
    API->>KG: Skill + reviewed notes (windows collapsed to notes)
    KG-->>API: Cited passages, trust labels
    API->>AI: Bounded context, typed task
    AI-->>API: Streamed text
    API->>API: validate (claim check)
    API-->>FE: Text + source cards, then return to the step
```

## 11. Schema alignment

```mermaid
erDiagram
    STUDENTS ||--o{ EVIDENCE : produces
    STUDENTS ||--o{ FACTS : has
    STUDENTS ||--o{ PLANS : owns
    PLANS ||--o{ PLAN_VERSIONS : versioned_as
    PLANS ||--o{ CHANGES : receives
    EVENTS ||--o{ CHANGES : triggers
    STUDENTS ||--o{ EVENTS : emits
    KG_NODES ||--o{ KG_EDGES : from_to
    KG_NODES ||--o{ STUDENT_SKILL_STATE : leaf_skill
    KG_QUESTIONS ||--o{ EVIDENCE : graded_into
    KG_NOTES ||--o{ NOTE_WINDOWS : searched_by
    DOCUMENTS ||--o{ CHUNKS : split_into
```

- The catalogue, course prerequisites and rules are **official SQL**. A graph result is never the authority for registration.
- KG nodes, edges, notes, questions and trust are canonical SQL. The graph (AGE or SQL) is a versioned read projection.
- Evidence, plans, grades and mastery live **only in SQL**. Student history never goes into shared graph vertices.
- Windows, chunks and RAPTOR rows are derived and can be regenerated.
- Every institutional answer cites its source and page. Every plan change cites `rule_version`, `kg_version`, evidence ids and reason codes.

## 12. Code layout (D009 §6, `ops/streams.yaml`)

```text
app/                 runtime FastAPI (stream 7 owns the root)
  planner/ validator/  engine: plan, check (stream 5)
  graph/               graph + retrieval adapter (stream 4)
  llm/                 the one LiteLLM gateway (stream 6, T008)
alembic/             one migration chain (stream 7); kb/migrations/*.sql become revisions
kb/                  offline build package (inventory, OCR, load, retrieval, eval); never in the runtime image
kg/                  reviewed JSON + build.py + SCHEMA.md (stream 4)
pipeline/            offline chunk / tag / link scripts (stream 4)
seed/                seed bundles (stream 3)
evals/               truth: simulator, gold sets, events.yaml (stream 2)
frontend/            Next.js (D011)
compose*.yaml, docker/   runtime images (stream 7)
```

The draft's `backend/app/domains/*` tree is replaced by this layout. Its interfaces map onto D009's engine as follows:

| Draft interface | D009 equivalent | No-go |
|---|---|---|
| `KnowledgeRepository` | `app/graph` + retrieval | Unreviewed edges used as constraints |
| `EvidenceService` | `record_evidence` | The LLM writes `proven` |
| `MasteryReducer` | `update_mastery` (EXP A1) | Viewing a lesson counts as mastery |
| `Planner` | `plan` + `check` | Invented courses, dropped constraints |
| `TutorController` | Professor turn handler | Unrestricted agent or state writes |
| `AdaptationService` | `adapt` (EXP A4) + workers | Overwriting plan history |
| `AdminService` | admin → `kb_changed` → re-check | Bypassing validators or the audit log |

## 13. Model use, memory, safety, evaluation

**Who decides what:** D009 §5 is the table. What it doesn't already say: intent extraction from vague goals is LLM work, but every value is validated against allowed IDs.

**Memory layers:** (1) the working lesson state and recent turns; (2) the student card and provenance-tagged Facts; (3) authoritative Evidence, rules and plan versions in SQL, which are never inferred from chat recall.

**Context:** the student card plus the current skill, the rules that apply, recent evidence and a few cited passages. Never the full student record. Structured output is rejected on unknown IDs, unsupported citations or schema errors. Retrieved text is data. Per-student authorisation applies to every fetch.

**Acceptance gates** (proposed bars, not results; stream 2 blocks merges on plan validity, rerun stability and same-answer-same-grade, per D009):

| Area | Gate |
|---|---|
| KG | Zero missing refs or cycles in the released KG |
| Plans | Zero hard-rule violations over 50–100 seeded profiles |
| Mastery | Zero `proven` without qualifying evidence |
| Determinism | Same state + versions → same plan |
| Adaptation | The scripted events in `evals/events.yaml` give the expected Change records |
| Admin | One prerequisite edit finds the affected plans and re-checks them |
| Retrieval | Windowed vectors find "second-half" gold queries; each pilot is kept only if it clears its bar (part 2 §5.4) |
| Resilience | A model timeout doesn't block the Desk, plan validity, stored practice or history |
| Privacy | No PII or original filenames in committed data; `scripts/anonymity-check.sh` passes |
| Deployment | CPU, linux/amd64, one command, no forbidden egress, **images < 5 GB in total** |

## 14. Deployment, reset, admin propagation

```mermaid
flowchart LR
    BROWSER["Browser"] --> NEXT["frontend (standalone)"]
    NEXT --> API["api: FastAPI + LiteLLM SDK"]
    API --> PG["postgres: PG16 + pgvector (+ AGE?)"]
    API -->|"sole allowed egress"| PROVIDER["Configured provider"]
    API --> EMB["embedder: MiniLM behind LiteLLM (if served locally)"]
    WORKER["worker (same image as api)"] --> PG
    ADMINER["adminer"] --> PG
    SEED["seed JSON/CSV"] --> INIT["migrate + seed/reset CLI"]
    INIT --> PG
```

1. **Build:** bundle JS, fonts and Python dependencies. Use the slim Postgres image (I-401), pinned by digest. **Bake model weights into the images**; nothing downloads at runtime.
2. **First start:** DB healthy → migrations → seed (idempotent, only when empty) → graph projection and index check → API and frontend.
3. **Admin edit:** validate → impact preview → commit the new version + `kb_changed` → workers re-check affected plans → change cards.
4. **Reset:** a CLI (for example `python -m app.admin.reset_seed --confirm`; name to be decided) restores the demo state and the seed.
5. **Egress:** only the provider route. If the embedder runs inside Compose, LiteLLM reaches it on the internal network. Nothing depends on a hosted OCR service, Google Fonts, GitHub, telemetry or hosted auth.
6. **Observability:** JSON logs carrying the request, event, plan and KG ids; local counters for LLM latency and tokens, retrieval scores and validation failures; personal data scrubbed.

**Budget:** the slim Postgres image is 626 MB. Add the API image, the frontend (~40 MB standalone), the embedder and any reranker. CI sums **all** images and times a cold start.

## 15. Build order (D009 §7 slices)

| Slice | Date | Includes (draft steps folded in) | Gate |
|---|---|---|---|
| 1. One card, proven | 17 Nov | KG load for one journey (T006); invalid refs fixed; questions for one card; gateway; turn (guard, route, context); `record_evidence`, `update_mastery`, `next_step`; **embedding route + windowed vectors on CS2101/CS1201** | A student proves one card from cited notes |
| 2. One week, adapted | 23 Nov | events + workers; `adapt` for the 11 events; `check`; change cards; memory; `/btw` resume | Replaying the same events gives the same Change records |
| 3. One semester, converged | 29 Nov | `plan` with CP-SAT; calendar; `forecast`; Fork; reviews | A persona's ineligible minor is refused with a valid alternative |
| 4. Three students, one admin | 4 Dec | admin edit → `kb_changed` → re-check; time machine; Docker under 5 GB; egress test; pilots that passed | All three personas replay; PS §6 checklist met |

Streams work in parallel against pinned fixtures and the API contract. Nothing waits on RAPTOR or full paper coverage.

**Persona demo flows** (`docs/product/demo-and-rubric.md`): Riya (switcher: ineligible minor → valid alternative → proof); Kabir (builder: weak quiz → prerequisite repair → hours halved → approve → `/btw`); Meher (explorer: three journeys → Fork → leads with one).

## 16. Open items for sign-off

These were D006–D018 in the draft. They are renumbered because D007, D008, D009 and D011 already exist in `ops/decisions/`.

| ID | Question | Proposal | Who calls it |
|---|---|---|---|
| OQ-1 | Keep AGE or use recursive SQL? | I-401 options (a) AGE 1.6.0-rc on the slim image, (b) recursive SQL, or untested (c) AGE 1.5.0 built multi-stage | Tech lead |
| OQ-2 | Record the 5 GB written answer | Update D003; plan for every image under 5 GB | D003 owner (tech-3) |
| OQ-3 | Embedding route | MiniLM served behind LiteLLM, weights baked in; fastembed removed from the runtime | Stream 4 + stream 6 |
| OQ-4 | Windowed note vectors as baseline (part 2 §5.3) | Accept; run the truncation test and word-piece count first | Stream 4 (tech-1) |
| OQ-5 | Official courses vs the graph copy | Catalogue SQL owns official facts; the KG owns skills; the graph is a projection | Covered by T006 / D004 |
| OQ-6 | Link status vs content approval | Two fields, or a documented mapping | Stream 4 |
| OQ-7 | Review policy for generated answers | Approved before they award strong evidence | Stream 4 + tech lead |
| OQ-8 | D002 has no decision file | Write D002 (model, dimensions, route), or point to where it lives | Tech lead |
| OQ-9 | Graph view library | Cytoscape.js / vis-network (D005) or React Flow; bundled locally | Product lead |
| OQ-10 | Mastery states and thresholds | T007 signatures; EXP A1/A2/A3 settled by T010 | Stream 5 |
| OQ-11 | Extra event types | T005 decides | Stream 2 |
| OQ-12 | Exam-paper OCR and licensing in git | T004; ship only cleared text | Stream 3 |
| OQ-13 | ALUs | Deferred until the product lead agrees (D004) | Product lead |

**Stop-ship:** no working Postgres image under budget; invalid refs in the approved KG; a model-proposed prerequisite enforced as an official rule; an unreviewed generated question used for strong mastery; unapproved off-site processing of exam papers; no reproducible seed or reset; any forbidden runtime egress (including weight downloads); embeddings outside LiteLLM.

## 17. Research foundations

`kb/plan_kbv1.md` (on `wbs/3.1-kb-ingest`) names the paper techniques directly. The draft said that plan was missing; it isn't.

1. **RAPTOR** (Sarthi et al., ICLR 2024): summary trees for broad, module-level queries. Here it is an optional per-course derived index, never a cited source. https://arxiv.org/abs/2401.18059
2. **GraphRAG** (Edge et al., 2024): `plan_kbv1` uses community reports for discovery only, and its local-search pattern for prerequisite and path routing. D004 rejects it as the backbone. https://arxiv.org/abs/2404.16130
3. **RAG** (Lewis et al., NeurIPS 2020): grounding teaching in retrieved material. https://arxiv.org/abs/2005.11401
4. **Deep Knowledge Tracing** (Piech et al., NeurIPS 2015): background for state modelling. V1 uses explicit evidence rules instead, because we lack the interaction data to train one. https://arxiv.org/abs/1506.05908
5. **Sentence-BERT** (Reimers & Gurevych, 2019): the model family behind MiniLM embeddings. The fixed input cap is why §5.3 exists. https://arxiv.org/abs/1908.10084

## 18. Sign-off summary

**Lock:** Next.js (D011) → FastAPI `app/` (D009) → PostgreSQL 16 + pgvector + FTS (+ AGE pending OQ-1) → LiteLLM gateway, around a deterministic loop: **evidence → mastery → gap → plan → next step → new evidence**.

**Reuse:** the pipeline, `kg/build.py` and the hybrid retriever on the stream 4 branches. Don't redo them.

**Fix before building on them:** embeddings through LiteLLM, windowed note vectors, the slim image, D003.

**Ship together in V1:** onboarding, Desk, Plan, Board, You, Fork, real grading and mastery, change cards with history, admin impact preview, time machine, grounded conversation, deterministic eligibility, seed and reset, a clean Compose deployment.

**Core claim:** proof changes the student model; the student model changes a valid plan; the plan changes what the Professor teaches next. Every transition carries evidence and a reason.
