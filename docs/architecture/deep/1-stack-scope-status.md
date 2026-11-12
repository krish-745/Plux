# Architecture deep v1, part 1: stack, scope, status, end-to-end shape (§0–§3)

Part of [architecture_deep_v1.md](../architecture_deep_v1.md). Status: **proposed**; the tech lead signs off. Where this file and a dated decision disagree, the decision wins and the drift is listed in the index.

## 0. Technology stack

| Layer | Technology / approach | Role in Funda V1 | Status |
|---|---|---|---|
| Frontend | **Next.js 16.4.3 · React 19.3.1 · TypeScript · App Router** (`frontend/package.json` on `wbs/1.1-ui-prototype`) | Landing, onboarding, Desk, Plan, Board, You, Fork, Admin | **Agreed (D011)**: `output: "standalone"`, fonts from `@fontsource`, `NEXT_TELEMETRY_DISABLED=1`, no CDN |
| UI / interaction | Tailwind + shadcn/ui; a graph view library | Components, skill-graph view | **Proposal**: none of these is in `package.json` today. D005 names Cytoscape.js or vis-network (bundled) for the graph view; the draft named React Flow. Open item OQ-9 |
| Client/server data | Typed REST + streamed responses; TanStack Query only if needed | Interactive state, streamed Professor replies | Proposal |
| Backend/API | **Python · FastAPI · Pydantic v2**, runtime root `app/` | One application, five layers | **D009** |
| Store | **PostgreSQL 16**, one instance | Catalogue, KG, student records, events | **D005**; image per I-401 (slim, 626 MB) |
| Graph | **Recursive SQL** (`WITH RECURSIVE`) on plain `kg_nodes` / `kg_edges` tables, inside SQL functions such as `prereqs(skill_id)`; cycles guarded with `CYCLE` | Multi-hop skill/prerequisite queries | **I-403 (12 Nov, stream 4 owner) drops AGE.** I-401: both answered 30/30 prerequisite queries, recursive SQL in 0.7 ms vs 23.8 ms; the slim image only ships AGE 1.6.0 **release candidate**; one copy of the data instead of tables plus a graph; plain tables in Adminer. **D005 still names AGE until the tech lead agrees (OQ-1).** If a shippable Postgres gains SQL/PGQ, `CREATE PROPERTY GRAPH` can sit over the same tables without callers changing. The engine may hold a NetworkX read cache (D009 §6) |
| Dense search | **pgvector**, `vector(384)` (`kb/migrations/003_retrieval.sql`) | Notes, chunks, questions | Exists on stream 4 branches. `halfvec(384)` appears only in the I-401 spike; switching is a stream 4 call. Set `hnsw.ef_search ≥ 100` (I-401: default 40 missed 16% of top-10) |
| Keyword search | Postgres FTS (`english` today; `simple` for codes/identifiers proposed in `kb/cse_kbv1.md`) | Course codes, terms, noisy OCR | Exists (`english`) |
| Knowledge graph | Reviewed `kg/**/*.json` → `kg/build.py` → Postgres tables | Skill graph with trust labels | JSON + `build.py` + `kg/SCHEMA.md` exist on `wbs/4.1-skill-graph`; DB load is T006 |
| Retrieval | FTS + MiniLM dense + RRF; **windowed note vectors (new baseline fix, part 2 §5.3)**; rerank and RAPTOR as pilots | Cited, skill-grounded context | Baseline exists on stream 4 branches |
| LLM / embeddings | **LiteLLM**, one gateway at `app/llm/` (D009, T008), env-configured; `LITELLM_LOCAL_MODEL_COST_MAP=True` | All model and embedding calls | **Required (PS §5)**. **Gap today:** `kb/src/kb/retrieval.py` embeds in-process with `fastembed`, outside LiteLLM, and fastembed downloads weights on first use (an outbound call). See part 2 §5.2 |
| Planner | OR-Tools CP-SAT + independent validator `check(plan)` | Valid schedules, blockers, repairs | D009 engine; strategy is **EXP R1** (T010, 17 Nov) |
| Mastery and grading | Deterministic graders; rubric-assisted open answers with a stability check | Evidence → mastery | D009 §5; strategies **EXP A1/A2/A3/M1** |
| Adaptation | `events` table + workers | Evidence → mastery → adapt → change cards | D009 §2 |
| Migrations | **One Alembic chain, owned by stream 7**; `kb/migrations/*.sql` become revisions running raw SQL | Schema versioning | D009 §6 |
| Auth | Seeded role-based demo accounts, server sessions | Student/admin | Proposal; no external auth service at runtime |
| Testing / eval | pytest, Playwright, API contract checks, `evals/` (stream 2), retrieval gold set (40 queries, `kb/cse_kbv1.md` step 4) | Correctness, persona journeys | Stream 2 gates merges (D009) |
| Deployment | Docker Compose: frontend, API, worker, Postgres, Adminer | `docker compose up`, CPU-only, linux/amd64 | **Required (PS §6)**; images under 5 GB in total (§1) |

**Compatibility:** pin PostgreSQL 16 (not "latest") and the pgvector version, in **one** image. A CI smoke test runs `CREATE EXTENSION vector`, a recursive prerequisite query and an HNSW vector search on a clean container. `kb/tests/test_age_pgvector.py` and the AGE section of `kg/SCHEMA.md` change once D005 is updated (I-403).

**Architecture style:** a modular monolith. D009 names the layers: offline build, store, Professor turn, engine, workers, eval. There is one FastAPI codebase plus a worker process from the same image. `kb/` is the offline build package and never ships in the runtime image (D009 §6).

## 1. Product goal, PS alignment, V1 boundary

Funda knows **what the institute permits and teaches** and **what the student has demonstrated**, and keeps one actionable plan current (`docs/product.md`).

- **PS loop:** Assess → Personalise → Learn → Practise → Adapt → Demonstrate Mastery (`docs/PS.md`, "Core learning loop").
- **Student-facing loop:** Plan → Do → Prove → Adapt (`docs/product/`).
- **Invariant:** clicking "complete", self-reporting or watching a lesson never proves mastery. The PS says self-declared skills are weak until backed by evidence (`docs/PS.md`, profile section).
- **Invariant:** the LLM proposes, code checks and the student decides (D009 §5). The LLM never writes eligibility, a keyed grade or a proof state.

### V1 surfaces (all in the first release)

`docs/product/surfaces.md` §7: "Four screens and one agent. Navigation is Today, Plan, Board, You", plus the Professor and dock, and Admin. The Fork is in `docs/product/explore-converge.md` §5.6. The draft's routes (`/welcome`, `/today`, `/map`, `/board`, `/you`, `/fork`, `/admin`) are placeholders until matched to `wbs/1.1-ui-prototype`. Rows marked *draft* are not in `surfaces.md`.

| Surface | V1 behaviour (product IDs) | Backend |
|---|---|---|
| Landing *(draft)* | Explains the Professor | Static |
| Onboarding *(draft surface; DEMO-01)* | Goal, claimed skills, short adaptive check, "You're N skills from SDE-ready" | Profile, `diagnose` (EXP A3), Evidence |
| Today / Desk | HOME-01: 5/10/30 minutes → one step with a reason; HOME-02: **up to three change cards** (applied ones show Undo, proposed ones show Approve / Not this); HOME-03 Coming up; HOME-05 readiness rings; HOME-07: **never waits on a model call** | `next_step`, Change, `forecast` |
| Plan | PLAN-01 Journey, PLAN-02 Degree, PLAN-03 Skills (graph + evidence panel); PLAN-04 reading distance; PLAN-06 history | `plan`, `check`, graph |
| Board | BRD-02–08: Why this matters → Build it → The rule → Your turn → Walk it → On your own → Say it back. Lessons are generated live as scenes from a fixed component library (BRD-10/11); **answers are computed by the component's code** (BRD-12); open answers are graded several times against a checklist (BRD-13); a stock scene if generation fails twice (BRD-14); hint ladder (BRD-15); `/btw` (BRD-17) | Professor turn + engine |
| You | YOU-01 sourced, editable memory; YOU-03 observations; YOU-04 contest via a **three-question test-out**; YOU-06 no diagnoses or labels | Fact, Evidence |
| Professor and dock | PROF-01 one agent on every screen; PROF-02 explains (PS 2.5); PROF-04 return after side questions; PROF-08 "not possible" + nearest option; PROF-09 says when the KB doesn't cover something; PROF-10 retrieved text is data | Professor turn (D009 §3) |
| Fork | Compare journeys: proof, cost, overlap (FORK-01 onwards) | `forecast` / `fork` (D009 §4) |
| Admin | ADM-01 catalogue; ADM-02 impact preview ("this affects 12 plans"); ADM-03 students; ADM-04 time machine; ADM-05 reset | Admin service → `kb_changed` → re-check |

**Drift to flag:** the next-step order differs. HOME-09 says: sprint deadline > review about to lapse > card that unblocks the most > shared card while exploring > lead journey's next card. D009 §4 says: review due > struggling prerequisite > lead journey's next core card. The two leads need to settle it (OQ-14).

**Release scope ≠ implementation status.** The frontend has prototype screens; nothing in this file claims backend integration until code and tests show it.

### Hard PS constraints (`docs/PS.md` §5–6)

- `docker compose up`, linux/amd64, CPU-only, startup within minutes.
- **All images together under 5 GB.** The organisers' written answer (recorded in I-401): the limit covers the Docker images; only the data volume comes on top; no external database. **This supersedes D003**, which still says the DB image is outside the cap. Flag: D003's owner should record the written answer. With the slim Postgres image (626 MB instead of 3.22 GB) the budget is comfortable.
- Seed data as plain files with a reset; a bundled DB viewer (Adminer).
- Admin edits re-process affected state.
- Secrets come from env. Every LLM **and embedding** call goes through LiteLLM. If `EMBEDDING_MODEL` is unset, retrieval falls back to keyword search.
- **No outbound calls except the configured provider.** Known traps: fastembed and Hugging Face weight downloads, LiteLLM's remote cost map (set `LITELLM_LOCAL_MODEL_COST_MAP=True`), Next.js telemetry, Google fonts, CDNs, hosted OCR. A CI egress test enforces this (stream 7).
- Data is public, openly licensed or consented, and traceable to source (`docs/anonymity.md` for anything submitted).

## 2. Current state vs remaining V1 work

None of `kb/`, `kg/`, `pipeline/` or `frontend/` is on `main` yet. Each "exists" below names the branch it was seen on (12 Nov). Counts quoted from handoffs were not re-verified here.

| Component | Where it is | State | Next |
|---|---|---|---|
| `pipeline/` (inventory, clean, `chunk.py`, tag, group, link, defs, checks) | `wbs/4.1-skill-graph` | Exists (stream 4) | Keep; address QC and privacy findings (T004) |
| `kg/{cse,aids,common}` JSON, `kg/build.py`, `kg/SCHEMA.md`, `kg/test_build.py` | `wbs/4.1-skill-graph` | Exists. 1,248 note records; notes carry ids, pages and `covers`, but no text | Repair the 22 invalid `tests` refs (handoff figure); keep `SCHEMA.md` as the loader contract |
| `kb/` package: inventory, extract/OCR, catalogue, `load.py`, `retrieval.py`, eval, migrations `001`–`003` | `wbs/3.1-kb-ingest`, `wbs/4.1-skill-graph` | Exists. `retrieval.py` = FTS + MiniLM (fastembed) + RRF, owned by **stream 4** (`ops/streams.yaml`) | Route embeddings through LiteLLM; add windowed vectors (part 2 §5.3) |
| `kb/plan_kbv1.md`, `kb/cse_kbv1.md` | `wbs/3.1-kb-ingest` | Proposed plans; their pipeline and retrieval extensions are not built | Follow their step order |
| AGE + pgvector image and spike | `kg/spikes/pg_image/` on `wbs/4.1-skill-graph`; I-401 | Spike done | Stream 7 switches to the slim image, pinned by digest, without the AGE package (I-403) |
| DB load of the KG (`build.py --load`) | T006 | Draft | Migrations, load, idempotency |
| Planner, validator | `app/planner`, `app/validator` on `wbs/5.1-research` | Prototype on its own stack | Reconciled by D009 §6 |
| Student records, mastery, tutor, adapt, admin impact | — | Product scope | D009 slices (part 4 §15) |
| Frontend | `wbs/1.1-ui-prototype` | Prototype screens (D011) | Wire to the API; don't rewrite |

**Immediate stream 4 blockers:** the invalid `tests` refs; the loader contract; trust-policy enforcement; off-site OCR of exam papers (in drift between D002, D006 and the branch D007; see part 2 §4.1); and the embedding window check (part 2 §5.3). Resume the `cse_kbv1` work at the schema and retrieval extension step, not at raw inventory or cleaning.

## 3. End-to-end application architecture

```mermaid
flowchart TB
    U["Student / Admin"] --> WEB["Next.js frontend"]
    WEB -->|"typed REST + streamed replies"| API["FastAPI (app/)"]

    subgraph CORE["One Python application (D009 layers)"]
        TURN["Professor turn (stream 6)<br/>guard → route → context → handler → validate → reply → events"]
        ENGINE["Engine (stream 5), no LLM<br/>check · plan · next_step · diagnose · update_mastery<br/>schedule_review · adapt · struggle · forecast · fork"]
        KNOW["Knowledge + retrieval (stream 4)"]
        ADMIN["Admin impact + reset"]
    end
    API --> TURN
    API --> ENGINE
    API --> ADMIN
    TURN --> ENGINE
    TURN --> KNOW
    ENGINE --> KNOW

    subgraph DB["One PostgreSQL 16"]
        REL[("Relational: catalogue, rules,<br/>Evidence, Change, Fact, events")]
        GRAPH[("Skill graph: kg_nodes / kg_edges,<br/>recursive SQL (I-403)")]
        VEC[("pgvector + FTS")]
    end
    ENGINE --> REL
    KNOW --> GRAPH
    KNOW --> VEC
    ADMIN --> REL
    TURN --> GW["LiteLLM gateway app/llm/"]
    KNOW -->|"query embeddings"| GW
    GW -->|"only allowed egress"| LLM["Configured provider"]
    WORKER["Workers (same image)"] -->|"poll events"| REL
    WORKER --> GRAPH
    WORKER --> VEC
```

**Authoritative boundaries**

1. **Official academic facts:** catalogue and rules (`002_catalogue.sql` and later), never generated text.
2. **Curated knowledge:** reviewed `kg/**/*.json` → canonical `kg_nodes` / `kg_edges` rows, which are the graph (I-403). Every node has a stable canonical ID.
3. **Student truth:** the three shared records **Evidence, Change, Fact** plus the `events` table (D009 §2). Never conversational memory alone.
4. **Model output:** advisory text, goal parsing, lesson prose, rubric proposals. Validated before it changes state.

**Placement:** the frontend never decides eligibility, mastery or rule enforcement. FastAPI serves current state and runs the Professor turn. Workers do post-commit work (version promotion, indexing, re-check, adapt). Postgres is one transactional store. LiteLLM is a library inside the API and the offline tools; there is no proxy container.
