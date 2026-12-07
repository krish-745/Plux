# Knowledge base schema

**Plux** · Team IIT_5709 · Inter IIT Tech Meet 15.0 · Data and knowledge base

**Abstract.** The knowledge base is one PostgreSQL database that holds a course catalogue, a skill graph, study notes, a question bank and open resources for four programmes (CSE, AI and Data Science, Mechanical, Economics) and eight goals: five in the CS graph (software engineer, AI engineer, GATE CS, quant, MS) and one each in the founder, design and civil-services graphs. The schema is built around three questions the planner asks: what does this course require, who may take it, and which skills does it cover. Prerequisites and skill coverage are graph edges, and sections 4 to 6 answer each with SQL and a worked example. Eligibility rules are seed files, one row per rule, with the clause they come from.

> **What this means for Plux**
>
> 1. **Prerequisites are queries.** One recursive SQL query over one edge table returns every skill a student must know first, across courses (section 4).
> 2. **Eligibility is checked against a cited rule.** Each rule row carries its clause, page, date and status, and a rule the institute has not published has no guessed value (section 5).
> 3. **Coverage is countable.** For every goal, the schema says how many needed skills have a question and how many have a note (section 6).

## 1. Design

The data has three levels. A **course** contains ordered **topics**, and a topic contains **skills**, the smallest unit that one short question can test. Skills can require other skills across course boundaries. Every item is one row in a node table (`kg_nodes`) and one row in the table for its kind. Relations are typed rows in one edge table (`kg_edges`).

```mermaid
flowchart LR
    C["kg_courses<br/>course"] -- part_of --- T["kg_topics<br/>topic"]
    T -- part_of --- S["kg_skills<br/>skill (leaf)"]
    S -- requires --> S2["kg_skills<br/>earlier skill"]
    G["kg_goals<br/>goal"] -- "needs (w)" --> S
    N["kg_notes<br/>note"] -- "covers (w)" --> S
    Q["kg_questions<br/>question"] -- "tests (w)" --> S
    A["kg_answers<br/>key, solution"] --- Q
    D["documents<br/>sha256, licence"] --- N
    D --- Q
    P["kg_programme_slots<br/>elective slots"] --- C
    R["rule files<br/>eligibility, minors, online credit"] -.-> C
```

**Figure 1.** Courses, topics and skills form the tree. Notes, questions and goals attach to skills through weighted edges. Every note names its source document, which carries the file hash. Past-paper, tutorial and assignment questions do too; generated and note-derived questions do not. Rules are files, drawn dashed.

## 2. Graph model

### Graphs

One PostgreSQL database holds seven graphs as labelled slices: `cs`, `me`, `econ`, `founder`, `design`, `upsc` and `common` (the shared first year and open-elective pool). `kg_nodes.graph` holds the label, and the table under `kg_nodes` in section 3 says what each graph contains.

An edge joins nodes of its own graph or of `common`. Edges in `founder`, `design` and `upsc` stay inside their own graph.

### Node types

| Kind | Table | Key properties |
| --- | --- | --- |
| `course` | `kg_courses` | Name, course code or external collection identifier, programme membership, credits, offering and source |
| `area` | `kg_topics` | Named root for an external skill hierarchy |
| `topic` | `kg_topics` | Named group of skills under a course or area |
| `skill` | `kg_skills` | Leaf concept, aliases, defining course or area, syllabus or inferred source |
| `goal` | `kg_goals` | Named learning or career objective |
| `question` | `kg_questions` | Assessment prompt, source, format, difficulty and trust |
| `stem` | `kg_questions` | Shared passage referenced by `kg_questions.stem_id` |
| `note` | `kg_notes` | Learning text with a source document and page numbers |
| `resource` | `kg_resources` | Learning item with role, ordering and source or licence metadata |

### Edge types

| Type | From kind | To kind | Weight | Meaning |
| --- | --- | --- | --- | --- |
| `part_of` | `skill` | `topic` | Yes | Skill's share of the topic. The loader uses its share of credited past-paper marks or assigns equal shares when there are no marks. |
| `part_of` | `topic` | `course`, `area` | NULL | Structural parent of the topic |
| `part_of` | `resource` | `course` | NULL | Collection that contains the resource |
| `requires` | `skill` | `skill`, or `topic` (4 edges) | NULL | Prerequisite of the source skill |
| `needs` | `goal` | `skill` | Yes | Importance to the goal. Standard ratings are 1.0 core, 0.7 important, 0.4 background and 0.2 marginal. |
| `tests` | `question` | `skill` | Yes | Share of the question that assesses the skill |
| `covers` | `note`, `resource` | `skill` | Yes | Share of the material that addresses the skill |
| `derived_from` | `question` | `note` | NULL | Source note for a question with `source = 'derived'` |
| `same_as` | `skill` | `skill` | NULL | Duplicate skill points to its canonical skill |

### Constraints

The schema refuses data that would make a plan wrong. **Database** means PostgreSQL rejects the row. **Build** means the graph build fails. **Loader** means the seed load fails.

| Area | Rule | Checked by | What it protects |
| --- | --- | --- | --- |
| Prerequisites | A skill cannot require a skill taught in a later semester. | Build | A plan that asks for something before it is taught |
| Prerequisites | A skill cannot require a skill from an elective unless the course refers to that elective itself. Otherwise it must require a core skill. | Build | A chain that breaks for a student who skipped an elective |
| Prerequisites | A prerequisite on a topic expands to every skill in that topic. Any `requires` cycle is found by repeatedly removing skills with no unmet prerequisite, and the build fails if some are left. | Build | A chain with no end, or a gap hidden inside a topic |
| Mastery | Questions, notes and goals attach to leaf skills only. A question with no skill is rejected. | Build | Mastery recorded against a topic instead of a testable skill |
| Weights | Every link weight is in (0, 1]. The skills one question tests add up to 1. The skills one note or resource covers add up to 1 or less. | Build | A question or note counted for more than it is worth |
| Duplicates | A duplicate skill points to one main skill. A skill belongs to one group only, and the main skill points nowhere. | Build | Two skills for one concept splitting a student's evidence |
| Graph isolation | An edge joins nodes of its own graph or of `common`. In `founder`, `design` and `upsc` both ends stay in the graph. The trigger fills `kg_edges.graph` from the ends, so it is never typed by hand. | Database | A founder skill leaking into a CS plan |
| Review | A tag or link is `proposed` until a named reviewer approves it. An approval with no reviewer is rejected. | Build | Unchecked tags passing as checked |
| Question quality | A question is `machine-checked` only if its answer key passed the shape check and was either computed by code or agreed by two independent solvers. Where both solvers disagree with the key, the question is quarantined and never served. | Release gates | A wrong answer key marking a correct student wrong |
| Question quality | `difficulty` is 1 to 10, ranked against the whole bank. `raw_difficulty` is 4 to 16, the sum of four criteria scored 1 to 4. A shared passage has no source, difficulty or parent. | Database | Difficulty that means different things in different places |
| Sources | A source file is stored once, keyed by its `sha256`. External passages must carry a 64-character hash, at least one skill and a status of `ship`, `ship_nc` or `internal`. | Database | A fact with no traceable source, or one we may not redistribute |
| Embeddings | A vector is keyed by model and dimension, with a hash of the text it was made from. | Database | A changed text keeping a stale vector, or two models mixed |
| Anonymity | The graph build fails if an original course code appears in the graph files or their names. Only aliases such as `CSX06` are allowed. | Build | The institute's identity in the seed |

## 3. Data dictionary

```mermaid
erDiagram
    kg_nodes ||..o{ kg_edges : source
    kg_nodes ||..o{ kg_edges : destination
    kg_nodes ||--o| kg_courses : course
    kg_nodes ||--o| kg_topics : topic_or_area
    kg_nodes ||--o| kg_skills : skill
    kg_nodes ||--o| kg_goals : goal
    kg_nodes ||--o| kg_questions : question_or_stem
    kg_nodes ||--o| kg_notes : note
    kg_nodes ||--o| kg_resources : resource
    kg_nodes o|..o{ kg_skills : defining_course
    kg_nodes ||--o| kg_node_summaries : summary
    kg_nodes ||--o{ kg_vectors : item
    kg_courses ||--o{ kg_programme_slots : eligible_course
    kg_questions o|..o{ kg_questions : shared_stem
    kg_questions ||--o| kg_answers : answer_key
    kg_questions ||--o| kg_answer_grading : grading
    kg_questions ||--o| kg_hints : hints
    kg_questions ||--o| kg_question_sources : source_record
    documents ||..o{ kg_question_sources : source_document
    documents ||..o{ kg_notes : source_document
    documents o|..o{ kg_resources : source_document
    kg_notes ||--o{ kg_note_parts : original_parts
    kg_note_parts ||--o{ kg_part_vectors : part
    bank_releases
    kg_external_passages
```

**Figure 2.** Foreign keys between tables.

PK = primary key. FK = foreign key. Null indicates whether PostgreSQL permits SQL NULL.

### `kg_nodes`

One row per graph item. Each seeded item has a matching row in its kind table.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `text` | No | PK; unique pairs `(id, kind)`, `(id, graph)` | Identifier across graphs. |
| `kind` | `text` | No | Check: node kinds below | Item kind. |
| `origin` | `text` | Yes | Check: `internal`, `external`, `upload` | Material origin. Skills and goals leave it empty in the seed. |
| `graph` | `text` | No | Check: graph values below; default `cs` | Graph that owns the item. |

| Graph | Coverage |
| --- | --- |
| `common` | First year and open-elective pool |
| `cs` | Computer Science and Engineering, Artificial Intelligence and Data Science, and five technical goals |
| `me` | Mechanical Engineering |
| `econ` | Economics |
| `design` | Designer goal |
| `founder` | Founder goal |
| `upsc` | Civil services goal |

| Node kind | Kind table |
| --- | --- |
| `course` | `kg_courses` |
| `topic`, `area` | `kg_topics` |
| `skill` | `kg_skills` |
| `goal` | `kg_goals` |
| `question`, `stem` | `kg_questions` |
| `note` | `kg_notes` |
| `resource` | `kg_resources` |

### `kg_edges`

One row per directed graph link.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | No | PK; default from `kg_edges_id_seq` (`bigserial`) | Link identifier. |
| `src` | `text` | No | FK to `kg_nodes(id)`, delete cascades; check `src <> dst`; unique `(src, dst, type)` | Source node. |
| `dst` | `text` | No | FK to `kg_nodes(id)`, delete cascades | Destination node. |
| `type` | `text` | No | Check: edge types below | Link predicate. |
| `w` | `real` | Yes | Check `w BETWEEN 0 AND 1` | Link weight, by type. |
| `graph` | `text` | No | Check: graph isolation below | Graph assigned to the edge. |
| `src_graph` | `text` | No | FK `(src, src_graph)` to `kg_nodes(id, graph)`, update and delete cascade | Source node's graph. |
| `dst_graph` | `text` | No | FK `(dst, dst_graph)` to `kg_nodes(id, graph)`, update and delete cascade | Destination node's graph. |

Edge types, weights and endpoint kinds are in section 2.

### `kg_courses`

One row per academic course or external course, book or page.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `text` | No | PK; FK `(id, kind)` to `kg_nodes(id, kind)`, delete cascades | Course node. |
| `kind` | `text` | No | Check and default `course` | Node kind. |
| `name` | `text` | No | — | Course title. |
| `course_code` | `text` | No | — | Course code alias, for example `CSX06`. |
| `programmes` | `text[]` | No | Default `{}` | Associated programme identifiers. |
| `semester` | `integer` | Yes | — | Semester in the curriculum. |
| `course_type` | `text` | No | Check: `Core`, `DE`, `IDE`, `External` | Core, departmental elective, interdisciplinary or open elective, or external. |
| `credits` | `numeric` | Yes | — | Course credits. |
| `has_lab` | `boolean` | No | Default `false` | Practical component in L-T-P-C. |
| `url` | `text` | Yes | — | External course or source URL. |
| `licence` | `text` | Yes | — | External source licence. |
| `ltpc` | `text` | Yes | — | Lecture, tutorial, practical and credit values, e.g. `3-0-3-4.5`. |
| `summer` | `boolean` | No | Default `false` | Summer offering. |
| `mode` | `text` | Yes | — | Delivery mode, e.g. `offline` or `blended`. |
| `semester_offered` | `text` | Yes | Check: NULL, `odd`, `even`, `both` | Offering parity. |
| `source_locator` | `text` | Yes | — | Locator for the course facts. |
| `as_of` | `text` | Yes | — | Date attached to the course facts. |
| `verified_by` | `text` | Yes | — | Review attribution or `proposed`. |

### `kg_topics`

One row per syllabus topic or external area.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `text` | No | PK; FK `(id, kind)` to `kg_nodes(id, kind)`, delete cascades | Topic or area node. |
| `kind` | `text` | No | Check: `topic`, `area`; default `topic` | Topic or grouping area. |
| `name` | `text` | No | — | Topic or area name. |

### `kg_skills`

One row per assessable leaf skill. A skill can roll up to several courses through `part_of`.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `text` | No | PK; FK `(id, kind)` to `kg_nodes(id, kind)`, delete cascades | Skill node. |
| `kind` | `text` | No | Check and default `skill` | Node kind. |
| `name` | `text` | No | — | Skill name. |
| `aliases` | `text[]` | No | Default `{}` | Alternative names and abbreviations. |
| `course_id` | `text` | Yes | FK to `kg_nodes(id)`, delete sets NULL | Node for the course or area where the skill is defined. |
| `source` | `text` | Yes | Check: `syllabus`, `inferred` | Whether the syllabus names the skill. |

### `kg_goals`

One row per learning goal. `needs` edges specify its skills.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `text` | No | PK; FK `(id, kind)` to `kg_nodes(id, kind)`, delete cascades | Goal node. |
| `kind` | `text` | No | Check and default `goal` | Node kind. |
| `name` | `text` | No | — | Goal name. |

### `kg_programme_slots`

One row per course allowed in a programme's elective slot. Each slot calls for one course.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `programme` | `text` | No | PK `(programme, slot, course_id)` | Degree programme identifier. |
| `slot` | `text` | No | PK member | Seed labels include `DE-I`–`DE-VI`, `HSS-I`–`HSS-II`, `IDE-I`–`IDE-III`. |
| `course_id` | `text` | No | PK member; FK to `kg_courses(id)`, delete cascades | Eligible course. |
| `graph` | `text` | No | — | Graph that owns the slot entry. |

### `kg_questions`

One row per question or shared passage. Difficulty ranks questions across the bank and can change when the bank changes.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `text` | No | PK; FK `(id, kind)` to `kg_nodes(id, kind)`, delete cascades | Question or stem node. |
| `kind` | `text` | No | Check: `question`, `stem` | A stem must have NULL `source`, `difficulty` and `stem_id`. A question must have a source. |
| `source` | `text` | Yes | Check: `pyq`, `tutorial`, `assignment`, `derived`, `generated`; NULL exactly for stems | Past paper, tutorial, assignment, note-derived or generated item. |
| `format` | `text` | Yes | Check: `mcq`, `msq`, `short`, `long`, `numeric`, `code`, `proof` | Response format. |
| `question_text` | `text` | Yes | — | Question or passage text. |
| `difficulty` | `integer` | Yes | Check `difficulty BETWEEN 1 AND 10`; NULL for stems | Comparative difficulty rank. |
| `stem_id` | `text` | Yes | FK to `kg_questions(id)`, delete cascades; NULL for stems | Shared passage for this question. |
| `trust` | `text` | No | Check: trust values below; default `proposed` | Verification tier. |
| `raw_difficulty` | `integer` | Yes | Check `raw_difficulty BETWEEN 4 AND 16` | Raw rating where available. |
| `needs_figure` | `boolean` | No | Default `false` | Whether the question needs a figure. |
| `bank_version` | `integer` | Yes | — | Version stamped on the item. |

| Trust | Meaning |
| --- | --- |
| `proposed` | Initial tier |
| `machine-checked` | Shape check plus a computed key or two agreeing blind solves |
| `person-checked` | Human review |
| `calibrated` | Calibration using learner responses |

### `kg_answers`

One optional answer row per question.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `question_id` | `text` | No | PK; FK to `kg_questions(id)`, delete cascades | Question with an answer key. |
| `options` | `text[]` | Yes | — | Choices for single- or multiple-select questions. |
| `answer` | `text` | No | — | Answer key. |
| `solution` | `text` | Yes | — | Worked solution. |

### `kg_answer_grading`

One optional row of grading parameters and checks per question.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `question_id` | `text` | No | PK; FK to `kg_questions(id)`, delete cascades | Graded question. |
| `tolerance` | `real` | Yes | — | Accepted absolute error for a numeric response. |
| `log_tolerance` | `real` | Yes | — | Accepted absolute error on the log10 scale. |
| `distractor_reasons` | `text[]` | Yes | — | Reasons aligned with answer choices. |
| `checked_by` | `text` | No | — | How the answer key was cross-checked. |
| `source` | `jsonb` | Yes | — | Estimation source, e.g. dataset, indicator, year, value and licence. |
| `signals` | `text[]` | Yes | — | Option-aligned prerequisite diagnoses. |

### `kg_hints`

One optional hint pair per question. The full solution is in `kg_answers.solution`.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `question_id` | `text` | No | PK; FK to `kg_questions(id)`, delete cascades | Question with hints. |
| `nudge` | `text` | No | — | First hint. |
| `step` | `text` | No | — | Worked step. |

### `kg_question_sources`

One optional source citation per past-paper, tutorial or assignment question.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `question_id` | `text` | No | PK; FK to `kg_questions(id)`, delete cascades | Cited question. |
| `document_id` | `uuid` | No | FK to `documents(id)` | Source file. |
| `exam` | `text` | Yes | — | Exam label. |
| `year` | `integer` | Yes | — | Source year. |
| `number` | `text` | Yes | — | Question number, including subparts. |
| `marks` | `numeric` | Yes | — | Marks for the question. |
| `paper_marks` | `numeric` | Yes | — | Marks for the paper. |

### `bank_releases`

One row per recorded question bank version.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `version` | `integer` | No | PK | Release number. |
| `sha` | `text` | Yes | — | Bank content fingerprint. |
| `manifest` | `jsonb` | Yes | — | Counts, quality checks and trust breakdown. |
| `loaded_at` | `timestamp with time zone` | No | Default `now()` | Time the release record was loaded. |

### `documents`

One row per source file, deduplicated by content hash.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `uuid` | No | PK; default `gen_random_uuid()` | Source file identifier. |
| `sha256` | `text` | No | Unique | Content hash. |
| `title` | `text` | Yes | — | Source label. |
| `doc_type` | `text` | Yes | — | Source document category. |
| `bucket` | `text` | No | — | Source collection. |
| `department` | `text` | Yes | — | Department label. |
| `course_code` | `text` | Yes | — | Course alias. |
| `course_raw` | `text` | Yes | — | Original label used in development ingestion. Omitted from the graph seed. |
| `exam_year` | `integer` | Yes | — | Exam year. |
| `semester` | `text` | Yes | — | Semester label. |
| `exam_kind` | `text` | Yes | — | Exam category. |
| `page_count` | `integer` | Yes | — | Page count. |
| `ingestion_status` | `text` | No | Default `loaded` | Ingestion state. |
| `dev_only` | `boolean` | No | Default `true` | Development-use flag. |
| `ship_candidate` | `boolean` | No | Default `false` | Candidate for distribution. |
| `dev_path` | `text` | Yes | — | Development locator. Omitted from the graph seed. |

### `kg_notes`

One row per note excerpt, with the source document and pages.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `text` | No | PK; FK `(id, kind)` to `kg_nodes(id, kind)`, delete cascades | Note node. |
| `kind` | `text` | No | Check and default `note` | Node kind. |
| `name` | `text` | No | — | Note title. |
| `document_id` | `uuid` | No | FK to `documents(id)` | Source document. |
| `pages` | `integer[]` | No | Default `{}` | Source pages. |
| `note_text` | `text` | Yes | — | Excerpt text. |
| `tsv` | `tsvector` | Yes | Generated always, stored | English full-text terms from title and note text. |

### `kg_note_parts`

One row per original piece of a note assembled from several pieces.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `note_id` | `text` | No | PK `(note_id, ord)`; FK to `kg_notes(id)`, delete cascades | Parent note. |
| `ord` | `integer` | No | PK member | Part order within the note. |
| `pages` | `integer[]` | No | — | Pages belonging to this part. |
| `part_text` | `text` | No | — | Text slice for page-level citation. |
| `tsv` | `tsvector` | Yes | Generated always, stored | English full-text terms from `part_text`. |

### `kg_resources`

One row per learning resource or external link.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `text` | No | PK; FK `(id, kind)` to `kg_nodes(id, kind)`, delete cascades | Resource node. |
| `kind` | `text` | No | Check and default `resource` | Node kind. |
| `name` | `text` | No | — | Resource title. |
| `role` | `text` | No | Check: `teach`, `practice`, `video`, `discussion`, `platform` | Intended use. |
| `ord` | `integer` | Yes | — | Position within the course. |
| `url` | `text` | Yes | — | Resource URL. |
| `licence` | `text` | Yes | — | Usage licence. |
| `document_id` | `uuid` | Yes | FK to `documents(id)` | Held source file, if present. |
| `solution_sha256` | `text` | Yes | — | Hash of the paired solution file. |
| `summary` | `text` | Yes | — | Summary or transcript text. |
| `duration_s` | `integer` | Yes | Check `duration_s > 0` | Video duration in seconds. |
| `tsv` | `tsvector` | Yes | Generated always, stored | English full-text terms from title and summary. |
| `nc` | `boolean` | Yes | — | Non-commercial restriction. |
| `attribution` | `text` | Yes | — | Credit required by the source licence. |

### `kg_external_passages`

One row per external text passage or internal figure metadata record.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `graph` | `text` | No | PK `(graph, id)` | Owner graph. |
| `id` | `text` | No | PK member | Passage or figure identifier within the graph. |
| `source_id` | `text` | No | — | Source identifier. |
| `source_sha256` | `text` | No | Check against `^[0-9a-f]{64}$` | Source content hash. |
| `skill_ids` | `text[]` | No | Check `cardinality(skill_ids) > 0` | Associated skill identifiers. |
| `provenance` | `text` | No | Check: contract below | `external` passage or `internal` figure. |
| `passage` | `jsonb` | No | Check: contract below | Text with source context, or figure metadata. |
| `tsv` | `tsvector` | Yes | Generated always, stored | English full-text terms weighted A for `text`, B for `section`, C for `source_title`. |

`kg_external_passages_contract` requires one of these two branches to evaluate to true.

| Provenance | Required JSON values |
| --- | --- |
| `external` | `kind = ext_chunk` and `status` in `ship`, `ship_nc`, `internal`. |
| `internal` | `kind = figure`, `status = internal`, `provenance = internal`; `id`, `graph`, `source_id`, `source_sha256` and `skill_ids` match the row; `reviewed` is a JSON boolean. |

### `kg_node_summaries`

One optional summary and its review state per graph node.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `text` | No | PK; FK to `kg_nodes(id)`, delete cascades | Summarised node. |
| `graph` | `text` | No | — | Summary's graph label. |
| `summary` | `text` | No | — | Summary text. |
| `status` | `text` | No | Check: `proposed`, `approved`; default `proposed` | Review state. |
| `from_note_ids` | `text[]` | No | Default `{}` | Notes used to write the summary. |
| `reviewed_by` | `text` | Yes | — | Reviewer attribution. |

### Embeddings and views

### `kg_vectors`

One embedding per search item and model. The item seed includes 30,330 precomputed vectors for `text-embedding-3-large@768`.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `model` | `text` | No | PK `(model, item_id)` | Model name and embedding dimension. |
| `item_id` | `text` | No | PK member; FK to `kg_nodes(id)`, delete cascades | Embedded node. |
| `text_sha` | `text` | No | — | Hash of the search text used for the vector. |
| `embedding` | `halfvec` | No | — | Half-precision vector with variable dimension. |

### `kg_part_vectors`

One embedding per note part and model for retrieval and citation.

| Column | Type | Null | Key/Constraint | Description |
| --- | --- | --- | --- | --- |
| `model` | `text` | No | PK `(model, note_id, ord)` | Model name and embedding dimension. |
| `note_id` | `text` | No | PK member; FK `(note_id, ord)` to `kg_note_parts(note_id, ord)`, delete cascades | Embedded part's parent note. |
| `ord` | `integer` | No | PK and FK member | Part order. |
| `text_sha` | `text` | No | — | Hash of the part text used for the vector. |
| `embedding` | `halfvec` | No | — | Half-precision vector with variable dimension. |

Four views support search and retrieval: `kg_search_rows`, `kg_node_courses`, `kg_skill_canonical` and `kg_skill_material`. They hold no data of their own.

## 4. Prerequisites

A prerequisite is a `requires` edge from a skill to the skill it needs. Skills are the smallest unit, so a prerequisite can be followed across course boundaries. A course-level prerequisite is derived from those edges, and where the institute publishes one it is also kept as a file row.

| Level | Stored in | Size | Used to |
| --- | --- | --- | --- |
| Skill | `kg_edges`, `type = 'requires'`, from `src` skill to `dst` skill | 3,830 edges | Find every skill to learn first; find what a student is still missing |
| Course (derived) | Follow the `requires` edges of a course's skills back to `kg_skills.course_id` | Computed | Say which earlier courses a course depends on |
| Course (published) | `seed_data/course_facts.json`, field `prerequisites`; `seed/rules/course_prereq.jsonl` | 217 courses; 431 rows | Check a registration against the institute's rule |

### 4.1 Every skill needed before a skill

One recursive query returns the whole chain, shortest first. The output is from the seed database. The columns are the skill id, its name and the number of steps from `master_theorem`.

```sql
WITH RECURSIVE pre(id, depth) AS (
  SELECT dst, 1 FROM kg_edges WHERE src = 'master_theorem' AND type = 'requires'
  UNION
  SELECT e.dst, pre.depth + 1 FROM pre JOIN kg_edges e ON e.src = pre.id AND e.type = 'requires')
SELECT p.id, k.name, min(p.depth) FROM pre p JOIN kg_skills k ON k.id = p.id GROUP BY 1, 2 ORDER BY 3, 1;
```

```
skill                 | name                                               | steps
----------------------+----------------------------------------------------+------
recursion_tree_method | Solving recurrences with a recursion tree          | 1
big_theta             | Big-Theta: tight bounds                            | 2
recurrence_from_code  | Writing the recurrence for a recursive algorithm   | 2
big_o                 | Big-O: upper bounds                                | 3
...                                                                      (15 skills in all)
```

### 4.2 What a student is still missing

Take the same chain and remove the skills the student has proven. Here the student has proven `recursion_tree_method`, `big_theta` and `big_o`.

```sql
WITH RECURSIVE pre(id) AS (
  SELECT dst FROM kg_edges WHERE src = 'master_theorem' AND type = 'requires'
  UNION
  SELECT e.dst FROM pre JOIN kg_edges e ON e.src = pre.id AND e.type = 'requires')
SELECT count(*) AS needed,
       count(*) FILTER (WHERE id NOT IN ('recursion_tree_method', 'big_theta', 'big_o')) AS still_missing
FROM pre;
```

```
needed | still_missing
15     | 12
```

These 12 skills are what a plan must teach before `master_theorem`. The proven skills are skipped.

### 4.3 Which courses a course requires

```sql
SELECT s2.course_id, count(DISTINCT s1.id) AS skills_that_need_it
FROM kg_skills s1
JOIN kg_edges e  ON e.src = s1.id AND e.type = 'requires'
JOIN kg_skills s2 ON s2.id = e.dst
WHERE s1.course_id = 'CSX06' AND s2.course_id <> s1.course_id
GROUP BY 1 ORDER BY 1;
```

```
course_id | skills_that_need_it
CSX02     | 3
CSX03     | 21
```

The Algorithm course (`CSX06`) depends on `CSX02` and `CSX03`. This is the same pair that `course_facts.json` lists, with `basis` set to "derived from skill prerequisites". `course_facts.json` has a prerequisite list for 125 of 217 courses, all derived this way, and `not published` for the other 92.

### 4.4 Rules that keep the chain sound

- A cycle in `requires` is rejected when the graph is built, and the query uses `UNION`, not `UNION ALL`, so a walk ends even if one slipped in.
- A skill is defined once, in the course that first teaches it. Later courses link to that node. `same_as` (51 edges) points a duplicate skill at its canonical one, so a chain never repeats a concept.
- The institute's own rule for registration is a separate gate. Rule `R008` says a student must pass all first-year courses before registering for third-year courses. It is stored as `year_gate` rows in `course_prereq.jsonl` (section 5).

**Takeaway.** One edge table gives the full chain, the gap for a student and the course-level dependency, with no separate graph database.

## 5. Eligibility

Eligibility rules are not graph nodes, so they are seed files, not tables. A rule is one clause with its own shape: a cap, a window, a tie-break, an exception, an applicability test. One table would need a column for every rule kind. A file keeps one self-describing row per rule, and each row can be traced to its clause and reviewed on its own.

### 5.1 What decides eligibility

| Decision | Data | Rows |
| --- | --- | --- |
| Credits in a semester | `rule.jsonl`: `credit_max_sem` (R001, 28), `credit_min_sem` (R002, 16, reported, not enforced) | 2 rules |
| Entry to a minor | `rule.jsonl`: `minor_cgpa` (R012, 7.5). `minor.jsonl`: `cgpa_min`, `credits_total`, `earliest_start_sem`, eligible and excluded programmes | 14 minors |
| Registering for a course | `course_prereq.jsonl`: `year_gate` (first-year courses before third-year courses, R008) and `background` rows | 431 rows |
| Elective slots | Table `kg_programme_slots` and `open_elective.jsonl`: `open_to`, `excluded_for`, `semester`, `credits` | 343 slot rows; 320 file rows |
| Online credit | `rule.jsonl`: `online_credit_cap` (R018, 8 credits) and five more `online_credit_*` kinds. `online_course.jsonl`, `online_match.jsonl` | 1,054 NPTEL courses; 216 matches |
| Offered this term | `kg_courses.semester_offered`; `course_facts.json` | 217 courses |

### 5.2 The rule record

`seed/rules/rule.jsonl`, one JSON object per line:

| Field | Meaning |
| --- | --- |
| `rule_id` | Identifier, for example `R001` |
| `kind` | Rule type, for example `credit_max_sem` |
| `value` | Number, text or list. The text `not published` when the institute gives no value |
| `unit` | Unit of `value`, for example `credits` |
| `applies_to` | Who the rule covers, for example `every B.Tech semester` |
| `condition` | Extra test, or NULL |
| `clause_ref` | Source document, clause and page |
| `status` | `published`, `team-confirmed` or `not published` |
| `as_of` | Date the clause was read |
| `verified_by` | Reviewer, or empty |

### 5.3 Worked checks

Each check reads one rule row and compares a number. A plan that fails a check is invalid, and the rule row is the citation.

| Student case | Rule row used | Logic | Result |
| --- | --- | --- | --- |
| Plans 30 credits in one semester | R001 `credit_max_sem`, value 28, "every B.Tech semester" | `30 > 28` | Rejected under R001 |
| CPI 7.2, applies for a minor in another department | R012 `minor_cgpa`, value 7.5, "applying for a minor in any other department" | `7.2 < 7.5` | Not eligible, short by 0.3 |
| Has 6 online credits, adds a 3-credit NPTEL course | R018 `online_credit_cap`, value 8, "whole programme" | `6 + 3 = 9 > 8` | Rejected under R018 |
| Has not passed all first-year courses, picks a third-year course | `course_prereq.jsonl` row with `kind = 'year_gate'`, `enforced = true`, citing R008 | `requires` not all passed | Rejected under R008 |

For elective slots the database answers directly. These are the courses a CSE student can take in slot `DE-I`:

```sql
SELECT c.course_code, c.name, c.credits
FROM kg_programme_slots s JOIN kg_courses c ON c.id = s.course_id
WHERE s.programme = 'cse' AND s.slot = 'DE-I' ORDER BY 1;
```

```
CSX29 | Object-Oriented Programming | 3
CSX30 | Agile Computing             | 3
CSX31 | Software Engineering        | 3
CSX32 | Bayesian Data Analysis      | 3
CSX33 | Data Mining                 | 3
CSX34 | Information Retrieval       | 3
```

`kg_programme_slots` holds 96 rows for `cse`, 93 for `aids`, 78 for `me` and 76 for `econ`, across slots `DE-I` to `DE-VI`, `HSS-I` to `HSS-II` and `IDE-I` to `IDE-III`.

### 5.4 What the schema does when a rule is missing

A rule the institute has not published keeps `status = 'not published'` and `value = 'not published'`. No value is guessed. For example, R014 (`minor_seats`) has no seat count, so seat limits are reported as unknown and never applied. Four rules are in this state: seats, application window, tie-break and overload treatment for minors.

**Takeaway.** Every eligibility decision cites a rule row with its clause, date and status. What the institute has not published stays marked as unpublished.

## 6. Skill coverage

A goal is a set of skills with weights. A skill is covered when a question tests it and a note or resource teaches it. Coverage is therefore a count over three edge types.

| Edge | From → to | Weight `w` | Size |
| --- | --- | --- | --- |
| `needs` | goal → skill | 1.0 core, 0.7 important, 0.4 useful background, 0.2 marginal | 1,840 edges |
| `tests` | question → skill | Share of the question on that skill | 19,733 edges |
| `covers` | note or resource → skill | Share of the item on that skill | 37,942 edges |

### 6.1 How much of a goal is covered

Follow `needs` from a goal to its skills, then ask which skills a question tests and which a note or resource covers.

```sql
SELECT g.id, count(*) AS needed,
  count(*) FILTER (WHERE EXISTS (SELECT 1 FROM kg_edges t WHERE t.dst = e.dst AND t.type = 'tests')) AS with_questions,
  count(*) FILTER (WHERE EXISTS (SELECT 1 FROM kg_edges c WHERE c.dst = e.dst AND c.type = 'covers')) AS with_material
FROM kg_goals g JOIN kg_edges e ON e.src = g.id AND e.type = 'needs' GROUP BY 1 ORDER BY 1;
```

Result, as of 2026-12-06:

| Goal | Name | Graph | Skills needed | With a question | With a note or resource |
| --- | --- | --- | ---: | ---: | ---: |
| `goal_software_engineer` | Software engineer | `cs` | 253 | 253 | 215 |
| `goal_ai_engineer` | AI engineer | `cs` | 316 | 316 | 266 |
| `goal_gate_cs` | GATE CS | `cs` | 738 | 738 | 631 |
| `goal_quant` | Quant | `cs` | 289 | 269 | 225 |
| `goal_ms` | MS (higher studies) | `cs` | 9 | 8 | 8 |
| `goal_founder` | Founder | `founder` | 72 | 69 | 66 |
| `goal_designer` | Designer | `design` | 83 | 79 | 82 |
| `goal_upsc` | UPSC civil services | `upsc` | 80 | 74 | 80 |

### 6.2 Which needed skills have no question

```sql
SELECT k.id, k.name
FROM kg_edges e JOIN kg_skills k ON k.id = e.dst
WHERE e.src = 'goal_quant' AND e.type = 'needs'
  AND NOT EXISTS (SELECT 1 FROM kg_edges t WHERE t.dst = e.dst AND t.type = 'tests')
ORDER BY 1;
```

This returns 20 rows for `goal_quant`, for example:

```
best_linear_predictor             | Best prediction and best linear prediction functions
data_transformation_normalization | Transformation: min-max, z-score and discretisation
forecast_evaluation               | Forecast evaluation and backtesting
```

### 6.3 Coverage weighted by importance

A missing core skill matters more than a missing marginal one. Weighting each skill by its `needs` weight gives the share of the goal that a question reaches:

```sql
SELECT round(100 * sum(e.w) FILTER (WHERE EXISTS
         (SELECT 1 FROM kg_edges t WHERE t.dst = e.dst AND t.type = 'tests'))::numeric / sum(e.w)::numeric, 1)
         AS pct_weight_with_question
FROM kg_edges e WHERE e.src = 'goal_quant' AND e.type = 'needs';
```

```
pct_weight_with_question
92.2
```

For `goal_quant`, 269 of 289 skills have a question (93.1%), and those skills hold 92.2% of the goal's weight.

**Takeaway.** For every goal the schema says which skills are needed, how important each is, and which have questions and notes. A gap is a query result, not a guess. `goal_ms` needs only nine skills, which is thin.
