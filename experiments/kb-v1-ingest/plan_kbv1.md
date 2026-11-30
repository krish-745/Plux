# KB V1 master plan

Owner: tech-3. Updated 2026-11-10.

This is the authoritative plan for the knowledge base. It revises `ops/tasks/T001-kb-v1.md`, which keeps the ground rules, the eval bars and the phase 0–4 checklists. Phases 5–8 here supersede T001's. Decisions: D001 (stack), D002 (OCR and embeddings), D003 (DB outside the 5 GB limit), D004 (multi-level graph).

## 1. Where we are (verified against the repo and DB on 2026-11-10)

| Area | State | Evidence |
| --- | --- | --- |
| Inventory | **Done.** 7,066 files → 5,389 unique; personal docs excluded | `kb inventory`, I001 |
| Database | **Done.** Postgres 16 + AGE 1.5 + pgvector in one image; migrations 001–003 | `kb/migrations`, `tests/test_age_pgvector.py` |
| Text-layer pages | **Done.** 46,025 pages from 5,191 PDFs, 0 errors | `document_pages` |
| OCR | **Partial, paused.** About 1,060 of about 20,600 scanned pages (Chandra 713 of 2,226; local 347 of about 18,400). Stopped when the machine ran out of RAM. Resumable | `KB_WORK_DIR/ocr`, D002 |
| Catalogue | **Done.** 100 courses from the catalogue (verified) | `courses` |
| Curricula | **Partial.** 13 B.Tech programmes; 200 rows verified by semester credit totals, 595 proposed; 361 curriculum-only courses proposed | `programme_courses` |
| Rules and official prerequisites | **Not started** | |
| Retrieval | **Baseline on a slice.** 276 docs / 9,903 pages / 13,211 chunks. Hybrid recall@10 0.96, recall@5 0.88; full-text recall@5 0.92; dense 0.52. Queries auto-seeded from page text, so the numbers are optimistic and **not full-corpus accuracy** | I003 |
| Skill graph | **Experiment only.** The teammate's CSE graph is validated. A 3-course multi-level graph is built in the isolated `exp_mlkg` (306 vertices, 512 edges, 0 cycles). Navigation, the trust split and ordering all work; lecture evidence covers only 40% of skills, and resources cover only 41% of sequence steps | `experiments/MULTILEVEL_KG_EXPERIMENT.md` |
| ALUs, question mapping, RAPTOR, exports | **Not started** | |

## 2. Architecture

### 2.1 Multi-level educational knowledge graph (D004)

There are four axes, not one ladder. Depth on the concept axis varies, and every edge carries `layer` and `status`.

```mermaid
flowchart TB
  subgraph Concept["Concept axis (curated; many-to-many)"]
    D1[Domain: Computing]
    D2[Domain: Mathematics]
    D3[Domain: Data Science]
    M1[MacroSkill: Algorithms]
    M2[MacroSkill: Probability & Statistics]
    T1[Topic: Divide and conquer]
    S1[MicroSkill: Master theorem]
    S2[MicroSkill: Recurrence relations]
    S3[MicroSkill: Bayes theorem]
    M1 -->|PART_OF| D1
    M2 -->|PART_OF| D2
    M2 -->|PART_OF| D3
    T1 -->|PART_OF| M1
    S1 -->|PART_OF| T1
    S2 -->|PART_OF| M1
    S2 -->|PART_OF| D2
    S3 -->|PART_OF| M2
    S1 -->|REQUIRES| S2
  end
  subgraph Academic["Academic axis (official)"]
    P[Programme: B.Tech CSE] -->|INCLUDES| C1[Course: CS2101]
    C0[Course: CS1201] -->|PREREQUISITE_OF| C1
    C1 -->|HAS_MODULE| MOD[Module: Analysis framework]
  end
  subgraph Instr["Instructional axis (curated)"]
    LO[LearningOutcome: Solve recurrences with the master theorem]
    A1[ALU: Worked example, merge sort recurrence]
    Q1[PYQ Q3, 2023 ESE]
  end
  subgraph Ev["Evidence axis (relational; graph holds IDs only)"]
    CH1[Chunk: slides p.14]
    CH2[Chunk: PYQ p.1]
  end
  MOD -->|COVERS| S1
  LO -->|STATES| S1
  A1 -->|TEACHES| S1
  Q1 -->|TESTS| S1
  A1 -->|EXTRACTED_FROM| CH1
  Q1 -->|EXTRACTED_FROM| CH2
  S1 -.->|SUPPORTED_BY inferred| CH1
```

- **Abstraction** follows PART_OF upward (micro → topic → macro → domain, possibly several parents).
- **Drill-down** goes downward, then out to ALUs, questions and evidence.
- Course and module are a separate, official hierarchy linked to concepts by COVERS.

### 2.2 Complete KB architecture (paper techniques marked)

```mermaid
flowchart LR
  RAW[(Raw files, read-only)] --> INV[Inventory + dedup]
  INV --> EXT[Text layer / OCR router]
  EXT --> PG[(Postgres: documents, pages, chunks + FTS)]
  PG --> EMB[Embeddings via LiteLLM -> pgvector]
  PG --> CAT[Catalogue / curricula / rules parsers]
  CAT --> REL[(Relational canonical tables + edge tables + edge_evidence)]
  SEED[Team skill graph seed] --> REV[Review queue]
  LLM[LLM proposals: skills, ALUs, question tags] --> REV
  REV --> REL
  REL --> AGE[(Apache AGE graph: IDs + typed edges)]
  PG --> RAP[RAPTOR trees per course/module<br/>paper: RAPTOR]
  RAP --> RS[(raptor_nodes + edges + leaf links)]
  RS -->|COVERS inferred| AGE
  AGE --> COM[Community report on inferred layer<br/>paper: GraphRAG, discovery only]
  Q[Student query] --> ROUTE{Router}
  ROUTE -->|concept / resource| HYB[Hybrid: FTS + dense + RRF]
  ROUTE -->|prereq / overlap / path| GX[Graph traversal + SQL<br/>paper: GraphRAG local search]
  ROUTE -->|module / broad| RT[RAPTOR collapsed-tree search]
  HYB --> MERGE[Evidence merge + citation check]
  GX --> MERGE
  RT -->|expand to leaf chunks| MERGE
  MERGE --> API[KB API: search_content, get_prerequisite_chain, ...]
```

### 2.3 Verification architecture

```mermaid
flowchart TB
  OFF[Official documents: curricula, ordinance, catalogue] --> PARSE[Deterministic parse + code checks<br/>credit totals, exact quote match]
  PARSE -->|pass| VER[layer=academic<br/>status=verified]
  PARSE -->|fail| PROP
  EXTR[LLM / FTS / teammate seed / similarity] --> PROP[status=proposed or unreviewed]
  PROP --> VAL[Validators: IDs exist, DAG has no cycles,<br/>quote found on cited page, semester order]
  VAL -->|fail| REJ[rejected]
  VAL -->|pass| HUMAN[Review queue: CSV / admin page]
  HUMAN -->|accept with quote| REVD[layer=curated<br/>status=reviewed]
  HUMAN -->|reject| REJ
  CONTRA[New conflicting evidence] --> CON[status=contested<br/>both evidence rows kept, not enforced]
  VER --> ANS[Authoritative answers + plan constraints]
  REVD --> ANS
  PROP --> SUG[Shown only as suggestions, never enforced]
```

### 2.4 Answers to the design questions

1. **Levels or communities?** Explicit levels on the concept axis (domain, macro, optional topics, micro), with variable depth. Communities only as a discovery report on the inferred layer, never as structure.
2. **Macro and micro across domains:** many-to-many PART_OF. A macro skill is cross-course (fixing the teammate graph's one-course macros), and a micro skill can roll up into several macros and domains.
3. **Verified vs inferred:** one graph, `layer` + `status` on every edge, evidence rows in a relational `edge_evidence` table, promotion only through review with a quote, `contested` for conflicts.
4. **Where RAPTOR attaches:** at the micro-skill level through COVERS edges from summary nodes. Answers always expand to source chunks for citations. ALUs come from spans, not from summaries.
5. **GraphRAG communities vs RAPTOR summaries:** keep RAPTOR for long-content summaries. Skip community summaries at first, because the macro-skill hierarchy already answers broad questions. Add them only if global queries fail.
6. **Relational vs graph:** records, facts, evidence, aggregation and review are relational. Multi-hop traversal (prerequisite chains, overlap, domain → page paths) uses AGE. DAG validation and ordering use NetworkX.
7. **What a few courses validate:** structure, traversal, evidence attachment rate, verification separation and sequence ordering. They can't validate learning quality or full-corpus retrieval.
8. **Fastest evidence:** Experiments A, C and D on 3 courses, with no LLM and no OCR (done, see the experiment file). B (RAPTOR) needs LLM summaries and hand-written queries.
9. **Unchanged:** the stack, phases 0–4, the LiteLLM wrapper, idempotent jobs, provenance and verified/proposed status, and the hybrid-first retrieval decision.
10. **Next:** see section 5.

## 3. Schema changes (additive only)

`004_graph.sql`:

- `domains(id, slug, name)`
- `macro_skills(id, slug, name, description)`
- `topics(id, slug, name)`
- `micro_skills(id, slug, name, measurable_definition, origin)`
- `skill_aliases(alias, micro_id, status)`
- `kg_edges(id, src_kind, src_id, rel, dst_kind, dst_id, layer, status, method, version, created_at, UNIQUE(src_kind, src_id, rel, dst_kind, dst_id))`
- `edge_evidence(edge_id, document_id, page, chunk_id, quote, evidence_quality, method, created_at)`
- `reviews` (exists) reused for promotion.

`005_instruction.sql`: `learning_outcomes`, `learning_units` (ALUs), `alu_spans(alu_id, chunk_id, start, end)`, `questions`. Their skill links live in `kg_edges`.

`006_raptor.sql`: `raptor_nodes(id, scope_kind, scope_id, level, text, model, prompt_version)`, `raptor_edges(parent, child)`, `raptor_leaf(node_id, chunk_id)`, plus an embedding column.

AGE graph `kb` is rebuilt from `kg_edges` by `kb graph build`. Vertices carry `id`, `kind`, `name`, `layer` and `status` only.

## 4. ALUs and chunks

- A chunk is a retrieval unit: a fixed-size, page-anchored span.
- An ALU is an instructional unit: one objective, one to three micro skills, a span of one or more chunks, assessable on its own once its prerequisites are met.
- **Boundary rule:**
  - A candidate starts at a slide or section heading.
  - It closes when the micro-skill set changes or it reaches about 15 minutes of reading.
  - It merges with its neighbour when it has no assessable objective.
- Overlapping ALUs (same skills and similar text across decks) are linked with RELATED_TO and deduplicated in sequencing by preferring the one with better evidence.

## 5. Phases

### Done or in progress

| # | Phase | Status | Result |
| --- | --- | --- | --- |
| 0 | Setup: Docker, Postgres + AGE + pgvector, LiteLLM wrapper, tests | ✅ Done | One image; migrations 001–003; tests pass |
| 1 | Inventory and dedup | ✅ Done | 7,066 files → 5,389 unique; 5,369 docs loaded |
| 2a | Text-layer extraction | ✅ Done | 46,025 pages, 0 errors |
| 2b | OCR (Chandra + local) | ⏸ Partial, paused | About 1,060 of about 20,600 scanned pages; stopped by RAM; resumable |
| 3a | Course catalogue | ✅ Done | 100 verified courses |
| 3b | Curricula | 🟡 Partial | 13 programmes; 200 rows verified, 595 proposed |
| 3c | Rules and official prerequisites | ⬜ Not started | Moved to 6b |
| 4 | Hybrid retrieval baseline (slice) | ✅ Done (slice only) | Hybrid recall@10 0.96 on 276 docs; optimistic queries |
| X1 | Multi-level KG design (D004) + validation of the teammate graph | ✅ Done | Experiment file |
| X2 | Experiments A, C, D (3 courses) | ✅ Done | Structure and trust split pass; evidence linking 40% (fails the bar) |
| X3 | Experiment B (RAPTOR) | ⬜ Not started | Becomes 7b |

### Remaining phases (revised)

| # | Phase | Done when | Depends on |
| --- | --- | --- | --- |
| 5a | **Hand-written gold set:** 40 paraphrased queries (concept, module, cross-course, prerequisite, resource, broad, no-answer), reviewed by a person | File exists and is reviewed | — |
| 5b | **Full-corpus index:** embed all chunks once RAM allows; rerun the eval at 10k, 25k and 46k pages | Eval curve recorded | RAM, 5a |
| 6a | **Graph schema + seed:** `004_graph.sql`; import the teammate graph as `curated/unreviewed`; add cross-course macro skills and domains | Tests: 0 cycles, 0 dangling, vertex counts = relational | Product lead's yes on concepts |
| 6b | **Official facts:** rules and course prerequisites from the ordinance and curricula, quote-checked | 100% of verified rules have exact quotes | — |
| 6c | **Evidence linking:** FTS + dense to attach SUPPORTED_BY / TESTED_BY; spot check of 30 | Precision logged | 6a |
| 7a | **ALUs and questions:** segment one course's slides into ALUs; segment PYQs; tag skills (LLM proposes, code checks) | 100+ reviewed questions | 6a, LLM budget |
| 7b | **RAPTOR pilot** on CS2101 / CS1201 slides; Experiment B | Keep only if broad-query recall rises by 0.1 or more | 5a |
| 8 | **Router + API + exports:** query router, `get_prerequisite_chain` etc., JSON exports, ship subset, report | Contract tests; anonymity check passes | All |
| — | **OCR completion** (background, one job at a time) | Coverage of 95% or more of non-BOOK scanned pages, or a documented gap | RAM |

## 6. Trade-offs

| Choice | Gain | Cost |
| --- | --- | --- |
| One graph with layers, not three graphs | Simple joins, one ID space, cross-layer paths | Every query must filter on `layer`/`status`, and a missed filter leaks suggestions as facts (mitigated with tests) |
| Explicit concept levels with variable depth | Matches real syllabi; abstraction queries are easy | A "level" is not uniform across courses, so roll-ups use paths, not level numbers |
| Seeding from the teammate graph | 2,000 nodes and 1,900 prerequisites now, already structurally clean | No page provenance; 20% inferred; course-bound macros. It stays unreviewed until checked |
| Relational truth + AGE view | No drift, deterministic rebuild | Two representations, so the rebuild step must run after every review batch |
| RAPTOR per course, not global | Cheap and bounded, with clear lineage | Cross-course broad questions rely on the graph, not the tree |
| Skipping GraphRAG community summaries | Saves LLM budget; nothing gets mistaken for an official grouping | Very broad "what is in this whole programme" questions get weaker answers until added |
| Hybrid-first retrieval | Strongest measured baseline | Dense quality is still unproven on paraphrased queries |
| Pausing OCR for experiments | Evidence quickly | Maths and handwritten notes stay thin, so the Mathematics domain is weakly evidenced |

## 7. Risks

- **RAM:** committed memory hit about 76 of 91 GB while visible processes used little. Reboot before long jobs, and run one heavy job at a time.
- **Concept sign-off:** the product lead hasn't yet agreed to skills and ALUs, and Phases 6a/7a are blocked on it.
- **Query leakage:** every earlier retrieval number came from queries derived from page text. Only 5a fixes this.
- **LLM budget:** about 1,000 requests a day on free tiers. 7a and 7b must batch and cache.

## 8. Proposed edits to this plan (2026-11-10, not yet applied above)

These come from the measured weak spots and the review of the teammate's KG schema. Each one becomes a phase or a change above once the tech lead says yes.

### 8.1 Dense search is weak, so add phase 5c: dense improvements

**Evidence:** dense recall@5 was 0.52, against 0.92 for full-text, on the 276-doc slice (I003). The queries came from page text, which favours full-text, so phase 5a (student-style questions) has to come first to measure the real gap.

| # | Change | Why | Cost | Keep if |
| --- | --- | --- | --- | --- |
| 1 | Context header on each chunk before embedding (course · module · linked skills) | Short slide chunks have almost no meaning on their own | One re-embedding run, no LLM | Dense recall@5 +0.1 on 5a |
| 2 | Chunk at slide or section boundaries; strip repeated headers, footers and OCR junk | Mixed-topic chunks give muddy vectors | Re-chunk + re-embed | Same as above |
| 3 | Stronger embedding model served through LiteLLM (BGE / E5 / GTE class) | MiniLM is small and weak on maths and code | Re-embed; config only | Beats MiniLM on 5a |
| 4 | Query expansion through the graph (skill names, aliases, parent topic) | Matches student wording to course vocabulary | Graph lookup per query | Paraphrase recall rises |
| 5 | HyDE: search with a short LLM-written answer | Answers look more like slides than questions do | One LLM call per query | Only if 1–4 aren't enough |
| 6 | Multiple vectors: raw chunk + summary + "questions it answers" | Several ways in to the same page | LLM per chunk; pilot on one course | Measured gain on 5a |
| 7 | Filter before search by course, module or skill | Fewer wrong neighbours | Free once the graph exists | Precision@5 rises |
| 8 | Remove near-duplicates in the top k | Duplicate decks crowd the results | Cheap | Always on |

### 8.2 Add reranking (not in the plan until now)

- **Where:** after the hybrid RRF and before the evidence merge (section 2.2).
- **What:** a cross-encoder rescoring the top 20–30 results against the query.
- **Constraints (PS 5–6):** CPU only, inside the image limit, no extra network calls. Otherwise it goes through the provider via LiteLLM.
- **Bar:** keep it if MRR on 5a rises by 0.05 or more while p95 latency stays acceptable.

### 8.3 Fix evidence linking before RAPTOR

Experiment A/D results: lecture evidence reaches only 40% of skills, and only 41% of sequence steps have a resource. Phase 6c moves ahead of 7b. Full-text, dense and synonyms each propose `covers` links, all as `proposed`, followed by a 30-link spot check.

### 8.4 Align with the teammate's KG schema

The teammate's JSON (courses, topics, skills, questions, notes, sources) becomes the editable source, and `004_graph.sql` loads it. The changes we ask for:

1. `status` + `method` on every link. Only reviewed or verified `requires` links are enforced, and only reviewed `tests` links count toward mastery.
2. Page or slide locators (plus a question number and a short quote) on notes and questions, not just the file.
3. Answer key, type, marks, exam/year and parent question on questions. Generated questions carry the model, the prompt version and a checked answer.
4. Source ID = file sha256 (same as `documents`). Stable note IDs (sha + page + position), mapped to KB chunks.
5. A `role` on `covers` (introduces / explains / example / practice), and one primary skill on `tests` (at most 3 in total).
6. Written rule for topic mastery when `requires` points to a topic. Canonical skill IDs for duplicates.
7. An anonymity check in `build.py` for source metadata.
8. Later: domains and cross-course macro skills (D004). ALUs and outcomes wait for the product lead.

### 8.5 Revised order

5a → 6c (linking) → 5c + 8.2 (dense + rerank) → 6a/6b → 7b (RAPTOR) → 7a → 8.

## 9. KG labels and links (teammate schema + proposed additions)

### 9.1 Node types

| Type | What it is | Defined in | Proposed additions |
| --- | --- | --- | --- |
| course | One syllabus course | `kg/*/courses/*.json` (exists) | Map to `courses` (code + curriculum version) |
| topic | Node with children; top-level = module | same (exists) | — |
| skill | Leaf node; the only thing mastery is tracked on | same (exists) | Canonical ID for duplicates |
| question | A PYQ or derived question, or one sub-part | new: `kg/*/questions/<COURSE>.json` | answer, type, marks, exam/year, parent, page, number |
| note | A small notes chunk (slide or page section) | new: `kg/*/notes/<COURSE>.json` | page/slide, stable ID, KB chunk ID |
| source | One original file; metadata only | new: `kg/sources.json` | ID = sha256; anonymity check |
| domain *(later)* | Cross-course area (Computing, Mathematics) | D004 | Many-to-many with topics |

### 9.2 Link types

| Link | From | To | Rule (`build.py`) | Proposed additions |
| --- | --- | --- | --- | --- |
| part_of | skill or topic | topic or course | exists | status, method |
| requires | skill | skill or topic | exists; same or earlier semester | status, method, source quote; enforced only when reviewed/verified |
| tests | question | leaf skill | 1 or more; a topic is rejected | primary flag, max 3, status, method |
| covers | note | leaf skill | 1 or more | role, status, method |
| derived_from | question | note | required for derived questions, forbidden for PYQs | generator model + prompt version |
| from_source | question or note | source | required; the source must exist | page/slide locator |
| in_domain *(later)* | topic or skill | domain | many-to-many | layer = curated |

### 9.3 Labels on every link (proposed)

| Field | Values | Meaning |
| --- | --- | --- |
| layer | academic / curated / inferred | Where it came from |
| status | proposed / reviewed / verified / contested / rejected | How far we trust it |
| method | syllabus / manual / llm / fts / dense / keyword | How it was made |
| evidence | source ID + page + quote | What backs it |
| version | build or prompt version | Lets us roll back and compare |

## 10. Insights and open discussion (2026-11-11)

These are lessons from the experiments and the team discussions so far. Each item is either a measured result (with its number) or marked as untested.

### 10.1 Build order and query flow

- **Building:** text and chunks → knowledge graph → skill-to-chunk links (full-text + dense + RAPTOR summaries) → embeddings with graph context headers → AGE view. The graph comes before the embeddings because the headers need it.
- **Answering:**
  1. Graph first: map the query to skills and courses, and classify its intent.
  2. In parallel: keyword search and dense search, filtered and expanded through the graph. Add RAPTOR summaries for broad queries; use graph traversal for prerequisite and path queries.
  3. Merge with RRF.
  4. Rerank and remove duplicates.
  5. Graph again: expand summaries to leaf chunks, and attach the skill, prerequisites (trusted links only), related PYQs and trust labels.
- **Output:** cited pages + skill context + prerequisite path + practice questions, with every item labelled by trust.

### 10.2 GraphRAG vs RAPTOR

- We keep GraphRAG's **local search pattern** (query → entities → neighbours → evidence).
- We skip its **community summaries** at first. They duplicate the curated topic hierarchy, cost many LLM calls, and could be mistaken for official groupings. Revisit only if whole-programme questions fail on 5a.
- We skip GraphRAG's **LLM entity extraction as the backbone**. The skill list comes from syllabi and the teammate's graph, which are reviewable. An LLM may propose new skills, as `proposed`.
- **RAPTOR has two jobs:**
  - Retrieval for broad queries.
  - A **bridge for linking**: summaries match skill names better than raw slides do, and their leaf chunks inherit candidate `covers` links. This is untested; it's the next experiment (CS2101: full-text vs +dense vs +RAPTOR coverage and a 20-link precision check).
- Summaries are never cited. Answers always expand to leaf pages.

### 10.3 What the measurements taught us

| Finding | Number | Implication |
| --- | --- | --- |
| Queries seeded from page text flatter full-text search | Full-text recall@5 0.92 vs dense 0.52 | No retrieval claim counts until 5a (student-style questions) |
| Evidence linking is the weak link, not structure | 40% of skills with a lecture page; 41% of path steps with a resource | Fix linking before RAPTOR retrieval or ALUs |
| Prerequisite chains pull in invented skills | 64% of the 3-course subset is `inferred`, vs 20% of the whole graph | Review `requires` before enforcing any of them |
| Variable-length graph walks are slow in AGE | 110–270 ms for chain queries vs 1–3 ms for one-hop | Precompute closures in SQL, or run chains in NetworkX |
| Trust labels work end to end | Credits came back verified/academic; prerequisite came back unreviewed and not enforced | Keep `layer`/`status` on every edge |
| CSE OCR need | 4,846 pages (4,128 slides, 665 PYQ pages; 94 done) out of about 20,630 overall | OCR the PYQs first (about $1.70); sample 50 slides before paying for the rest |

### 10.4 Things to keep true as the team scales up

- **A better model makes better guesses, not facts.** High-cost LLM and OCR output still enters as `inferred/proposed`, and promotion needs a review with a quote.
- **Keep one eval set across teams.** Internal and external data runs must report on the same 5a questions and bars, or the results can't be compared.
- **Embeddings go behind LiteLLM** (PS 5) so the model can be swapped by config. Re-embed whenever the header format or the model changes, and store the model name per vector.
- **The reranker must fit the brief:** CPU only, inside the image limit, no extra egress. Otherwise it runs through the provider.
- **One chunking for everyone.** The teammate's `note` items map to KB chunks by stable ID, so we never have two ways of cutting the same slides.
- **Anonymity:** source metadata (titles, paths) gets checked before anything ships.
- **Machine limits:** run one heavy job at a time, and reboot before long jobs (committed memory reached about 76 of 91 GB).

### 10.5 Open questions for the tech lead and the product lead

1. Written confirmation that the database is outside the 5 GB limit (D003).
2. Do skills, ALUs and learning outcomes become product concepts? Phases 6a and 7a depend on this.
3. Which embedding model and reranker are served through LiteLLM?
4. Who reviews the proposed links, and how many per week?
5. Pay for slide OCR, or treat image-heavy slides as low priority?
