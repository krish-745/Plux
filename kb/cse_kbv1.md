# CSE KB V1: linking papers and notes to the skill graph

Owner: tech-3. Drafted 2026-11-11. Status: **proposed**, needs a yes from the tech lead (sections 3, 6 and 12).

This is the CSE slice of [`plan_kbv1.md`](plan_kbv1.md). It takes the teammate's question/notes plan and fits it to the decisions already made (D001 stack, D002 OCR and embeddings, D003 DB outside the 5 GB limit, D004 multi-level graph). Shared rules (trust labels, the review flow, phases 0–4) live in plan_kbv1 and are linked here, not copied.

## 0. Drift to resolve first

| # | Teammate's plan says | Existing decision says | This plan does |
| --- | --- | --- | --- |
| 1 | No database server; the app loads `out/graph.json` | D001/D003: Postgres + AGE + pgvector | Both. `kg/*.json` is the reviewed, editable source; `build.py` validates it and loads Postgres (graph in `kg_*` tables, multi-hop queries in recursive SQL, no AGE: I-403). `out/graph.json` + `out/index.json` are an export (plan_kbv1 §8.4) |
| 2 | Layout tool chosen by a spike (Marker/Docling) | D002: text layer → Chandra `fast` for notes/photos → local RapidOCR | Chandra is **already running on every CSE PDF and image**, so it is the de facto tool. The spike becomes a quality check on Chandra's output (§4 step ②) |
| 3 | Handwriting and photos go to a vision LLM | D002: exam papers stay local; Chandra data not shipped; retention terms unconfirmed | **Resolved by D006 (2026-11-11):** only scanned NOTES go to Chandra; exam papers, answer scripts and images of any other type stay on local OCR. `kb/tests/test_ocr_route.py` enforces it |
| 4 | Chandra cap | D002: `KB_CHANDRA_MAX_PAGES` = 2,500 (≈ $7.50); 713 already used | CSE needs ≈ 1,763 pages, so 713 + 1,763 ≈ 2,476. It may hit the cap if any non-CSE pages are in the run |
| 5 | "Mastery tracked on skills" | plan_kbv1 §7: the product lead hasn't agreed skills/ALUs as product concepts | The graph stores the `tests` weights a mastery model would need. How mastery is computed is the product lead's call, not this plan's |

## 1. Goal

Tie every CSE exam question and every piece of lecture notes to leaf skills in the knowledge graph, so that:

- a student's answers become evidence about specific skills;
- when a student is weak at a skill, the app can send them to the right notes and practice questions, with citations to the page;
- search over the CSE corpus (keyword + dense + RAPTOR + rerank) returns the best page for a question, labelled by trust.

## 2. Data in scope (full CSE programme, duplicates removed)

| | Files | Pages |
| --- | --- | --- |
| CS courses (papers, slides, notes, tutorials) | 107 | 1,241 |
| First-year common courses in the CSE programme (MA, PH, EE, CE, CH, ME, HS) | 58 | 787 |
| **Total** | **165** | **≈ 2,030** |
| ↳ PDF and image pages through Chandra | | ≈ 1,763 |
| ↳ of which have no text layer (scans) | | ≈ 864 |
| ↳ PowerPoint slides (read directly, no OCR) | | 265 |
| Textbooks (excluded, copyright) | 8 | 4,438 |

- Only about 10 of the 64 courses in the graph have past papers. CS2101 has the most.
- Not counted: loose files with no course code ("algo quiz 1.pdf"), old `.ppt`/`.zip`, 2 exact duplicates. The CS count includes a few non-CSE courses (CS2205, CS3105 belong to AI&DS) and pre-2018 codes, so the real CSE number is a little lower.

## 3. Knowledge graph schema

### 3.1 How it fits D004

```mermaid
flowchart TB
  subgraph Academic["Academic axis (official)"]
    PRG[Programme: B.Tech CSE] -->|INCLUDES| C1[Course: CS2101]
    C0[Course: CS1201] -->|PREREQUISITE_OF| C1
  end
  subgraph Concept["Concept axis (curated)"]
    T1[Topic / module] -->|PART_OF| C1
    S1[Skill: leaf] -->|PART_OF w| T1
    S2[Skill: leaf] -->|PART_OF w| T1
    S1 -->|REQUIRES w| S2
  end
  subgraph Instr["Instructional axis"]
    ST[Stem: shared setup] --> Q1[Question / sub-part<br/>answer + rubric inside]
    QG[Generated question]
  end
  subgraph Ev["Evidence axis (Postgres)"]
    N1[Note: one-screen chunk] --> CK[Retrieval chunks]
    SRC[Source: sha256 + neutral label]
    RN[RAPTOR summary node]
  end
  Q1 -->|TESTS w| S1
  Q1 -->|TESTS w| S2
  N1 -->|COVERS w, role| S1
  QG -->|DERIVED_FROM| N1
  QG -->|TESTS w| S1
  Q1 -->|FROM_SOURCE page| SRC
  N1 -->|FROM_SOURCE page| SRC
  RN -->|SUMMARISES| N1
  RN -.->|COVERS inferred| S1
```

The teammate's item names map onto D004 like this: `course`/`topic` = academic course + module (top-level topic), `skill` = MicroSkill, `question` = AssessmentQuestion, `note` = the parent chunk on the evidence axis (§5). ALUs and learning outcomes are left out until the product lead agrees to them.

### 3.2 Node types and their fields

| Node | What it is | Key fields | Stored in | Mastery? |
| --- | --- | --- | --- | --- |
| course | One syllabus course | `code`, `curriculum_version`, `credits` | `kg/cs/cse/courses/*.json` (exists) → `courses` | rolled up |
| topic | Node with children; top level = module | `id`, `name`, `parent` | same | rolled up |
| skill | Leaf: the smallest testable idea | `id`, `name`, `definition`, `aliases[]`, `canonical_id` (for duplicates) | same | **yes, only here** |
| stem | Shared setup for sub-parts ("Consider grammar G…") | `id`, `text`, `figures[]`, `source`, `page` | `kg/cs/cse/questions/<COURSE>.json` | no |
| question | One question or sub-part (PYQ, tutorial or generated) | `id`, `stem_id`, `number` ("3b"), `text`, `format` (mcq/short/long/numeric/proof/code), `options[]`, `marks`, `exam` (MSE/ESE/quiz/tutorial), `year`, `figures[]`, `answer{final, explanation, rubric_steps[{text, marks, skill}]}`, `answer_source` (official/llm), `parent_node_id` (derived) | same | no, evidence |
| note | One topic-sized chunk of notes or slides | `id` (sha + page + position), `kind` (definition/explanation/example/proof/algorithm), `text`, `pages`, `chunk_ids[]` | `kg/cs/cse/notes/<COURSE>.json` + `chunks` | no, teaches |
| source | One original file | `id` = sha256, `neutral_label` (e.g. `CS2101-ESE-2023`), `type`, `course`, `exam`, `year`, `pages` | `kg/sources.json` → `documents` | no |
| raptor_node | Summary of a group of notes (per course/module) | `id`, `level`, `text`, `model`, `prompt_version` | `raptor_nodes` (Postgres only, never in git) | no |

Rules on fields:

- Original filenames never leave `work/`; they hold instructors' names. Only `neutral_label` goes into `kg/`.
- `parent_node_id` is derived by `build.py`, never hand-written (rule in §12 Q5).
- Generated questions also carry `model`, `prompt_version` and `self_check` (pass/fail of the blind second answer).

### 3.3 Link types, weights and labels

| Link | From → To | Weight means | Starting weight | Build rule |
| --- | --- | --- | --- | --- |
| part_of | skill/topic → topic/course | importance within the parent | share of PYQ marks; equal split if no PYQs | tree has no cycles |
| requires | skill → skill | 1.0 = must know first, 0.3 = helps | 1.0 | same or earlier semester; enforced only if `reviewed`/`verified` |
| tests | question → leaf skill | share of the question on this skill | rubric marks, else equal split | 1–3 links, weights sum to 1, exactly one `primary` |
| covers | note → leaf skill | how much of the note teaches it | LLM estimate, then checked | 1+ links; `role` = introduces / explains / example / practice |
| derived_from | generated question → note | — | — | required for generated, forbidden for PYQs |
| from_source | question/note → source | — | — | required; carries `page` (or slide) and a short quote |
| summarises | raptor_node → note or raptor_node | — | — | Postgres only |
| covers (inferred) | raptor_node → skill | similarity | similarity score | always `inferred/proposed`; candidates for note links, never shown as fact |

Every link also carries the trust labels from plan_kbv1 §9.3: `layer` (academic/curated/inferred), `status` (proposed/reviewed/verified/contested/rejected), `method` (syllabus/manual/llm/fts/dense/raptor), `evidence` (source + page + quote) and `version`.

### 3.4 Rules `build.py` enforces

1. Questions and notes link only to leaf skills. A topic as a target fails the build.
2. No question → question and no note → topic links.
3. A generated question may only test skills its note covers.
4. `tests` weights per question sum to 1 (± 0.01); at most 3; one primary.
5. Every `from_source` points to an existing source, and the quote is found on the cited page.
6. Marks of all questions in a paper add up to the paper total, with no numbers skipped.
7. Only `approved` items reach `out/`; `proposed` items stay in the review queue.
8. Anonymity: no names, roll numbers or original filenames in any `kg/` field (`scripts/anonymity-check.sh`).
9. Every skill appears in `coverage.json` with its question and note counts, so gaps are visible.

### 3.5 Why this shape

- One question can test several skills; the weights split the credit.
- Every lookup the app needs is one step from a skill, through prebuilt index tables.
- Each kind of item has its own files, so teams don't edit each other's.
- It exports later as a hypergraph, RDF or CASE without a redesign.

## 4. Pipeline: OCR → clean → chunk → link → index

```mermaid
flowchart LR
  RAW[(Internal Scrapped Data<br/>read-only)] --> R1[① Register]
  R1 --> R2[② Chandra OCR<br/>+ quality gate]
  R2 --> R3[③ Clean + anonymise]
  R3 --> R4[④ Chunk<br/>papers / solutions / notes]
  R4 --> R5[⑤ Tag + generate<br/>LLM proposes]
  R5 --> REV[⑥ Review<br/>person approves]
  REV --> KG[(kg/*.json)]
  KG --> B[⑦ build.py<br/>checks + out/]
  B --> PG[(Postgres: chunks, FTS,<br/>pgvector, kg_* tables)]
  PG --> RAP[⑧ RAPTOR tree<br/>per course]
  RAP --> PG
  R2 -->|fails| NH[needs_human.json]
  R3 -->|fails| NH
  R4 -->|fails| NH
```

**① Register** (`pipeline/register.py`)

- Hash every file, drop duplicates (reuse `kb inventory` output where the file is already there).
- Classify: paper, solution, tutorial, notes/slides, book (excluded), other (excluded).
- Course from folder, filename or page header. Old 3-digit codes go through an old-to-new table a person fills in.
- Exam details: MSE/ESE/quiz, year.
- Neutral label for every file.
- Gate: every file has a type and a course, or it goes to `needs_human`.

**② OCR** (Chandra, already running)

- Ask the teammate to save Chandra's **structured output** (markdown/JSON with block types, LaTeX maths, tables, figure boxes), not only plain text. Question splitting and figure cropping need the blocks. If only plain text is saved, step ④ has to guess structure from the text.
- Keep page images and cropped figures in `work/02_ocr/<sha>/`.
- PowerPoint: read titles and text boxes directly; only embedded images go to OCR.
- Quality score per page: Chandra confidence if given, else a cheap check (dictionary-word rate, junk-character rate, empty-page flag). Pages under 0.7 go to a second pass (Chandra `accurate` or local RapidOCR), then `needs_human`.
- Cache by sha256 so a page is never processed twice.
- **Spike (replaces the layout-tool spike):** score Chandra on 5 hard files (two-column paper, scan, handwritten, maths-heavy, slides). Done when we have word accuracy and question-block accuracy per file type.

**③ Clean** (`pipeline/clean.py`)

- Fix reading order; remove headers, footers, page numbers, watermarks.
- Strip names, roll numbers and signatures (regex for roll-number shapes + the top-of-page name box on answer scripts).
- Keep instructions that matter ("answer any 4", "all parts compulsory").
- Normalise question markers (`Q3(b)`, `3.b`, `(ii)`), maths to LaTeX, code into fenced blocks.
- Gate: the anonymity check passes.

**④ Chunk** (`pipeline/chunk.py`), see §5 for the techniques

| Cutter | Input | Output |
| --- | --- | --- |
| Papers | exam, quiz, tutorial | stems + questions (number, marks, format, options, figures) |
| Solutions | solution files | answers matched to questions by number; rubric steps where marks are shown |
| Notes | slides, notes | notes (150–600 words, one `kind`) + child retrieval chunks |

Gate: marks add up to the paper total with no number skipped; every notes page belongs to exactly one note. No skill links yet.

**⑤ Tag and generate** (`pipeline/link.py`)

1. **Candidates before the LLM.** For each question/note, list the top 10 skills of its course from three cheap signals: FTS on skill names + aliases, dense similarity to the skill embedding, and the RAPTOR summary bridge (plan_kbv1 §10.2). The LLM then chooses from those 10 plus the full course skill list, never free text.
2. **Tag.** The LLM picks leaf skills and weights for each question, rubric step and note. Output is JSON validated against the course skill list; unknown IDs are rejected.
3. **Answers.** Official solutions first. For the rest, the LLM writes an answer marked `answer_source: llm`, and a person checks it.
4. **Generate.** Questions + answers from approved notes only. A second LLM call answers each one blind; mismatches are dropped. Near-duplicates (embedding cosine > 0.92 to an existing question) are dropped. Each records `prompt_version`.

All LLM calls go through the LiteLLM wrapper (PS §5) with caching; batch by course to stay inside the daily request budget.

**⑥ Review.** A person moves items from `proposed` to `approved` (CSV or admin page). Review load is §12 Q4.

**⑦ Build.** `build.py` checks §3.4 and writes `kg/cs/cse/out/`:

- `graph.json`: the full graph;
- `index.json`: skill → questions, skill → notes, skill → prerequisites, note → chunks;
- `questions.json`: the app format, `parent_node_id` derived;
- `coverage.json`: skills with no questions or no notes, and items that matched no skill (gaps in the skill graph).

It then loads Postgres: `kg_edges` + `edge_evidence` (plan_kbv1 §3), notes into `chunks`, and rebuilds the AGE view.

**⑧ Index.** Embed (§6), build FTS, build the RAPTOR tree per course (§7.2).

## 5. Chunking techniques

One chunking for everyone (plan_kbv1 §10.4): a `note` in `kg/` and a chunk in Postgres are the same cut, linked by stable ID.

| Technique | What it does | Applies to | Why |
| --- | --- | --- | --- |
| **Structure-aware cutting** | Cut at question numbers, slide titles and section headings from Chandra's blocks, never at a fixed token count | all | Fixed windows split a question from its marks or a proof from its statement |
| **Stem + sub-part** | A shared setup becomes a stem; each sub-part is a question that points to it | papers | Each sub-part is tagged and answered on its own, but retrieval shows the stem with it |
| **Parent–child (small-to-big)** | Child chunks of 100–250 tokens are embedded and searched; the parent note (150–600 words) is what the student sees | notes | Small vectors match precisely; the parent gives enough context to learn from |
| **Slide grouping** | Consecutive slides with the same title or the same skill set merge into one note; a title-only slide merges forward | slides | Single slides are too short to mean anything |
| **Atomic blocks** | Equations, code, tables, algorithms and figure + caption are never split across chunks | all | A half-algorithm is useless and confuses the embedder |
| **Note kind** | Each note is labelled definition / explanation / example / proof / algorithm | notes | Lets the app pick "show an example" vs "show the definition", and becomes `covers.role` |
| **Context header** | Prepend `course · module · skills · kind` to each chunk before embedding and FTS | all | Measured weak spot: dense recall@5 was 0.52 (I003). Short slide chunks have no context on their own (plan_kbv1 §8.1 #1) |
| **Contextual summary line** *(optional, pilot)* | An LLM writes one sentence on where the chunk sits in its deck, added to the header | notes | Helps garbled OCR chunks; costs one LLM call per chunk, so pilot on CS2101 first |
| **Cross-deck dedup** | Notes with the same skills and cosine > 0.92 link as RELATED_TO; retrieval keeps the one with better evidence | notes | Several instructors' decks repeat the same material |

## 6. What to embed (and what not to)

| Item | Text that gets embedded | Used for |
| --- | --- | --- |
| Child chunk | context header + chunk text | main dense search |
| Note (parent) | not embedded; reached through its children | display, citation |
| Question | stem + question text + options (no answer) | "find similar questions", practice retrieval, dedup of generated questions |
| Skill | name + definition + aliases + parent topic name | mapping a student query to skills; tagging candidates (§4 ⑤) |
| RAPTOR summary | summary text | broad queries; linking bridge |
| "Questions this chunk answers" *(pilot)* | 2–3 LLM-written student-style questions per note | a second way into the same note (plan_kbv1 §8.1 #6) |

Not embedded: answers and rubrics (they would leak into practice retrieval), sources and their metadata, stems on their own, anything in `needs_human`.

Model: `all-MiniLM-L6-v2` is the D002 default, served behind LiteLLM. A BGE/E5/GTE-class model is the candidate if it beats MiniLM on the 5a gold set (plan_kbv1 §8.1 #3). Store the model name per vector, and re-embed when the header format or the model changes.

## 7. Retrieval: keyword, dense, RAPTOR, rerank

### 7.1 Query flow

```mermaid
flowchart LR
  Q[Student query] --> G1[Graph: map to skills + course<br/>classify intent]
  G1 --> KW[Keyword FTS<br/>+ alias expansion]
  G1 --> DN[Dense on child chunks<br/>filtered by course/skill]
  G1 --> RT[RAPTOR collapsed tree<br/>broad queries]
  G1 --> GX[Graph walk<br/>prereq / path queries]
  KW --> RRF[RRF merge]
  DN --> RRF
  RT -->|expand to leaf chunks| RRF
  RRF --> RR[Cross-encoder rerank<br/>top 30 → top 8]
  RR --> DD[Dedup + parent expansion]
  DD --> G2[Graph again: skill, prereqs,<br/>PYQs, trust labels]
  GX --> G2
  G2 --> OUT[Cited pages + skill + practice]
```

### 7.2 How RAPTOR helps

RAPTOR builds a summary tree per course: notes are clustered by embedding, each cluster is summarised by the LLM, and the summaries are clustered and summarised again (2–3 levels). Summary nodes live only in Postgres, are never cited, and always expand to their leaf notes.

- **Keyword search.** OCR text is often noisy ("grarnmar"), and slides use shorthand. The summaries are written in clean, full vocabulary that matches skill names and student wording, so an FTS hit on a summary reaches leaf notes whose own text would never match. The summary inherits the keywords of all its children.
- **Dense search.** A summary vector averages out the noise of a dozen short slides, so broad queries ("what is in the parsing module?") land on one strong node instead of many weak ones. Collapsed-tree search ranks leaves and summaries together and lets the query pick its own level.
- **Linking.** Summaries match skill names better than raw slides, so a summary → skill match proposes `covers` links for all its leaf notes (as `inferred/proposed`). This is untested; the CS2101 experiment in §10 measures it.
- **Cost.** About one LLM call per 5–10 notes per level. CS2101 + CS1201 first; keep it only if broad-query recall rises by 0.1 or more on 5a (plan_kbv1 phase 7b).

### 7.3 Making keyword search better

- Postgres FTS with two configs: `english` for prose, `simple` for code identifiers, LaTeX tokens and course codes (stemming breaks `malloc`, `O(n log n)`).
- A synonym list built from skill `aliases` ("DFA" ↔ "deterministic finite automaton", "BST" ↔ "binary search tree").
- Query expansion through the graph: add the matched skill's name, aliases and parent topic (plan_kbv1 §8.1 #4).

### 7.4 Making dense search better

In order of cost (plan_kbv1 §8.1): context headers → structure-aware chunks → filter by course/skill before search → stronger model → multiple vectors per note → HyDE only if the rest isn't enough. Each one is kept only if dense recall@5 rises on 5a.

### 7.5 Reranking to get the final answer

1. RRF merges keyword, dense and RAPTOR (leaf-expanded) lists into the top 30.
2. A small CPU cross-encoder (MiniLM / BGE-reranker class) rescores the 30 against the query. It must fit the image limit and make no network calls; otherwise it runs through the provider via LiteLLM (plan_kbv1 §8.2).
3. Light graph boost after the rerank: + for notes that `covers` a matched skill with `status = reviewed`, + for a matching `kind` (an example for "show me an example").
4. Remove near-duplicates and expand children to their parent note.
5. Return the top 5–8 with page citations, the skill, trusted prerequisites and 2–3 practice questions.

Keep the reranker if MRR on 5a rises by 0.05 or more while p95 latency stays acceptable.

## 8. Where things live

```
Internal Scrapped Data/    raw, never modified, never committed
work/                      gitignored, rebuildable
  01_register/ 02_ocr/ 03_clean/ 04_chunks/ 05_proposals/
  needs_human.json
pipeline/                  register.py  ocr.py  clean.py  chunk.py  link.py
kg/                        committed, reviewed truth
  sources.json
  cse/courses/  cse/questions/  cse/notes/
  build.py  test_build.py  →  cse/out/ (graph.json, index.json, questions.json, coverage.json)
Postgres                   chunks + FTS + pgvector, kg_edges, edge_evidence, raptor_*, AGE view
```

Whether question, answer and notes **text** goes into git, or only IDs, is §12 Q2.

## 9. Tasks in order

| # | Task | Done when | Depends on |
| --- | --- | --- | --- |
| 1 | Schema and checks: new node types, weights, stems, answers, trust labels in `build.py` + `test_build.py`, with 3 hand-made CS2101 fixtures | build passes; a bad tag, a weight sum ≠ 1 and a topic target each fail it | — |
| 2 | Chandra quality check on 5 hard files; confirm structured output is saved | word and question-block accuracy recorded per file type | OCR run |
| 3 | Register all CSE files + old-to-new code table | manifest complete; unsure files listed | — |
| 4 | Gold set: 40 student-style CSE queries (plan_kbv1 5a), weighted to CS2101/CS1201 | file exists and a person reviewed it | — |
| 5 | Pipeline on CS2101: ~6 papers, solutions, slides | every question split, no numbers missing | 1, 2, 3 |
| 6 | Reference set: hand-tag 20 CS2101 questions; compare the AI tagger | agreement rate measured (target ≥ 0.7 on primary skill) | 5 |
| 7 | Answers: match official solutions; LLM answers for the rest, checked | every approved question has an answer | 5 |
| 8 | Notes for CS1201 and CS2101, chunked and tagged | `coverage.json` shows which skills have notes | 1, 2 |
| 9 | Index + retrieval on those two courses: headers, FTS configs, embeddings, rerank | recall@5 and MRR on the gold set recorded, before/after each change | 4, 8 |
| 10 | RAPTOR pilot on CS2101/CS1201 (linking + broad queries) | coverage gain and broad-query recall gain measured | 8, 9 |
| 11 | Generated questions from approved notes | self-check pass rate measured | 8 |
| 12 | Scale to the other ~9 courses with papers, then all notes (~1,760 pages) | `build.py` passes for the whole CSE programme | all above |

**First milestone:** tasks 1–6, CS2101 from start to finish.

## 10. Evals and bars

| What | Measure | Bar |
| --- | --- | --- |
| OCR | word accuracy per file type on the 5 hard files | handwriting and maths reported, not hidden in an average |
| Question split | numbers missing / marks mismatch per paper | 0 on approved papers |
| Tagging | agreement with the 20 hand tags (primary skill; weighted overlap) | ≥ 0.7 primary before scaling |
| Linking coverage | share of skills with ≥ 1 reviewed note; with ≥ 1 question | up from 40% (plan_kbv1 §10.3) |
| Link precision | 20-link spot check per method (fts, dense, raptor, llm) | logged per method |
| Retrieval | recall@5, MRR on the gold set: hybrid, + rerank, + RAPTOR | each addition kept only if it clears its bar in §7 |
| Generation | blind self-check pass rate; duplicate rate | measured; reviewer reject rate logged |
| Anonymity | `scripts/anonymity-check.sh` on `kg/` and `out/` | must pass |

## 11. Trade-offs

| Choice | Gain | Cost |
| --- | --- | --- |
| JSON source + Postgres index | Reviewable diffs in git; vectors, FTS and graph walks in one DB | Two representations, so `build.py` must load after every review batch |
| Chandra on everything | One tool, good layout and maths, already running | Exam scans with student names go to a third party (§12 Q1); near the D002 cap |
| Parent–child chunks | Precise search, readable results | Two ID levels to keep in sync |
| LLM picks from candidates, not free text | No invented skills; cheaper prompts | Missed skill if the candidate list is wrong, so the full course list is always included |
| RAPTOR per course | Cheap, clear lineage | Cross-course broad questions rely on the graph |
| Rerank on CPU | Better top results, no egress | Adds latency; model must fit the image |

## 12. Open decisions

For the tech lead unless marked.

1. **Chandra on exam papers.** D002 said exam papers stay local; Chandra is now running on all of them, including students' handwritten names. Options: allow it for the dev corpus (as D002 did for notes), redact the name/roll-number region before sending, or re-run PYQs on local OCR. Retention terms are still unconfirmed.
2. **Copyright and git.** Does question, answer and notes text go into git, or stay in `work/` + Postgres with only IDs in `kg/`?
3. **Build-time LLM calls** (tagging, answers, generation, RAPTOR summaries) through LiteLLM: confirm PS §5 allows them.
4. **Review load:** check every item, or a sample per batch (e.g. 100% of PYQ tags, 20% of note links)?
5. **`parent_node_id` rule:** the module holding most of the tested weight, or the primary skill's module? (Proposed: primary skill's module; simpler and stable.)
6. **Embedding model and reranker** served through LiteLLM, and whether they fit the image (plan_kbv1 §10.5 Q3).
7. **Product lead:** are skills (and later ALUs) product concepts, and how is mastery computed from `tests` weights?

## 13. Risks

- **OCR quality** on handwriting and maths affects every stage after it. Task 2 has to pass before scaling.
- **Personal data:** student names on papers, instructor names in filenames. Clean stage + anonymity check must catch both; Chandra has already seen the raw pages.
- **Thin coverage:** most courses have no papers, so generated questions carry the load there, which makes the self-check and review critical.
- **Weights are guesses** until real student answers exist.
- **Query leakage:** no retrieval number counts until the hand-written gold set exists (plan_kbv1 §7).
- **Machine limits:** one heavy job at a time; reboot before long runs (plan_kbv1 §7).

This is design only. Nothing in §4–§7 is built yet, and the page counts leave out loose files without course codes and old `.ppt`/`.zip` files.
