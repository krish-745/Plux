# Professor turn v1, integration: how 4B connects to every layer

**Status:** a proposal from tech-pm, dated 2026-11-13. It decides nothing. The owners are the ones named in [ProfessorTurn_v1.md](ProfessorTurn_v1.md) and in D009.

**What it's for:** one page that an engineer on any stream can read before writing code that touches the Professor turn. It says, for each layer:
- what exists;
- the exact functions and their logic;
- what's missing, and who builds it.

**How it was made:** by reading every pushed branch on 2026-11-13. Nothing was run.

**How each fact is marked:**
- **[seen]:** tech-pm read it in the source.
- **[reported]:** a read-only survey agent read the branch and nobody re-checked it.
- **[proposed]:** a suggestion, not agreed.

Where sources disagree, the drift is listed in §13 and nobody's call is made here.

**Read with:**
- [ProfessorTurn_v1.md](ProfessorTurn_v1.md): the seven steps, the Board, tiers, model calls and evals.
- [ProfessorTurn_v1_wiring.md](ProfessorTurn_v1_wiring.md): the frontend's seams.
- [deep/1](deep/1-stack-scope-status.md) to [deep/4](deep/4-contracts-ops-build.md): stack, retrieval, planning, contracts.

**Box names (as in [architecture_overview_v1.md](architecture_overview_v1.md)):**
- **4A:** Knowledge.
- **4B:** Professor turn.
- **4C:** Engine.

**Labels fixed:** [ProfessorTurn_v1.md](ProfessorTurn_v1.md) §7 had Knowledge as "4C" and Engine as "4A". It now matches the overview.

---

## 1. Branch heads read

| Branch | Head | Stream, owner | What it holds for 4B |
|---|---|---|---|
| `wbs/4.1-skill-graph` | f5feb2d (kg work 548fdef) | 4, tech-1 | The 4A graph: `kg/`, `pipeline/`, `kb/` retrieval and migration 004 |
| `wbs/5.1-research` | 22d9397 | 5, tech-2 | The 4C engine (`engine/`), the app skeleton (`app/`), Alembic, seed CSVs, D010 |
| `wbs/3.1-kb-ingest` | 3aa801c | 3, tech-3 | The `kb/` package: LLM wrapper, ingestion, OCR, migrations 001–003, retrieval gold set |
| `wbs/3.2-site-scraper`, `wbs/3.3-source-registry` | cee91fb, 661e3ea | 3, tech-3 | The scraper; the source registry, including Mechanical and external sources |
| `wbs/2.2-harness` (includes 2.1) | a3cf42b | 2, tech-pm | `evals/`: simulator, 60 + 3 profiles, `events.yaml`, 13 measures |
| `wbs/1.1-ui-prototype` | 2019b01 | 1, product-lead | `frontend/`. See the wiring file |
| `main` | 16aca02 | all | PRD v0.2, D009, D011–D013, tasks, status |

**Not on any branch [seen]:**
- `professor/`.
- A runtime FastAPI route other than `/health`.
- The tables `events`, `lesson_run`, `turn_trace`, Fact or Change.

**Stream 6 (tech-lead) code starts from zero.** The pieces below are what it can reuse.

---

## 2. The stack as built (not as planned)

The target stack is in [deep/1 §0](deep/1-stack-scope-status.md). This is what the code actually uses today. All [reported] unless marked.

| Concern | In the code | Where | Against the decision |
|---|---|---|---|
| API | FastAPI ≥0.110, uvicorn, Pydantic v2 | `app/` on 5.1 | Matches D009. Only `GET /health` exists |
| ORM and migrations | SQLAlchemy 2 + Alembic (one revision, 0001) | `app/models.py`, `alembic/` on 5.1 | D009 wants one Alembic chain. `kb/` still applies raw `*.sql` with its own `db.migrate()` (3.1, 4.1) |
| Database | Postgres 16 + pgvector 0.8.0. App default is SQLite | `kb/docker/postgres/Dockerfile`; `app/config.py` | The kb image base is still `apache/age:release_PG16_1.5.0`, against D013 (no AGE) |
| Graph queries | Recursive SQL on `kg_edges` (4A); NetworkX `MultiDiGraph` in process (app) | 4.1 migration 004; 5.1 `app/graph/store.py` | D013 plus D009 §6 allow NetworkX as a read cache only. Today the app builds its graph from its own tables, not from `kg_*` |
| Planner | OR-Tools CP-SAT, 1 worker, seed 0, deterministic time limit | `app/planner/` | Matches D009 (EXP R1 default) |
| LLM | LiteLLM: two wrappers (§5). kb lock pins 1.109.0; app has `litellm>=1.40` unpinned | `kb/src/kb/llm.py` (3.1); `app/llm/client.py` (5.1) | D009 wants one gateway at `app/llm/` (T008) |
| Embeddings | fastembed, in process, `all-MiniLM-L6-v2`, 384 dims. **Not declared** in `pyproject` or `uv.lock` | `kb/src/kb/retrieval.py` (3.1, 4.1) | Breaks PS §5: it bypasses LiteLLM and downloads weights at first use |
| Search | Postgres FTS (`websearch_to_tsquery`, `ts_rank_cd`) + pgvector cosine + RRF k=60 | `retrieval.py` | Matches deep/2 §5. Chunks only (§3.4) |
| Offline pipeline | stdlib scripts; OCR through an external API at build time | `pipeline/` (4.1), `kb/extract/` (3.1) | OCR route D007 (Datalab) conflicts with root `CLAUDE.md` "never send an exam paper out" (OQ-12) |
| Frontend | Next.js 16.4.3, React 19, valtio, vitest | `frontend/` | D011 |
| Evals | Python, pytest; `python -m evals` | `evals/` (2.2) | T005 done |

---

## 3. 4A Knowledge (stream 4, tech-1)

### 3.1 What exists, by programme [reported, counts from `kg/*/out/*.json`]

| Programme | Courses | Leaf skills | Topics | Questions | Notes | Gaps |
|---|---|---|---|---|---|---|
| CSE (`kg/cse/`) | 61 | 1,587 | 506 | 3,433 | 1,586 | 59% of skills have no question; 80% have no note |
| AIDS (`kg/aids/`) | 58 | 1,516 | 485 | 3,524 | 1,672 | 55% no question; 78% no note |
| Common first year (`kg/common/`) | 11 files | in CSE/AIDS | | | | No `out/` of its own |
| **Mechanical** | **none** | | | | | Not on any `kg/` branch [seen: `kg/` holds only `aids`, `common`, `cse`, `seed`, `spikes`] |

**The seed (`kg/seed/kg.seed.gz`):**
- **Contents:** 69 courses, 7,939 nodes, 1,750 skills, 3,885 questions, 3,625 answers, 1,672 notes and 15,562 edges.
- **Goals:** 2, `goal_software_engineer` and `goal_ai_engineer`. Both are proposed and tagged by a model.
- **Note windows:** 0.

**Mechanical today:**
- **Sources only.** The registry on 3.3 has a `core_mech` field (C1–C10) [reported]:
  - MIT OCW core Mech courses, `ship_nc`;
  - TU Delft OCW, `ship_nc`;
  - LibreTexts;
  - NPTEL, `link` only.
- **No graph.** I-404 says the institute's Mechanical material is thin.
- **Why it matters:** **N01 Riya is Mechanical Year 2**, and SCP-01 puts Mechanical in the MVP. Her journey cards (SDE, AI) are computing cards, so her lessons draw on the CSE graph. Her degree plan (electives, minor, credit cap) needs Mechanical **catalogue** rows (courses, rules), which neither `kg/` nor the 5.1 seed holds. Owners: stream 3 for the catalogue, stream 4 for the graph.

### 3.2 Data model (migration `004_graph.sql`) [seen]

The node, edge and question tables below are [seen]. Notes, note windows, the view and the indexes are [reported].

- **`kg_nodes(id, kind)`:** `kind` is one of course, topic, skill, question, stem, note or goal. Each node also has a row in its kind's own table (`kg_courses`, `kg_topics`, `kg_skills` with `aliases text[]`, `kg_goals`, `kg_questions`, `kg_notes`), joined on `(id, kind)` with cascade delete.
- **`kg_edges(src, type, dst, w)`:**
  - `type` is one of part_of, requires, tests, covers, derived_from or needs.
  - `w` is between 0 and 1.
  - An edge can't point to itself.
  - Indexed on `(src, type)` and `(dst, type)`.
- **`kg_questions`:**
  - `source` is pyq, tutorial, assignment or derived.
  - `format` is mcq, msq, short, long, numeric, code or proof.
  - `difficulty` is an int from 1 to 10, a comparative rank recomputed on every load.
  - Answers sit in `kg_answers`. **Not yet checked by a person** [reported].
- **Elsewhere:**
  - `kg_note_windows` holds `halfvec(384)` with an HNSW index. **It's empty, and no writer exists.**
  - The view `kg_node_courses` walks `part_of` up to a course.
- **The shape of the graph:**
  - Course → part_of → Topic → … → Skill (a leaf).
  - Skill → requires → Skill.
  - Question → tests → leaf (weights sum to 1).
  - Note → covers → leaf.
  - Goal → needs → skill.
  - **Mastery lives only on leaf skills** (`kg/SCHEMA.md`).
- **Ids:** lowercase snake_case, never renamed once used. Real course codes are aliased (CSX07 …).
- **Misconceptions: not in the schema.** No node, edge or field. 4B §3 and §4 rely on "2–3 misconception candidates from the KG", so they have **no source today**. See §3.5.

### 3.3 How the graph gets built and loaded [reported]

1. **The offline pipeline** (`pipeline/`): OCR and clean → 600-word rule chunks → group and tag with a model (proposed review) → link → write `kg/<prog>/{courses,questions,notes}/*.json`.
2. **`kg/build.py`** (stdlib only):
   - It validates refs, cycles, leaf-only `tests` targets, prerequisites from the same or an earlier semester, and question rules.
   - It writes `out/{ontology,modules,graph,index,questions,coverage,gaps}.json` per programme.
3. **Loading:** `kg/build.py --load` (or `kg/load_pg.py load()`) COPYs everything into the `kg_*` tables in one transaction, and only when they're empty. `--reset` replaces them. `--load-seed` and `--export-seed` handle the seed.
4. **The `part_of` weight** comes from past-paper marks. Difficulty is a model's 4-criterion rating (sum 4–16), turned into a 1–10 rank.

### 3.4 Retrieval: what the Professor can call today [seen signatures]

| Function (`kb/src/kb/retrieval.py`) | Signature | Logic |
|---|---|---|
| `search_content` | `(conn, query, k=10, mode="hybrid"\|"sparse"\|"dense", course=None, doc_type=None) -> list[dict]` | 1. A course-code regex gives a fast path. 2. `sparse` (FTS) and `dense` (pgvector `<=>`). 3. `rrf(k=60)` fuses them. Returns `chunk_id, sha256, title, course, doc_type, page, snippet` (300 chars) |
| `sparse` / `sparse_or` | `(conn, query, k=50, course, doc_type)` | `websearch_to_tsquery`, ranked by `ts_rank_cd`. The OR-of-terms version is the fallback |
| `dense` | same | Cosine over `chunks.embedding vector(384)` |
| `build_chunks`, `embed_missing` | `(conn, doc_ids) -> int`, `(conn, batch=256) -> int` | Split on blank lines (target 1,500, hard 2,400 chars); embed the first 2,000 chars of each |

**Gold set:**
- 50 queries in `evals/kb/gold/queries.jsonl` (3.1).
- Recall@5 on a 25-query slice: FTS 0.92, dense 0.52, hybrid 0.88, against a bar of 0.85 [reported].
- The queries are seeded from page text, so they favour keyword search.

**It searches page chunks only.** No function searches `kg_notes`, note windows or skills.

**No skill-scoped read API exists.** There's no Python `prerequisites_of`, `questions_for` or `notes_for`. Today you have to run the SQL or read `out/index.json` (`skill_to_questions`, `skill_to_notes`, `skill_to_prereqs`, `goal_to_skills`).

### 3.5 The 4A read API the Professor needs [proposed: stream 4 owns it, stream 6 consumes it]

Plain functions over one connection, pure reads, each with a test against the seed.

| Function | Returns | How it works | Used by 4B step |
|---|---|---|---|
| `leaves_of(node_id)` | leaf skill ids | Recursive walk down `part_of` | 3, 4 (card → leaves) |
| `prerequisites_of(skill_id, depth=None)` | ids, nearest first | The recursive `requires` query already in `kb/tests/test_graph_schema.py` (UNION stops cycles) | 4 (`struggle`, insert prereq) |
| `questions_for(leaves, format_in, exclude_ids, difficulty_range)` | question rows + answer + `tests` weights | `kg_edges type='tests'`, filtered | 4 (checks, test-out, variants) |
| `notes_for(leaves, k)` | note rows with page refs | `covers` edges first; FTS over `kg_notes.tsv` if too few | 3 (lesson material), 6 (citations) |
| `search_notes(query, leaves=None, k)` | cited snippets | Hybrid over notes once the windows have a writer; until then `search_content` | 3 (side question, "explain") |
| `goal_skills(goal_id)` | skill ids + weights | `needs` edges | 4 (vague goal, Fork) |
| `misconceptions_for(leaf)` | 0–3 short statements + source | **Needs a schema change**: a `misconception` node kind plus `confuses` edges, or a jsonb field on `kg_skills`. Interim: the frontend components' `why(data, ask, pick)` covers keyed items | 4 (wrong-answer reaction) |

**The `recursion` card, traced [seen]:**
- **Engine topics:** `c_recursion` (3 leaves, 19 linked questions, 7 notes) and `recursion_unfolding` (2 leaves, 13 questions, 0 notes) in `kg/cse/out/`.
- **Combined, without double counting:** 5 leaves, 29 questions and 7 notes.
- **Enough content:** that's sufficient for slice 1, one card proven.

---

## 4. 4C Engine (stream 5, tech-2)

### 4.1 Records (`engine/types.py`, frozen dataclasses) [seen in part, rest reported]

| Type | Fields |
|---|---|
| `Evidence` | `id, leaf, passed, strength (strong\|medium\|weak), at, item_id, unseen, alone, kind (check\|claim\|grade\|review\|milestone)`. **Always on a leaf** |
| `CardDef` | `id, name, topics, leaves (frozenset), journeys (Membership: journey_id, branch, weight, order), bar (Bar: kind default\|timed_set\|rubric\|milestone, text, min_strong=2)`. A card with no topics gets the synthetic leaf `card:<id>` |
| `CardState` | `card_id, proof (not_started\|you_said_so\|practising\|proven\|review_due), value, leaves_seen, leaves_total, failing_leaves, struggling, test_out_offered` |
| `StudentSnapshot` | `student_id, journeys (Journey: id, lead), evidence, reviews_due {card→datetime}, now` (the clock is an input) |
| `Step` | `kind (review\|unblock\|learn\|test_out\|practise\|outside\|none), card_id, minutes, support (guided\|free), reason (a code), leaves, facts {str:str}` |
| `Item`, `Answer`, `Diagnosis` | `Item(id, tests {leaf→w}, difficulty on an Elo scale)`, `Answer(item_id, correct, hinted)`, `Diagnosis(card_id, mode, ability, asked, next_item, stop, proven)` |

### 4.2 Functions that exist

**`card_state(card, evidence, review_due=False) -> CardState`** (`engine/cards.py`) [seen]
1. Keep only evidence on the card's leaves.
2. "Assessed" means `kind != claim` and `strength != weak`.
3. The latest assessed result on each leaf decides `failing_leaves`.
4. `struggling` means at least 2 fails among the last 3 assessed.
5. The proof state:
   - no evidence → `not_started`;
   - only claims or weak → `you_said_so`;
   - the bar is met **and** no leaf is failing → `proven` (or `review_due` if a review is due);
   - otherwise → `practising`.
6. The default bar: 2 passing strong items with distinct ids, at least one `unseen` and `alone` (CARD-09).
7. `test_out_offered`: `you_said_so`, or practising on a grade only.
8. "A failing leaf blocks Proven" goes beyond the PRD. D010 asks the product lead about it.

**`readiness(cmap, journey_id, states) -> float`** [seen]
- It's the sum of weight × value over the sum of weights.
- The weights are core 3, support 2, stretch 0.
- The values are 0, 0.1, 0.4, 1.0 and 0.7 (CARD-06 to CARD-10, CARD-13).

**`next_step(student, minutes, cmap) -> Step`** (`engine/next_step.py`) [seen]
1. If `minutes < 5`, return `none` ("too_short").
2. If a card is in `review_due` with a due date that has passed, return the earliest: `review`, at most 10 minutes, free.
3. Otherwise find the target: the next core card on the lead journey that isn't proven or due. If there's none, return `none` ("journey_done").
4. *(Steps 4–5 read from the call sites; the helper bodies are [reported].)* If the target or one of its ancestors is struggling, return `unblock` on that card: guided, at most 20 minutes, `facts.blocks = target`.
5. Otherwise take the deepest unproven prerequisite of the target. On that card:
   - an outside card → `outside`;
   - `test_out_offered` → `test_out`, at most 10 minutes;
   - not started → `learn`, guided;
   - anything else → `practise`, free, on the failing leaves.
6. **Drift:** this follows D009 §4, not HOME-09 (OQ-14, §13).

**`diagnose(card, answers, bank, mode="gaps", prior=None) -> Diagnosis`** (`engine/diagnose.py`) [reported]
1. Elo per leaf: ability += 0.4 × w × (score − p), where p = logistic(ability − difficulty). A score is 1, or 0.5 for a right answer after a hint, or 0 for a wrong one.
2. The limits: test-out 3, placement 3, gaps 12.
3. Test-out stops early: it's `proven` after 3 rising items, all right with no hint, and any miss ends it (CARD-12).
4. Gaps stops once at least 4 have been asked and every leaf has been seen twice.
5. The next item:
   - in test-out, the lowest difficulty above the last one asked;
   - otherwise, the least-seen leaf, then the item with p nearest 0.5.

**`check(plan, req, facts) -> list[Violation]`** [seen]
- It wraps `app/validator/check.validate`. An empty list means valid.
- **The engine imports `app`.** That runs against D009's layering, where the engine is pure.

### 4.3 Functions D009 names that don't exist yet [reported]

`update_mastery` (A1), `schedule_review` (A2), `adapt` (A4), `struggle` (A6), `forecast` and `fork`.

**Interim, so 4B can be built on stable names [proposed, stream 5 to accept or replace]:**

| Function | Interim behaviour, until T010 reports |
|---|---|
| `record_evidence(evidence) -> CardState` | Append the row (Postgres), then recompute `card_state` for each card that holds the leaf. Mastery = the state machine above |
| `struggle(student, card) -> "step_down" \| "continue"` | STR-03 (`docs/product/systems.md`): no three right in a row within ten attempts means step down. **Drift:** the engine's `struggling` flag uses 2 fails in the last 3 (§13) |
| `schedule_review(card, state) -> datetime \| None` | No interim interval is sourced. Leave the review date unset until A2 reports (T010, 17 Nov) |
| `adapt(event) -> list[Change]` | One rule per `evals/events.yaml` case (ADP-01 to ADP-11), each passed through `check()` |

### 4.4 The 5.1 app skeleton: parts 4B can reuse [seen signatures, logic reported]

**Not plug-in yet:** these functions take the app's `GraphStore` and session. Those are built from the 5.1 seed tables (`skill`, `course`, `goal` with ids `G-SDE`, `G-MLE`, `G-PM`), not from `kg_*`. `Catalogue.from_graph` builds the goal enum from `graph.goal_ids()` [seen]. **They become reusable once drift 7 (§13) is settled and `GraphStore` reads the one catalogue.**

| Piece | Signature | Why it matters to 4B |
|---|---|---|
| `parse_goal(text, graph, llm)` | `-> ParsedGoal` (`app/llm/parse.py`) | **This is 4B's `goal_map`, already built.** Unknown course codes are caught before any model call. The JSON schema is an **enum built from the graph**, so the model can't invent an id. Two attempts (the second carries the validation error), then a `Clarification` (PROF-05). Keyword fallback with no model |
| `parse_rules(text, graph, llm)` | `-> ParsedRules` | Free-text constraints become `RuleSpec`, 10 kinds (credit and hour caps, no class before or after, avoid or require a course, …) |
| `check_text(text, facts)` | `-> CheckResult` (`app/llm/explain.py`) | **4B step 5's claim check, already built.** Every course code and number in the text must appear in the facts |
| `explain_plan`, `explain_infeasibility` | `-> Explanation(text, source llm\|template, rejected_attempts)` | **4B's `why_word`, already built.** The model sees facts only, gets 2 tries, then a deterministic template |
| `personalise(session, graph, student_id, text, llm, explain=True)` | `-> PersonaliseResult (plan\|infeasible\|clarify)` (`app/pipeline.py`) | A complete text → goal → rules → plan → explain flow. `assert_closed_world` raises if any code outside the catalogue appears |
| `plan_or_explain`, `repairs_for` | `app/planner/conflicts.py` | QuickXPlain minimal conflict, then repairs (relax a student rule, request an exception, extend the horizon). **This is PROF-08's "blocking rule + nearest option" in code** |
| `create_plan`, `replan`, `plan_diff` | `app/service.py` | Versioned plans with a diff. `replan` freezes past terms. This is the source for Change records |

**Planner, briefly [reported]** (`app/planner/`):
- **Variables:** Boolean `x[course, term]`.
- **Hard constraints:** one offering per course; no slot clash.
- **Relaxable groups:** rule, prerequisite, core, milestone, hours cap and keep, each with an assumption literal.
- **Objective:** gap coverage +10, format +2, a risk penalty, a delay penalty and filler −5.
- **The validator** `app/validator/check.py` never imports the planner (a test enforces it). It's the independent `check()`.

**Mastery drift [reported]:**
- `app/student_state.py` uses a per-skill score (`MASTERED 0.7`, `PASS 0.4`, claims at 0.3).
- `engine/cards.py` uses the PRD's proof bar.
- The two disagree. **The engine's rule is the one D009 names.** The app's planner should read `CardState`, not `skill_state` (stream 5).

---

## 5. The LLM gateway (stream 6, T008)

Two wrappers exist, and each has half of what the engineering skill requires [seen signatures]:

| Need | `kb/src/kb/llm.py` (3.1) | `app/llm/client.py` (5.1) |
|---|---|---|
| Call type + prompt version | ✓ `complete(*, call_type, prompt_version, system, user, schema, timeout=90, max_retries=4)` | ✗ |
| Cache keyed by (call type, prompt version, model, input) | ✓ a file per SHA-256 | ✗ |
| Retries honouring `Retry-After` | ✓ (backoff capped at 120 s) | ✗ |
| Rate and daily cap | ✓ `KB_LLM_RPM`, `KB_LLM_DAILY_CAP` | ✗ |
| Strict JSON schema output | parse + one regex repair | ✓ `response_format json_schema strict`, falling back to `json_object` |
| Test double, call counting | ✗ | ✓ `FakeLLM`, `count_llm_calls()` |
| Embeddings through LiteLLM | `embed()` exists, but retrieval uses fastembed | ✓ `embed()` with `EMBEDDING_MODEL` |
| Circuit breaker, streaming | ✗ | ✗ |

**[proposed] One gateway at `app/llm/`:**
- **API:** the `LLMClient` Protocol from `app`, plus kb's call-type/version signature, cache, retries and caps.
- **Additions:** a circuit breaker (open after N failures, half-open probe) and `stream_text()` for step 6.
- **Callers:** `kb` imports it, and retrieval embeds through it.
- **Call types:** every 4B §8 call type is registered with a schema, timeout, budget and fallback.
- **Config:** env vars only (`LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`, `EMBEDDING_MODEL`), `LITELLM_LOCAL_MODEL_COST_MAP=True`, and LiteLLM pinned by hash.

---

## 6. The store: what 4B writes, and where

**Today there are three separate schemas [reported]:**
1. **`kb/migrations/001–004`** (raw SQL): sources, catalogue, chunks and the `kg_*` graph.
2. **`alembic/0001`** on 5.1: the app's `skill`, `course`, `goal`, `rule`, `student`, `evidence` (per skill, score 0–1), `skill_state`, `plan`, `plan_item` …
3. **The frontend's `localStorage`** (`funda-mvp-v1`): change log, evidence, prefs and journey.

They hold the same things twice: courses, skills and evidence. There's no `events` table.

**[proposed] Tables 4B needs, in the one Alembic chain (stream 7 runs the chain; each stream owns its tables):**

| Table | Owner | Columns (essentials) | Written by 4B step |
|---|---|---|---|
| `evidence` | 5 | id, student_id, leaf_id, item_id, passed, strength, unseen, alone, kind, at, source (lesson_run or turn id) | 4 via `record_evidence`, never directly |
| `card_state` (cache) | 5 | student_id, card_id, proof, value, struggling, updated_at | Engine only |
| `lesson_run` | 6 | id, student_id, card_id, scene_id, stage (BRD id), is_variant, tries, hint_rung_max, walk_at, resume_stage, plan_version, context_version, started_at, ended_at | 4 (Board handler), 7 |
| `scene` | 6 | id, card_id, origin (live\|stock), schema_version, json, validator_errors, prompt_version, content_hash | 4 (`lesson_scene`) |
| `turn_trace` | 6 | id, student_id, session_id, route, confidence, context_ids, code_decisions, model_calls (type, version, tokens, latency, cache hit), checks, fallback, created_at. PII scrubbed, short retention | 7 |
| `fact` | 6 (writer), 1 (screen) | id, student_id, kind (goal, constraint, observation, "you said"), text, source, status (draft, confirmed), confirmed_at | 7 (session notes), onboarding |
| `change` | 5 | id, student_id, tier, title, why, source, state (applied, proposed, approved, undone, declined), alt, reason, plan_version, valid_until | Engine `adapt`; 4B only through `propose_change` |
| `events` | 7 | id, type (D009 §2 list), student_id, payload jsonb, created_at, claimed_at | 7 (same transaction as the writes) |

**[proposed] Catalogue:** courses and rules have one home. Either `kg_courses` or migration 002's `courses` (an open item in `kg/SCHEMA.md`). The app's own `course` table then becomes a view or goes away (streams 3, 4 and 5).

---

## 7. The seven steps, layer by layer

For each step: what goes in, what it calls (and whether that exists), what comes out. 4B describes the intent. This adds the wiring.

| Step | Input | Calls | Exists? | Output |
|---|---|---|---|---|
| **1 Guard** | Raw text, screen, lesson_run id | PII redaction (rules); injection rules (seed from the frontend `professor.ts` regexes and the `test_pipeline` injection cases on 5.1); unknown-code guard (`unknown_course_mentions`, 5.1) | Partly: the code guard exists; redaction and classifier don't | A label (safe, injection, off-topic, integrity) + redacted text. **No writes** |
| **2 Route** | Label, text, screen, lesson stage | Rules first (slash commands, Board stage, keywords from `professor.ts`); `route_classify` through the gateway if unsure | Rules exist in TypeScript only | Intent (D009's six) + sub-intent + confidence, or a clarifying question |
| **3 Context** | Intent, student id | The student card from `card_state` × `CardMap.journey` + `fact` + open `change`; on demand: `notes_for`, `questions_for`, `search_content`, `plan`, `evidence` | `card_state` and `CardMap` exist; the 4A read API doesn't (§3.5) | The prompt in order A→D (4B §3), with untrusted text wrapped |
| **4 Handler** | Context | **learn:** `next_step` → `lesson_scene` or stock. **Answer a check:** the component grade (Q10) → `record_evidence`. **Ask why:** `change` + `explain_plan`/`check_text`. **Change the plan:** `parse_goal`/`parse_rules` → `adapt` → `check`. **Side question:** save `lesson_run.resume_stage` → `search_notes`. **Chat:** a template | `next_step`, `parse_*`, `explain_*` and `check` exist; `record_evidence` and `adapt` don't | Domain result (a step, evidence, a Change, an answer) |
| **5 Validate** | Draft reply + facts | `check_text` (claims); the leak check against the component's answer and secret labels; `validateScene` (TS) or its port; `check()` for any change | `check_text` (5.1) and `validateScene` (frontend) exist; the leak check doesn't | Pass, or repair once, then a stored hint or template |
| **6 Reply** | Validated parts | The gateway's `stream_text`; the dock's `Reply` union; scene JSON | Union and scene types exist (frontend); streaming doesn't | Streamed `fetch` POST (deep/4 §10) |
| **7 Emit** | Everything above | One transaction: `evidence`, `lesson_run`, `turn_trace`, `events` | None of these tables exist | Rows + events for workers |

### 7.1 Flow A: the Board for `recursion`, which is slice 1 [proposed]

1. `POST /lessons/start {card: recursion}`.
2. The handler reads `next_step`, and `card_state(recursion)` says Practising.
3. It loads the scene: the stock `stack` scene (frontend `stock.ts`, served by the server) until `lesson_scene` is wired.
4. It creates `lesson_run` (stage BRD-02).
5. It returns the scene without `claimed` or the checklist.
6. The student answers: `POST /lessons/{id}/answer {pick}`.
7. **The server** computes `answer(data, ask)`, where component code runs per Q10.
8. Strength comes from code:
   - first try with no hint → strong;
   - after a hint or the walk-through → medium;
   - "just show me" → weak.
9. `record_evidence` writes one row per leaf the item tests, then recomputes `card_state`.
   - **Gap:** a `Scene` carries only `card`, but engine `Evidence` must sit on a leaf of the card. Otherwise `card_state` ignores it. Today nothing maps a scene's ask to leaves.
   - **[proposed]** Add a `tests: {leaf: w}` map to each ask in the T008 scene schema, checked against `leaves_of(card)`. Or attach a KG question id, whose `tests` edges already carry the leaves.
10. If the answer is wrong, `struggle()` decides: step down (`next_step` will return `unblock`) or walk it (BRD-06). `why(data, ask, pick)` gives the reason, and `hint_word` can reword it.
11. The variant (BRD-07) is an unseen item: either the scene's `variant`, or a `questions_for(leaves, exclude_ids=seen)` item.
12. Say it back (BRD-08): `grade_rubric` ×2 at temperature 0, recorded only if they agree. It's medium strength.
13. Emit `evidence_recorded`, plus `mastery_changed` if the proof state moved. Then the worker runs `schedule_review` if the card is proven.

### 7.2 Flow B: "I'm preparing for software" [proposed]

1. Route: change the plan, vague goal.
2. `parse_goal(text, graph, llm)`. Its enum comes from the app's goal table (`G-SDE`, `G-MLE`, `G-PM` today). The journey list must become the one goal list first: 4 journeys, against 3 app goals and 2 `kg_goals` (§9).
3. If the result is a `Clarification`, return one question with the options from code plus "not sure" (PROF-05).
4. The student taps. Write a `fact` (`you said`, confirmed), then `goal_changed`.
5. **The goal itself is saved:** that's the student's tier 3 act.
6. **The plan isn't applied:** the worker runs `adapt(goal_changed)` → `check()` → a **proposed** Change that redraws the journeys (ADP-08), with Approve / Not this (4B §5). The reply cites the fact.

### 7.3 Flow C: "Why did my plan change?" [proposed]

1. Route: ask why.
2. Read the latest `change` rows for the student.
3. Build facts from the Change record and the `plan_diff`.
4. Write the reply with `explain_plan`-style narration, with `check_text` as the gate and a template on failure (EXP P3).
5. Return the `words` reply with `cites` = Change source. Works with the model down.

### 7.4 Flow D: Riya asks "Can I take the minor?" (DEMO-02) [proposed]

1. Route: change the plan. The request adds the minor's courses.
2. `check()` returns a CGPA violation: eligibility 7.5, and Riya has 7.4. The engine tests already cover this case [reported].
3. `plan_or_explain` gives the best valid plan without the minor, and `repairs_for` names what would unlock it.
4. `explain_infeasibility` words the reply: the blocking rule, the nearest option, and the CGPA that unlocks it (PROF-08). It never says yes to what `check()` rejects.
5. **Blocked on:** the Mechanical catalogue and the minor rule as data (§3.1).

---

## 8. Frontend contract (stream 1)

The full seam table is in [ProfessorTurn_v1_wiring.md](ProfessorTurn_v1_wiring.md) §1.

**In short:**
- `loadScene` → `POST /lessons/start`.
- `answerScene` → `/answer`.
- The dock `reply()` → `POST /professor/turn`.
- `rank()` → `GET /today`.
- `record()` → server-side only.
- `log.ts` → `/changes`.
- `persist.ts` → the tables in §6.

**[proposed]**
- TypeScript types come from FastAPI's OpenAPI (deep/4 §10).
- The scene and `Reply` schemas are written **once**, from `frontend/src/scenes/types.ts` and `src/mvp/professor.ts`, and agreed under T008.

---

## 9. Ids: six lists, one needed

| List | Example for Search trees | Journeys | Where |
|---|---|---|---|
| PRD Appendix A | names only, no ids | 4 (SDE, AI, Founder, Designer) | `docs/product/journeys.md` |
| Engine card map | `search_trees` | `sde`, `founder` | `engine/data/cards.sample.json` (5.1) |
| Evals | `search_trees` | `sde`, `ai`, … | `evals/students/cards.yaml` (2.2), 37 cards |
| Frontend | `bst` | `sde`, `pm` (+ `ai`, `design` with no plan) | `frontend/src/base/journey.ts` |
| KG goals | `goal_software_engineer`, `goal_ai_engineer` | 2 | `kg/goals.json` (4.1) |
| App goals | `G-SDE`, `G-MLE`, `G-PM` | 3 | `seed/goal.csv` (5.1), sample |

**[seen]** The engine and the evals already agree on snake_case card ids taken from the names.

**[proposed]**
- That spelling becomes the one list, made from Appendix A by `kg/build.py` into the D010 `kg/cards.json`, which doesn't exist yet.
- The frontend maps to it, and the KG goal ids follow the journey ids.
- Who decides: stream 5 and the product lead. Each file change is a task to its stream.

---

## 10. The named students across the layers

| Student | Programme | Journeys | Engine cards | KG content | Board scenes | Main gaps |
|---|---|---|---|---|---|---|
| **N01 Riya** | **Mechanical** Y2, CGPA 7.4 | SDE lead, AI exploring | SDE ✓; AI cards missing from the card map | Computing cards via CSE ✓; **Mechanical catalogue ✗** (electives, credit cap, minor rule at 7.5) | `recursion`, `bst` ✓ | DEMO-02 needs Mech catalogue and rules; the AI journey isn't in the engine sample |
| **N02 Kabir** | CS Y3, CGPA 8.1 | Founder (committed) | Founder ✓ (11 cards, several outside) | Founder cards are mostly **outside** cards (no graph leaves) | `metrics`, `priority`, `unit` ✓ | Outside cards need milestone and rubric bars (CARD-14); late-joiner intake (ONB-16) has no backend |
| **N03 Meher** | CS Y1, CGPA 8.4 | Designer, SDE, Product | Designer ✗ | Designer cards ✗ (D012 added the journey) | `contrast` ✓; `hierarchy` needs a new component | The Fork (ADP-09) needs `forecast` and `fork`, which don't exist |

The fixtures are in `evals/students/named/N01–N03.yaml` (2.2). The expected behaviour is in `docs/product/students.md` 6.4.

---

## 11. Evals that gate 4B

**Exists [reported]:**
- `python -m evals` runs student checks, simulator validity, the events check and 13 measures.
- Only **M-07** (questions to a usable diagnosis, at most 12) is wired, through `evals/adapters/engine.py`. It calls `diagnose` alone, with `ENGINE_PATH` pointing at a checkout that has `engine/`.
- **sim-1:** P(correct) = 0.2 + 0.75·Φ((mastery − difficulty)/0.15). Hints close 30% of the gap, and misconceptions persist for 2–4 corrections. It has no prerequisite links. **Frozen from 17 Nov** for T010.
- `events.yaml`: 11 ADP cases, each with its trigger, fixture student, expected change and tier.

**[proposed] Additions for 4B (stream 2 writes them; 4B §9 lists the bars):**
- **Route set:** seeded from `frontend/src/mvp/professor.test.ts` and 5.1's `tests/test_parse.py`.
- **Leak set:** includes the bundle check from the T008 note.
- **Same answer, same grade (M-08):** run on the answer endpoint.
- **Model down:** the provider is unset (`get_llm()` returns None on 5.1), and every flow in §7 must still complete.
- **Turn-level adapter:** a second adapter beside `adapters/engine.py` that drives `POST /professor/turn` for the N01–N03 rows in `students.md` 6.4.

---

## 12. PS-gate risks found while reading (`docs/PS.md` §5–6)

| Risk | Where | Owner |
|---|---|---|
| Embeddings via fastembed bypass LiteLLM and download weights (an outbound call) | `kb/src/kb/retrieval.py` | 4 + 6 |
| `fastembed` is imported but not declared, so a fresh install fails | `kb/pyproject.toml`, `uv.lock` | 4 |
| `litellm` is unpinned in `app` | 5.1 `pyproject.toml` | 6 |
| The DB image is still based on AGE (3.2 GB vs 0.6 GB slim, D013) | `kb/docker/postgres/Dockerfile` | 7 + 4 |
| `Dockerfile` copies `evals/`, which doesn't exist on 5.1; `make eval` calls `evals.run`, which doesn't exist | 5.1 root | 5 |
| `load.py` imports `kb.catalogue`, which is missing on 4.1 | 4.1 `kb/src/kb/load.py` | 4 |
| OCR sends scanned papers to an external API (D007, on 3.1), against root `CLAUDE.md` | `kb/extract/` | Tech lead + 3 (OQ-12) |
| Answer keys haven't been checked by a person, yet they would grade students | `kg_answers` | 4 |

---

## 13. Drift and open questions

| # | Drift or question | Sources | Who |
|---|---|---|---|
| 1 | Box labels: 4B §7 swaps 4A and 4C | 4B §7 vs overview | tech-pm (doc fix) |
| 2 | Next-step order (OQ-14) | HOME-09 + frontend `next.ts` vs D009 §4 + `engine/next_step.py` | Stream 5 + product lead |
| 3 | Mastery: per-skill score vs the PRD proof bar | `app/student_state.py` vs `engine/cards.py` | Stream 5 |
| 4 | "A failing leaf blocks Proven" | D010 | Product lead |
| 5 | Misconceptions have no home in the graph | `kg/SCHEMA.md` vs 4B §3/§4 | Stream 4 + tech lead |
| 6 | Notes: `kg_notes` + windows vs chunks; note windows have no writer | `kg/SCHEMA.md` | Stream 4 |
| 7 | One course home: `kg_courses` vs `courses` (002) vs the app's `course` | 4.1, 3.1, 5.1 | Streams 3, 4, 5 |
| 8 | Difficulty scales: a 1–10 rank (KG) vs Elo (engine `Item`) | migration 004 vs `engine/types.py` | Stream 5 (map) |
| 9 | The Mechanical catalogue, and N01's degree-plan demo (DEMO-02) | SCP-01, students.md vs 4.1/5.1 | Streams 3 + 4 |
| 10 | Two goals in `kg/goals.json` vs four journeys | 4.1 vs Appendix A, D012 | Stream 4 + product lead |
| 11 | The engine imports `app` (`check`) | 5.1 | Stream 5 |
| 12 | Where Board answers are checked (Q10) | 4B §11, T008 | Tech lead + product lead |
| 13 | T006 still names AGE | T006 vs D013 | tech-1 |
| 14 | Struggle rule: 2 fails in the last 3 vs STR-03 (three right in a row within ten) | `engine/cards.py` vs `docs/product/systems.md` | Stream 5 (EXP A6) |
| 15 | A scene's ask has no leaf map, so Board evidence can't reach the engine | `frontend/src/scenes/types.ts` vs `engine/types.py` | Tech lead + product lead (T008) |

---

## 14. Build order to slice 1 (17 Nov, "one card, proven")

Each step starts with its failing check. Owners are streams. Everything is scoped to **`recursion`** first.

| # | Step | Failing check first | Stream |
|---|---|---|---|
| 1 | One card list and id spelling (§9); D010 to `main` | Every card id in `stock.ts`, `cards.yaml` and the card map exists in `kg/cards.json` | 5 + 1 |
| 2 | 4A read API (§3.5): `leaves_of`, `prerequisites_of`, `questions_for`, `notes_for` | Seed-backed tests: `recursion` gives 5 leaves, 29 questions, 7 notes | 4 |
| 3 | One gateway (§5), with `FakeLLM` and the circuit breaker | Call-count test; model-down test; egress test | 6 |
| 4 | Tables `evidence`, `lesson_run`, `turn_trace`, `events` in Alembic | Migration test on a clean Postgres 16 + pgvector (no AGE) | 7 (+5, 6 for columns) |
| 5 | `record_evidence` interim (§4.3) | Riya's Recursion: two strong items, one unseen and alone → proven; a weak one never proves | 5 |
| 6 | `POST /lessons/start`, `/answer` on the stock scene, server-graded (Q10 decided first) | Same answer → same grade; no `claimed` or checklist in a payload | 6 |
| 7 | `POST /professor/turn`, rules only (port `professor.ts`) | Route set; model-down eval | 6 |
| 8 | Frontend swap for `recursion` | Frontend tests pass against the API | 1 |
