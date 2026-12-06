# Course skill graph

Draft for the tech lead to review. It extends `data_requirements.md` from two fixed levels (macro, micro) to a tree. Since 2026-11-17 the tree has exactly three levels (course, topic, skill); before that its depth varied by course.

## Model

```
Course ─part_of─ Topic (macro, L2) ─part_of─ Skill (micro, leaf, L3)
Skill ─requires─ Skill        (prerequisite; may cross courses)
```

- **Course**: one per syllabus entry.
- **Topic**: any node with children. A course's top-level topics are its **macro skills** and its **modules**, in syllabus order.
- **Skill**: a node with no children. It is the smallest unit: questions test it and mastery is tracked on it. One skill should be checkable by one short question.
- **Three levels, no middle layer (tech-1, 2026-11-17).** A topic holds only skills, never another topic, directly or through a `ref`; `build.py` refuses it. Before this, 119 middle topics in cse, aids, common, IDE and me sat between an L2 and its skills. `work/cs/levels/flatten.py` dissolved them: their skills moved up into the L2 in syllabus order, a `ref` inside an L2 to a topic became refs to its skills, and a `requires` on a dissolved topic became its skills. No L2 went over 8, and no leaf id, L2 or course's skill set changed.
- **One node per concept.** A concept is defined once, in the course that first teaches it. A later course that covers it again adds a `ref` to that node instead of copying it. The node then rolls up into both courses (for example, CSX06's analysis framework reuses CSX03's asymptotic notations).
- **Provenance.** `source: "syllabus"` means the name comes from the syllabus text. `inferred` (the default) means we broke it down further. Inferred nodes need a human check.

## Source files: `kg/<folder>/courses/<COURSE_ID>.json`

One file per course, nested so it reads like the syllabus. `<folder>` is `common` (the first year and IKS, which every B.Tech takes), `ide` (the HSS electives and every department's IDEs, which any B.Tech may pick), `cse`, `aids` or `me`. `common` and `ide` live once, in `kg/common/`, and both the cs and me graphs read them (2026-11-15). The pool includes the IDEs a department offers to the others, such as CSX17, CSX24 and CSX47 from CSE. HSS electives and IDEs are stubs (`"topics": []`) until someone writes their syllabus; `program.json` lists them under `electives` as `HSS-I`, `HSS-II`, `IDE-I`, `IDE-II` and `IDE-III`, leaving out the programme's own department's IDEs. Example:

```json
{
  "course_id": "CSX06", "course_name": "Algorithm", "course_type": "Core",
  "semester": 3, "ltpc": "3-0-3-4.5", "credits": 4.5,
  "topics": [
    {"id": "analysis_framework", "name": "Analysis framework", "source": "syllabus", "children": [
      {"ref": "asymptotic_notations"},
      {"id": "master_theorem", "name": "Master Theorem and its three cases",
       "source": "syllabus", "requires": ["recursion_tree_method"]}
    ]}
  ]
}
```

| Field | Rule |
| --- | --- |
| `id` | Lowercase snake_case, unique across all courses. Never rename one that questions already use. |
| `children` | Present means topic; absent means leaf skill. |
| `ref` | Reuses a node defined anywhere, with its whole subtree. It must not point to its own ancestor. |
| `requires` | Leaf skills only. It may name a leaf or a topic; a topic means all of its leaves. The target must be taught in the same or an earlier semester. A skill from an elective counts only if it is in the same course or brought in with a `ref`, because a student may skip any elective. |
| `course_type` | `Core`, `DE` (department elective) or `IDE` (interdisciplinary elective; HSS electives too, told apart only by their `program.json` group). |

## Generated files: `python kg/build.py --graph cs` → `kg/cs/<programme>/out/` (for example `kg/cs/cse/out/`)

Validates everything above and fails with a list of every problem.

- `ontology.json`: the macro → micro map from `data_requirements.md` §1. Each top-level topic maps to all leaf skills under it.
- `modules.json`: the module nodes from §2, with the same fields. `teaches_micro` lists the module's leaves. `requires_micro` lists their prerequisites that the module doesn't teach itself, so it is derived and never hand-written. `sections` lists the leaves in syllabus order; with no middle layer it is one section with `heading` null. `levels.json` reads it.
- `levels.json`: the student's three levels, the same three levels as the stored tree. L1 is a course in programme order, L2 a top-level topic, L3 a leaf skill (micro-topic). Each L2 lists its L3s in syllabus order (`micro`, each with `home_course`: a micro-topic shared by `ref` is one node, proven once) and `sections` (one, with no heading, since 2026-11-17). Stub courses have `topics: []`. The build prints how many L2s hold 3 to 8 micro-topics, how many hold one and how many hold more than 8 (plan target: 90% inside, none at one). It fails when the L2 order of a course, derived from its micro-topics' `requires`, has a cycle. On 2026-11-15 the course files were reshaped to that bar (`kg/KG_SPLIT_PLAN.md` steps 2 and 4): sub-groups of oversized topics became topics, one- and two-item topics went into a neighbour as a heading, and soft or tool-named micro-topics were renamed. CSE has 390 L2s (94% inside, none at one or over 8) over 1,583 L3s; leaf ids did not change, except that four empty "applications" leaves were folded into a neighbour. New topics made by hand have `source: "inferred"`.
- `graph.json`: the full knowledge graph, with `courses`, `nodes` (`id`, `name`, `source`, `course_id`, `is_leaf`) and `edges` (`part_of`, `requires`). Load this into a graph database or a visualiser.
  Each programme view keeps a node's defining course when it is in the catalogue. Otherwise `course_id` and `levels.json`'s `home_course` use the lowest course ID in that catalogue that covers the node through `part_of`.

Differences from the sample in `data_requirements.md`:
- IDs have no `macro_` or `micro_` prefix, because whether a node is macro or micro now depends on its position in the tree.
- A macro skill belongs to one course, not to a cross-course area like `macro_algorithms`.

## Questions and notes layers

Questions and note chunks hang off leaf skills with weighted links. They never connect to topics or to each other. Mastery is tracked only on skills.

| File | Holds |
| --- | --- |
| `kg/<graph>/sources.json`, `kg/common/sources.json` | One row per original file (`kg/common` holds the rows of first-year and IDE files): `id` (`src_<sha12>`), `sha256`, `kind`, `course_id`, a neutral `label`, `pages`. No file names: the originals contain people's names. |
| `kg/<folder>/questions/<COURSE>.json` | `{"stems": [...], "questions": [...], "unmatched": [...]}` |
| `kg/<folder>/notes/<COURSE>.json` | A list of note chunks |

Question fields: `id`, `course_id`, `source_kind` (`pyq`, `tutorial`, `assignment`, `derived`), `from_source`, `exam`, `year`, `number`, `marks`, `paper_marks`, `format` (`mcq`, `msq`, `short`, `long`, `numeric`, `code`, `proof`), optional `stem` (shared setup in the same file), `derived_from` (a note id, only for `derived`), `tests` (`[{"skill", "w"}]`, leaf skills, weights sum to 1) and `review`.

**Generated questions and solutions (2026-11-12).** A `derived` question is model-written from one note (`derived_from` the note id) and is objective (`mcq`, `msq` or `numeric`; `build.py` rejects any other format). Its id is `<note id>_d1`, it shares the note's `from_source`, and it `tests` what the note covers, scaled to sum to 1. PYQs are never rewritten or converted: each gets a worked solution as asked. Options, answer keys and solutions are text, so they live in `work/06_text/answers.json` (`{id: {options, answer, solution, written_by}}`, or a question whose text lacks a figure or data, which the model flags `unsolvable`, is dropped from the graph by `link.py` (one hand-fixed question is kept, `MANUAL_SOLVED` in `pipeline/scrub_text.py`), and a note with nothing testable adds no question and no entry), never in `kg/`. The flow is `uv run pipeline/prep_gen.py [COURSE...]`, then a Haiku subagent per batch following `pipeline/GENERATE.md`, then `pipeline/check_gen.py <in> <out>` (the independent checker), then `link.py` (which reads `work/08_gen/out/`). Everything is `review.status: proposed` with `written_by`. No person has checked Haiku's answer keys.

Note fields: `id` (`n_<course>_<source sha6>_<first 8 hex of the chunk text's sha256>`, so re-chunking keeps ids stable), `course_id`, `from_source`, `title`, `pages`, `covers` (`[{"skill", "w"}]`, leaf skills, weights sum to at most 1) and `review`.

`review.status` is `proposed` (tagged by a model, unchecked) or `approved` (`review.by` must be a handle from `team.yaml`). On notes, `review.tagged_from` is `full_text` (the tagger read the whole chunk) or `title` (first pass, from the title and opening words only: trust it less). `unmatched` holds questions no skill fits, with a `missing` description: they are gaps in the skill graph, not errors.

The question and note text is not in `kg/`. `pipeline/link.py` writes it to `work/06_text/` (gitignored) until the team decides whether exam and notes text may go into git.

These files are generated by the pipeline in `pipeline/` (register and OCR, clean, chunk, tag, link). Run `uv run pipeline/link.py` after re-tagging; it rewrites them. It writes every course file first, then removes only course files left with no items, and only under its own output folder. It stops before writing anything if a branch would lose more than 5% of its questions or notes; pass `--allow-drop` when the drop is meant. Note tags live in two folders: `work/05_tag/out/` (full text) wins over `work/05_tag/out_v1/` (title pass) for the same chunk. `uv run pipeline/prep_tag.py` writes batches only for chunks with no full-text tag yet, and `uv run pipeline/check_tags.py <batch> <output>` checks a tagger's output.

**How note chunks are cut (current method, 2026-11-11).** `chunk.py` makes small rule chunks (slide headings, up to 600 words; a single page over 600 words is cut at its headings). A model then reads them and decides which neighbouring chunks form one topic, and tags each topic, in one call per batch of about 40 (`pipeline/GROUP_AND_TAG.md`; Haiku ran it for all CSE notes: 2,189 rule chunks became 1,340 topic groups). `check_groups.py` checks every batch independently, `apply_groups.py` merges the chunk files and writes the tag lines, then `link.py` and `build.py` run. The model returns chunk numbers and tags, never text, so no note text can be altered. Against Sonnet's earlier per-chunk tags on 1,923 identical chunks the top skill matched 90% of the time. A group covers at most 3 skills, so minor skills can disappear: 31 skills that had a note before have none now, 21 gained one. Six hand-written overrides (`tagged_by: claude-session-manual`) cover the CSX02 binary-search notes, because the model was not shown CSX03's skills for CSX02 notes. The earlier method (Sonnet tags on rule chunks, then `merge_chunks.py` joining neighbours with the same skills) is kept in `work/*_sonnet`.

Other scripts in `pipeline/`:

| Script | Use |
| --- | --- |
| `merge_chunks.py` | Earlier method, superseded by the semantic grouping above. After tagging: joins neighbouring chunks that got the same skill set, up to 600 words, and averages their weights. The joined chunk keeps the first pid and lists the others in `merged_pids`; its note id changes because the text hash does. Back up `work/04_chunks` and `work/05_tag/out` first |
| `audit_chunks.py` | Sizes, generic titles, tag status and same-skills-as-previous per chunk, written to `work/audit.json` |
| `scrub_work.py` | Applies `clean.py`'s email and roll-number rules to the live working copies after a rule changes, without re-chunking |
| `dedupe_notes.py` | Finds near-duplicate notes (the same slides in several decks). `link.py` calls it and drops the weaker copy (the shorter text; ties keep the smaller id), so the JSON never holds duplicates; run on its own it only writes `work/duplicates.json` |
| `GROUP_AND_TAG.md`, `check_groups.py`, `apply_groups.py` | Group and tag in one model call: the task for a subagent, an independent checker, and the step that merges the chunk files and writes the tag lines `link.py` reads |
| `compare_tags.py`, `compare_groups.py`, `gold_sample.py` | Checking: a model run against the first run's tags, Haiku's chunk groups against the merge rule, and a 30-item sheet for hand-checking |

**Course codes are aliases (2026-11-13).** `kg/` never holds the institute's course codes. Every course id, module id, item id, label and file name uses an invented alias: two letters, `X`, two digits (`CSX07`; the letters keep the department). `build.py` fails if a real-shaped code (capitals and three or four digits) appears anywhere in `kg/` outside `out/`. The table from real code to alias is `pipeline/course_aliases.json`. It is internal and never shipped, and it is never regenerated, because every id here and every pipeline output in `work/` depends on it; new codes are only appended. The pipeline keeps real codes, since the raw data uses them, and converts at the boundary with `pipeline/codes.py`: `to_alias()` wherever its data meets `kg/` (`link.py`, `prep_tag.py`, `prep_gen.py`, `ocr_datalab.py`), and `to_real()` only in the inventory tools that compare `kg/` with raw folder names. `pipeline/` and `kb/` still contain real codes. For a submission copy of the whole repo, run `uv run pipeline/codes.py <SUBMISSION_DIR>`: it rewrites that copy, drops the table and fails if a real code is left. To add a course, first add its real code to the table with the next free alias for its department, then name the course file and every id by the alias.

**Two graphs, one folder each (D014, 2026-11-13).** `kg/cs/` holds CSE and AI&DS (`cse/`, `aids/`) and `kg/me/` holds Mechanical. `kg/common/` (`common/`, `ide/`, `sources.json`) holds the first year and the IDE/HSS pool, read by both graphs: `build.py` and the pipeline read `kg/<graph>/` plus `kg/common/` (`paths.kg_glob`). Only the cs run of `link.py` writes `kg/common/`, so first-year material from any department goes through `work/cs`; an me run leaves those items out. Those items were tagged against the CS skill pool, so a few link to a later CS skill; the me build leaves such links out (`prune_shared`, 12 links today) and drops an item with none left. The links that stay keep their tagged weights, so a database row holds one weight for every graph, and such a question's `tests` weights sum to less than 1 in a graph without the skill (2 questions today; tech-1, 2026-11-16). Each graph has its own `sources.json`, `goals.json` and `skill_aliases.json` (the seed is one shared file, `kg/seed/kg.seed.gz`), and builds on its own: `uv run --project kb python kg/build.py --graph cs|me` (the flag is required). The pipeline picks the graph with `FUNDA_GRAPH` (`cs`, the default, or `me`), through `pipeline/paths.py`, which sets `kg/<graph>/` and `work/<graph>/`. Every `kg/...` and `work/...` data path in this file and in the `pipeline/*.md` instructions means `kg/<graph>/...` and `work/<graph>/...`; the code (`kg/build.py`, `kg/load_pg.py`) stays in `kg/`.

To try another model without touching the first run, set `FUNDA_SFX` (for example `_pilot`): `chunk.py`, `prep_tag.py` and `link.py` then read and write `work/04_chunks<sfx>` and `work/05_tag<sfx>`, and `link.py` writes `work/kg<sfx>` and `work/06_text<sfx>` instead of `kg/` and `work/06_text`. `FUNDA_BATCH` sets the chunks per batch (default 70; use about 40 for Haiku). Pilot result so far: Haiku agreed with the Sonnet tags on the top skill for 91% of 75 notes and 89% of 19 questions.

Papers whose folder has an old pre-2018 code (`old:CSxxx`) are assigned to a current course by the tagger from the paper's own content. `work/old_code_mapping.csv` lists each assignment with its evidence and a confidence; three are low. Notes and questions that fit no skill are listed in `work/gap_list.md`.

`clean.py` removes emails and roll numbers of batch years 15 to 29 as well as its name, roll and institute rules. `scripts/anonymity-check.sh` also fails on a roll-number pattern or an email address in any tracked file.

Extra outputs per programme in `out/`: `index.json` (`skill_to_questions`, `skill_to_notes`, `question_to_skills`, `skill_to_prereqs`), `questions.json` (§3 format, `parent_node_id` derived as the item's course module teaching most of its skills, `difficulty_weight` = the question's 1 to 10 difficulty divided by 10, or 0.5 when it has none) and `coverage.json` (skills with no questions or notes, counts per course, unmatched questions). `graph.json` also gets `question` and `note` nodes with `tests`, `covers` and `derived_from` edges.

## Questions (§3)

Shape unchanged. `python kg/build.py --graph cs questions.json` checks:
- `parent_node_id` is a module.
- every `tested_micro_skills` entry is a leaf skill, not a topic.
- `difficulty_weight` is in [0, 1].
- `question_id` values are unique.

## Checks

`python -m unittest kg/test_build.py` covers cycles, unknown refs, duplicate ids, prerequisites taught in a later semester, how topic prerequisites expand, shared-node roll-up and question validation.

## Postgres (T006)

Status: approved by tech-pm, 2026-11-13. This section is the one schema doc T006 asks for. T006 merges two models of the same graph: the JSON and `kg/build.py` on `wbs/4.1-skill-graph`, and the SQL migrations and retrieval code from `wbs/3.1-kb-ingest` (now in `kb/`). It says how the JSON above becomes tables in Postgres. The target model is D004 and is not restated here; this section maps the JSON onto tables and lists where it differs from D004. The tables are created by `kb/migrations/004_graph.sql` (tested by `kb/tests/test_graph_schema.py`) and filled by `python kg/build.py --load`.

### Where edits live

- The JSON files in `kg/` are the **seed**: reviewed in git, and the only input `build.py --load` reads.
- The database is the **runtime copy**. Admin edits (PS §6) change the database and take effect at once; where each one is logged is open (the `reviews` table was dropped with migrations 002 and 003, 2026-11-14).
- `build.py --load` fills the `kg_*` tables only when they are empty, so a container restart keeps admin edits. `build.py --load --reset` empties and reloads them in one transaction, and throws away admin edits. A later command will write reviewed edits back to the JSON so they survive a reset.

### Tables

One table per kind of item, plus one table of all nodes and one of all edges. Every item has a row in `kg_nodes` and a row in its own table with the same `id`, so both ends of every edge have a foreign key and every graph query is plain SQL. Names start with `kg_` because migration 002 already has a `courses` table.

| Table | One row per | Columns |
| --- | --- | --- |
| `kg_nodes` | every item | `id` (the JSON id, text, primary key), `kind` (`course`, `topic`, `area`, `skill`, `question`, `stem`, `note`, `resource`, `goal`), `origin` (`internal` or `external`; null for skills and goals) |
| `kg_edges` | every link | `id` (bigserial, so a `reviews` row can name one edge), `src`, `dst` (both reference `kg_nodes.id`), `type` (`part_of`, `requires`, `tests`, `covers`, `derived_from`, `needs`, `same_as`), `w` (weight, 0 to 1, may be null); unique (`src`, `dst`, `type`) |
| `kg_courses` | course | `id`, `name`, `course_code`, `programmes` (text array: `cse`, `aids`), `semester` (not null), `course_type` (`Core`, `DE`, `IDE`, `External`; T233 maps `HSS` → `IDE`, `SPEC` → `DE`, `minor` → `IDE`), `credits` (not null for internal courses), `has_lab`, `url`, `licence` (external courses), `ltpc` (the L-T-P-C string, `3-0-3-4.5`; null for external courses), `summer` (runs in the summer break, so it adds no weekly hours; from `"summer": true` in the course file), `mode`, `semester_offered` (`odd`, `even`, `both`), `source_locator` (masked locator from `seed/rules/sources.csv`), `as_of`, `verified_by` (handle or `proposed`) |
| `kg_programme_slots` | course allowed in a programme's elective slot | `programme` (`cse`, `aids`, `me`), `slot` (`DE-I` to `DE-VI`, `HSS-I`, `HSS-II`, `IDE-I` to `IDE-III`), `course_id` (references `kg_courses.id`), `graph` (the load that wrote it); primary key (`programme`, `slot`, `course_id`). From `program.json` `electives`. A student takes one course per slot |
| `kg_topics` | topic or area | `id`, `name`, `kind` (`topic` or `area`) |
| `kg_goals` | career goal (`goal_software_engineer`, `goal_ai_engineer`) | `id`, `name` |
| `kg_skills` | skill | `id`, `name`, `aliases` (text array), `course_id` (the course or external area whose file defines it; references `kg_nodes.id`), `source` (`syllabus` or `inferred`) |
| `kg_questions` | question or stem | `id`, `source` (`pyq`, `tutorial`, `assignment`, `derived`: the JSON's `source_kind`, same values; `generated`: a question from `bank/out/*.jsonl`, loaded into its family's graph (`bank.common.FAMILY_GRAPH`), written and keyed by code, `bank/SPEC.md`), `format`, `question_text`, `difficulty` (1 to 10), `stem_id` (references `kg_questions.id`) |
| `kg_question_sources` | question from a past paper, tutorial or assignment (`source` is `pyq`, `tutorial` or `assignment`) | `question_id` (primary key, references `kg_questions.id`), `document_id` (the file, references `documents.id`), `exam` (MSE, ESE, quiz; empty for tutorials and assignments), `year`, `number`, `marks`, `paper_marks` (empty when the file gives none) |
| `kg_answers` | question with an answer key; a question with none has no row | `question_id` (primary key, references `kg_questions.id`), `options` (text array, `mcq` and `msq` only), `answer` (not null), `solution` |
| `kg_answer_grading` | generated question | `question_id` (primary key, references `kg_questions.id`), `tolerance` (numeric), `log_tolerance` (estimation), `distractor_reasons` (text array, mcq, empty for the key), `checked_by` (not null), `source` (jsonb, estimation: dataset, indicator, country, year, value, licence, attribution, url) |
| `kg_resources` | external file or link | `id`, `kind` (`resource`), `name`, `role` (`teach`, `practice`, `video`, `discussion`, `platform`), `ord` (position in its course), `url`, `licence`, `document_id` (nullable: a link has no file), `solution_sha256` (a paired solution), `summary` (a video's transcript summary), `duration_s` (a video's length in seconds; nullable) |
| `kg_notes` | note | `id`, `name`, `document_id` (the file, references `documents.id`; not null), `pages` (int array), `note_text` |
| `kg_node_summaries` | proposed or approved node summary | `id`, `graph`, `summary`, `status`, `from_note_ids` (`kb/migrations/022_node_summaries.sql`) |

`ground()` node rows include `summary`, `summary_status` and `source` (`kb/src/kb/node_contract.py`). Load `kg/node_summaries/summaries.jsonl` with `python kg/build.py --load-summaries`.

- **Courses.** Each course is one file, even when both programmes teach it (103 of the 116 courses in the two `program.json` files), so one row per course is enough; `programmes` lists where it is taught. `elective` is not a separate column: a course is an elective when `course_type` is `DE` or `IDE`. `has_lab` is true when the P in the course's L-T-P-C is above 0.
- **A topic or skill can belong to several courses.** A skill's `course_id` is only the course whose file defines it; each course that covers it links to it with its own `part_of` edge (the JSON's `ref`), and the courses an item belongs to are found by walking `part_of` up (a view, `kg_node_courses`). In CSE today 73 topics and skills have more than one parent.
- **Each item sits in the table for its kind, enforced by the database.** `kg_nodes` is unique on (`id`, `kind`). Each item table has a `kind` column fixed by a CHECK (`kg_courses.kind = 'course'`, `kg_questions.kind IN ('question', 'stem')`, and so on) and a foreign key on (`id`, `kind`) to `kg_nodes`. A skill row that points at a note node is rejected on insert.
- **Goals** (tech-1, 2026-11-13) are the career goals in `docs/product/journeys.md`: Software engineer and AI engineer in `kg/cs`, Founder in `kg/founder` (2026-11-15; see External material for the Skill Map L3s and pick-n groups). Each links straight to leaf skills with a `needs` edge whose weight is the skill's relevance to that goal. The links come from `kg/goals.json`, written by `pipeline/apply_goals.py` from a model's ratings (`pipeline/GOALS.md`: every leaf skill rated for both goals, checked by `pipeline/check_goal_links.py`), and are `proposed` until a person checks them. The product's cards are not nodes: tech-2's T007 groups skills into cards separately. Cards with no course skill (mock rounds, timed sets, code review, a deployed project) are not in the graph.
- **Shared-pool goals** live in `kg/common/goals.json`; each link's `graph` key names its owning graph. The common build loads common targets, while the CS and Econ builds add their own targets from that one common goal. Retrieval then returns only skills visible to the requested graph, preserving the shared pool boundary.
- **Duplicate skills** (2026-11-14). Several courses define their own copy of one idea (k-nearest neighbours has four ids), so material sits on one copy and the others look empty. `kg/cs/skill_same.json` lists each group as canonical skill: [duplicates], chosen by hand, and is checked by `build.py` (leaf skills only, flat, each skill in one group). It loads as `same_as` edges, duplicate to canonical (`kb/migrations/006_same_as.sql`). The view `kg_skill_canonical` gives each skill's canonical skill, and `kg_skill_material` gives a skill's notes, questions and resources counting its whole group. The planner reads material through that view. Course files are unchanged, so each course still lists its own copy.
- **Stems** are `kg_questions` rows whose `kg_nodes.kind` is `stem`; a question points at its stem with `stem_id`. Stems have no difficulty and no `tests` edges.
- **`kg_question_sources` covers past papers, tutorials and assignments** (tech-1, 2026-11-13). Derived questions have no row: their source is the note in their `derived_from` edge.
- **Answers** come from `work/06_text/answers.json` through the text seed, like question text. 3,440 entries on 2026-11-13, each with an answer and a solution (1,635 of them with options). 185 questions that could not be solved from their text were removed from the graph on 2026-11-13, and the notes that had nothing testable (37) are not questions and are not loaded. No person has checked the answer keys yet.
- **Files** are `documents` rows (stream 3), never file names: original file names contain people's names.
- **Load order.** Courses are not nodes in `graph.json` today (402 CSE and 388 AIDS `part_of` links point at a course id), so the loader writes course rows first.
- **Broken links stop the load.** 22 `tests` links (4 CSE, 18 AIDS, all from questions) point at a skill id that is not in the graph. The loader refuses edges with an unknown end and lists them; the fix goes in the JSON.
- **CSE and AIDS share ids.** 6,722 ids are in both graphs with identical content, so they load once.
- **Aliases** are other names for a skill ("DFA" for "deterministic finite automaton", "BST" for "binary search tree"). Keyword search expands a query with them (cse_kbv1 §7.3). They live in `kg/skill_aliases.json` (`{skill id: [alias, ...]}`, plus `_review`), written by `pipeline/apply_aliases.py` from a model's proposals (`pipeline/ALIASES.md`: 0 to 5 per skill, abbreviations and true synonyms only, never a broader or narrower idea; checked by `pipeline/check_aliases.py`). `build.py` checks the ids are leaf skills; the loader fills `kg_skills.aliases`. All `proposed` until a person checks them.
- **Note vectors are not stored.** The `kg_note_windows` table (one embedding per ~200-token window of a note, I-402) was removed on 2026-11-13. The full-text column `tsv` on `kg_notes` was removed the same day. Notes are reached through their `covers` edges to skills, with no text search. Whether notes get text search or vectors, and where, is open.
- **Text** (`question_text`, `note_text`) is not in `kg/` today; it comes from a seed file (see Size budget). The columns are empty until then.
- **Not carried over from the JSON:** the `missing` reason on unmatched questions and `tagged_from`. `ltpc` and the elective slots are kept since 2026-11-16 (`kb/migrations/009_slots_ltpc.sql`), so the planner reads them from Postgres.
- **Derived things are views, not columns**: modules (a course's top-level topics), `teaches_micro`, `requires_micro`, `parent_node_id`, coverage, and per-programme gaps.

### Weights

Some edges have a weight `w` between 0 and 1; the others leave it null.

| Edge | `w` means | Starting value |
| --- | --- | --- |
| `tests` (question → skill) | how much of the question is on this skill | from the tagger; a question's weights sum to 1 |
| `covers` (note → skill) | how much of the note teaches this skill | from the tagger; a note's weights sum to at most 1 |
| `part_of` (skill → topic) | how much of the topic this skill is | the skill's share of past-paper marks (marks × `tests` weight) among the topic's skills; an equal split when none has a past-paper question. A topic's skills sum to 1 |
| `part_of` (topic → topic, topic → course) | not stored | none: the tree link only |
| `requires` | not used yet | none |
| `needs` (goal → skill) | how much the skill matters to the goal | a model's rating on a fixed scale (1.0 core, 0.7 important, 0.4 useful background, 0.2 marginal); 0 means no edge |

Skill → topic `part_of` weights are computed by `build.py --load`, not stored in the JSON, because they change whenever questions are added. An admin may edit one; `--reset` recomputes it.

### Question difficulty (1 to 10)

Each question gets a difficulty from 1 (easiest in the database) to 10 (hardest in the database). The scale is comparative: it ranks every question against every other question, past papers, tutorials, assignments and derived questions together, CSE and AIDS together. Stems are not ranked.

- Only the final value is stored: `kg_questions.difficulty`, a whole number from 1 to 10. The loader computes it for all questions at once (`kg/load_pg.py` `difficulty_ranks`): the distinct raw scores, in order, are split into 10 contiguous groups as close to equal size as possible, so ties share a value, the easiest group gets 1, the hardest gets 10, and every level is used. (`cume_dist` left 1 and 2 empty and a stretched mid-rank left 2 and 5 empty, because 706 questions tie at the lowest score.)
- Because the scale is comparative, adding questions changes everyone's value: the loader recomputes `difficulty` for every question whenever questions are added.
- **Raw score: a model rating** (tech-1, 2026-11-13). `pipeline/DIFFICULTY.md` rates every question, with its stem, on four criteria scored 1 to 4: concepts combined, length of the work, insight needed, and amount of calculation. The raw score is their sum, 4 to 16. The flow is `pipeline/prep_difficulty.py` (batches), a Haiku subagent per batch, `pipeline/check_difficulty.py` (the checker), then `pipeline/apply_difficulty.py`, which writes `work/10_difficulty/ratings.json`; the loader ranks it (`kg/load_pg.py` `difficulty_ranks`). It is not stored in a table. Marks are not used: no derived question has marks and 268 of 1,915 other questions have none, so a marks-based rank would leave out half the questions. The rating is `proposed` until people check a sample.
- **Later:** real student results replace the model rating. Switching the raw score rescores every question.

### Review and trust labels (dropped for now)

D004 puts `layer` (academic, curated, inferred) and `status` (proposed, reviewed, verified, contested, rejected) on every node and edge. This schema leaves them out (tech-1, 2026-11-13). **Drift from D004, for its owner to settle.** What this costs:
- a link a model guessed and a link a person checked look the same;
- D004 lets planning trust only `reviewed` or `verified` prerequisites, so stream 5 has no way to tell them apart;
- an admin approval (PS §6) is recorded outside the item itself, as a row naming the table and row id (an edge's row id is its `id`). The table for that is not built yet: the old `reviews` table was dropped (2026-11-14).

Today nothing is reviewed anyway: every tag and every `requires` link in the JSON is `proposed`. `review.by` holds team handles and goes only into that log, never into anything that ships. D004's `edge_evidence` table is deferred.

### Shared tables (one owner each)

- **`documents`** (001, stream 3) is the one home for source files. `build.py --load` inserts a row only for a `sources.json` sha256 that is missing, never updates one, and fills only `sha256`, `title` (the neutral `label`), `doc_type` (`kind`), `course_code` (the alias), `page_count` and `bucket = 'kg_seed'`. It never fills `dev_path`. `dev_only` stays at its default (`true`) until the product lead clears a document to ship. A note or question finds its document by `from_source` → `sources.json` sha256 → `documents.sha256`.
- **Course codes in the database are aliases everywhere** (tech-1, 2026-11-13): `kg_courses.course_code`, and also `documents.course_code`, so the two sides join on the same code and the shipped database is anonymous. `kb/src/kb/load.py` (taken over from stream 3 under T006) converts with `pipeline/codes.py` `to_alias()` when it fills `documents`.
- **Courses and programmes** live only in `kg_courses` and the `program.json` files. Migration 002 (`courses`, `programmes`, `programme_courses`, `course_prerequisites`, `academic_rules`, `course_code_aliases`) was deleted on 2026-11-14, so there is no second home to reconcile. Official facts such as course prerequisites have no table yet.

### Retrieval: note parts, word match and vectors (docs/architecture/kg-retrieval-plan.md)

Migrations 002 and 003 (page-anchored `chunks`, `document_pages`) were deleted on 2026-11-14: a note is cut by topic, across pages, and stays the unit of meaning. Retrieval reads it through `kb/src/kb/retrieve.py` (kind A by structure, kind B by meaning):
- **Note parts** (`kb/migrations/012_note_parts.sql`, `kg/note_parts.py`). A note grouped from several pieces keeps those pieces as `kg_note_parts` rows, each with its own pages and a full-text column. The pieces are found in the pipeline's chunk backups and checked to join back into exactly the note's text, so a part is always a slice of text already in the graph. A citation names the part that best matches the answer, then the question (`cite_pages`); a note with no parts is cited by its whole page range. `build.py --load` fills the parts when `work/` is there; the seed carries them.
- **Word match** (`013_vectors.sql`): generated `tsv` columns with GIN indexes on `kg_notes` and `kg_resources`; courses, topics and skills are matched live through the `kg_search_rows` view (`kb.retrieve.find_nodes`, weighted name / aliases / parent or child names).
- **Row text** (`kg_search_rows`, chosen 2026-11-17; levels by position): L3, a skill, is `<its L2s> · <skill> · <aliases>`; L2, a topic under a course or area, is `<topic>: <its skills>`; L1, a course or area that holds topics, is `<name>: <its L2s>`; a note is its name and text, a resource its name and summary. All three levels are searched at once, and the embedded text is the same text.
- **Vectors** (`kg_vectors`, `kb/src/kb/vectors.py`): one `halfvec` per item per model, with no fixed size; `model` holds the model name without its provider route, and the size (`text-embedding-3-large@768`), and every vector query filters on it. Search is exact (no index). Set by `EMBEDDING_MODEL` and `EMBEDDING_DIMENSIONS`, called through LiteLLM. Vectors are made at build time and kept as plain JSON in `seed_data/vectors/<model>/` (`meta.json` plus `part-NNN.json`), apart from the graph seed. A missing or stale vector (its row text changed, by `text_sha`) is embedded in resumable batches by `python -m kb.vectors`. Until vectors exist for the current model, hybrid search runs on word match alone.

### Gaps against D004

The JSON has no data for these; nothing is invented to fill them:
- no Domain level above courses;
- only `part_of`, no `IS_A`;
- no `RELATED_TO` or `APPLIES_TO` links;
- no Programme → Course → Module axis separate from the skill tree (modules are derived);
- no LearningOutcome or ALU (waiting on the product lead, D004).

### Graph queries: recursive SQL, no AGE

Decided 2026-11-12: the graph is not loaded into Apache AGE. Multi-hop queries (all prerequisites of a skill, the path down from a course) are recursive SQL (`WITH RECURSIVE`) on `kg_edges`, D004 option D. I-401 measured this on the CSE graph: 30 of 30 prerequisite closures correct, about 0.8 ms per query against about 21 ms in AGE Cypher. The tech lead agreed on 2026-11-13; this replaces D005.

- **Indexes:** `kg_edges (src, type)` for walking down and `kg_edges (dst, type)` for walking up ("which skills need this one").
- **Cycles:** `build.py` already rejects `requires` cycles, and `UNION` (not `UNION ALL`) in each recursive query stops a walk even if one slips in.
- **Image:** `kb/docker/postgres/Dockerfile` is `pgvector/pgvector:0.8.0-pg16`, with no AGE (2026-11-18, kg-retrieval-plan step 0).

### Load the graph (the seed)

`seed_data/kg/<graph>/<table>.json` holds every graph as plain JSON (PS section 6), loaded in order (`common`, `cs`, `me`, `econ`, `founder`, `design`). Each file is an array of row objects, one per line: every `kg_*` table with all text, answers, difficulty, goals, aliases and note parts, plus the `documents` rows they point at (without `dev_path` or `course_raw`). Anyone can fill a database from it, without the JSON, `work/` or the pipeline:

    docker compose -f kb/compose.kb.yaml up -d
    uv sync --project kb
    uv run --project kb python kg/build.py --load-seed                  # every graph; add --reset to replace them
    uv run --project kb python kg/build.py --graph founder --load-seed  # one graph only

**Several graphs, one database.** `kg_nodes.graph` (`kb/migrations/007_graph_column.sql`) records which graph loaded each node. An edge belongs to the graph of its non-`common` end (`common` when both ends are in it), and Postgres refuses any edge that breaks the rules (`010_graph_isolation.sql`): `founder` and `design` edges stay inside their graph; `cs` and `me` edges reach only their own graph and `common`, never each other. `cs` and `me` load on top of `common`, which loads once and is never reset under them. Ids never collide (`x_`, `fnd_`, `des_`). `documents` rows are shared and never deleted by a reset.

To change the graph: edit `kg/*.json` (or re-run the pipeline), then `uv run --project kb python kg/build.py --graph cs --load --reset --export-seed`, which checks the JSON, reloads that graph and rewrites the seed from every graph in the database. The same graphs give the same files. `kb/tests/test_seed.py` fails if the seed is stale (its counts differ from what the JSON loads), if it holds a private term, a real course code or an email, or if it does not load into an empty database. The text in it comes from `work/06_text`, scrubbed by `pipeline/scrub_text.py` (course codes to aliases, unknown codes to `[course]`, emails, roll numbers, private terms, and three hand edits); `link.py` runs that scrub on every write. Text in git: the team has consent for the notes and papers (tech-1, 2026-11-13).

### External material (T019, D016)

SDE and AI share the CSE skill pool. External courses, books and web pages sit beside the CSE courses in `kg/cs/ext/`, which the existing `cse/`, `aids/` and `common/` course files never see. Founder and Design are separate graphs (`kg/founder`, `kg/design`) built the same way; SDE and AI both live in `kg/cs/ext/` (2026-11-14).

- **Skill Map levels (2026-11-15).** The external skills follow `External Scrapped Data/Skill Map.xlsx` exactly: L1 is a course-shaped file, L2 a topic, L3 a leaf skill. `pipeline/skillmap.py` writes them (cs from the "SDE Skills" and "AI-ML Engineering" sheets, founder from "Product-Founder"); Designer is not done. An L3 under two L2s is defined once and referenced (`{"ref": id}`); an L3 whose name or alias (`skill_aliases.json`) names exactly one CSE skill refs that skill (57 do). The old area skills were folded into the L3s or dropped through `pipeline/skillmap_map.json` (old id -> L3, null = dropped); their `requires` were lifted onto the L3s (3 edges cut to avoid cycles), and their aliases kept only where the id did not change. Run `skillmap.py --apply` again after `ext_apply.py` or `apply_goals.py`, which write the old ids back.
- **Files:** `kg/cs/ext/courses/x_l1_*.json` (founder: `fnd_l1_*.json`) holds the external skills, one file per L1 (`course_type: "External"`, `semester: 99`, `origin: "external"`, `areas` empty). `kg/cs/ext/resources/<course>.json` holds one file per external course: its resources, each with a `role`, an `ord`, and `covers` (up to 4 skills, weights summing to at most 1). The resources folder is kept apart from `*/notes` and `*/questions` because `link.py` deletes files there that it did not write. `kg/cs/ext/sources.json` records where each held file came from (`xsrc_<sha12>`). Code: `kg/ext.py`; migration: `kb/migrations/005_external.sql`.
- **One pool of skills.** A file is matched against the CSE skills first. A new skill is made only when none fits, under an external area then a topic (`part_of`). New skills have ids with the prefix `x_`; their courses `x_`, resources `r_`.
- **Origin.** Every node except skills and goals has `origin` = `internal` or `external`, so the planner can filter. Skills and goals are shared.
- **Edges.** A resource `part_of` its course, and `covers` a skill with a weight. `goal_software_engineer` and `goal_ai_engineer` have `needs` edges to every relevant CSE skill and to every L3 of their sheet; `goal_founder` (in `kg/founder/goals.json`) to every founder L3, weighted by its journeys.md card (core 1.0, support 0.7, Deeper 0.4).
- **Alternatives.** Some L3s are options, not all required: a goal needs one backend framework, not Node, Django and Spring. In `goals.json` such links carry `"group"`, and the goal's `"groups"` says how many of each group to learn (`{"x_l2_frameworks": 1}`). The group id is the L2. A group named by an L1 has whole L2s as its options and its number counts L2s: `{"x_l1_languages": 1}` means every L3 of one language. The list is `GROUPS` in `pipeline/skillmap.py`. Groups are not loaded into Postgres yet.
- **Solutions and transcripts.** A solution attaches to its pset or exam (`solution_sha256`). A transcript becomes its video's `summary`. StackExchange posts are `discussion` resources: a model maps each tag to skills once, and the top 10 answered posts per skill are kept (title, url and licence only; no post body).
- **Review.** Everything is `proposed` until a person checks it. Non-commercial licences are included, with the licence stored on the node.
- **State (2026-11-15):** cs has 26 L1, 131 L2 and 509 L3 (replacing 727 area skills: 316 folded into L3s, 411 dropped as off the Skill Map; 311 L3s have no resource, note or question yet, because older material covers CSE skills that are not linked to the L3s), founder 4 L1, 14 L2 and 69 L3 (replacing 324). 1,065 resources lost every skill and were removed (listed in `work/cs/skillmap/dropped_resources.jsonl`, not committed); 8,183 remain. Goals: SDE needs 1,329 skills (268 Skill Map L3s, the rest CSE skills), AI 1,407 (325 L3s), founder 69, and StackExchange posts from four sites (software engineering, stats, datascience, ai) mapped to skills. Resources that still need a skill nobody has defined are listed in `work/cs/ext/missing.jsonl` (not committed).
- **Sheet goals are the sheet only (2026-12-01, product lead).** SDE and AI need exactly their Skill Map L3s: SDE 253, AI 316 (some are CSE skills the sheet names). The CSE skills the sheet does not name were unlinked from both goals (1,075 and 1,084 `needs` edges); they stay in their courses. Quant (240) and GATE CS (738) are not on the sheet and keep their CSE links. `pipeline/skillmap.py --apply` enforces this on every rerun.
- **Rebuild:** `FUNDA_GRAPH=cs uv run pipeline/ext_prep.py`, then `ext_batches.py`, the tagging model pass (`pipeline/EXT_TAG.md`), `ext_check.py`, `ext_apply.py`; new skills through `ext_draft.py` (`pipeline/EXT_SKILLS.md`); StackExchange through `ext_se.py` (`pipeline/EXT_SE.md`). `--goal sde` limits a pass to the SDE areas listed in `pipeline/ext_areas.json`.

### Size budget (planning for the strictest reading: data counts toward 5 GB)

- The seed is `seed_data/kg/` (39 MB of plain JSON on 2026-11-30, with econ) plus one vectors folder per tested model (`seed_data/vectors/<model>/`). It holds no PDFs or page images, only anonymised text. The endterm guidelines' soft limit is about 2 GB for seed data and volumes together; no file may pass GitHub's 100 MB.
- Vectors are `halfvec` at the size the sweep picks (kg-retrieval-plan step 5), with exact search; an index, if ever needed, is partial per model.
- The text seed passes `scripts/anonymity-check.sh` before it is committed: notes can carry lecturer or institute names.

**Releases (PRD v2 04f §5, 2026-12-01).** `build.py --release` writes `kg/releases/bank_vN.json` from `seed_data/kg` (`kg/release.py`): the bank sha, item counts per graph, source, format and trust tier, the gate report (G1 shape on every item, G4 for generated families whose key code computed, G3 where two blind solves agreed in `kg/<graph>/keys.json`; the other gates say "not built"), the 27 Nov go/no-go share per deep goal (units with 3 or more machine-checked items) and each item's difficulty band. It writes nothing when the bank sha equals the latest release.

### Journey cards and anchors

`kg/cards.json` defines the 53 journey cards, their levels and their CS 2023 or ESCO anchors. An anchor counts when its match is exact or close: 45 of 53 cards (85%) are anchored, below the 90% bar. Loose matches are retained but do not count.
