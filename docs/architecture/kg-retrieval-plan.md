# Plan: retrieval for the knowledge graphs (stream 4)

## Context

Every part of the app needs to pull the right few items out of the graph: the plan, the week, checks, the Professor and question generation. Those items are questions, notes, pages, resources and prerequisites.

Prototype 1 did this two ways:
- the planner read a `graph.json` copy;
- a small `kg_read.py` did id lookups and a substring match.

The next prototypes move fully onto Postgres, so they need a real read layer there. Also, nothing shows where a question or plan item comes from yet, though the PS asks for data traceable to its source (PS lines 43, 229).

**Where the graph stands now** (`wbs/4.1-knowledge-graphs`, up to 00ae118):
- All five graphs sit in **one database**, each node tagged with its graph (`kb/migrations/007_graph_column.sql`):
  - `common`: the first year and the IDE/HSS pool, loaded once;
  - `cs`, with SDE and AI;
  - `me`;
  - `founder`;
  - `design`.
- `cs` and `me` load on top of `common`. The loader refuses to load them first, and refuses to reset `common` under them (`kg/load_pg.py` `_clear`).
- An edge belongs to the graph of its non-`common` end. Edges inside `common` belong to `common`.
- There are five seeds, `kg/{common,cs,me,founder,design}/seed/kg.seed.gz`.
- Still missing: edges carry no graph tag, so nothing in the database stops a founder → cs link. The test setup still loads AGE.

**The answer is one retrieval API** owned by stream 4, with two kinds of lookup:
- **Kind A, by structure.** You know the skill, so follow edges in SQL. Walks over several steps use **recursive SQL**, not AGE (I-403). No AI is involved.
- **Kind B, by meaning.** You only have text. **Hybrid search** (keyword plus vector, merged by rank) finds the skills and notes, then kind A takes over.

**Agreed:**
- one database, with separation enforced by Postgres;
- one seed file;
- OpenAI `text-embedding-3-large` through LiteLLM, with the size picked by a sweep;
- notes are never cut smaller;
- kind A (questions and sources) comes first.

## Step 0: Remove the last of AGE (do first)

- `kb/tests/conftest.py:20`: delete the `CREATE EXTENSION age` line and its comment.
- `kb/docker/postgres/Dockerfile`: replace the AGE base image with `pgvector/pgvector:0.8.0-pg16`. It's the same Postgres 16 and pgvector 0.8.0, so the existing data volume still works, and the image gets smaller. The AGE image puts `ag_catalog` on the search path, which is the only reason the conftest line existed.
- Clear the stale AGE mentions in `kb/cse_kbv1.md:205,302`.
- **Check:** `docker compose -f kb/compose.kb.yaml up -d --build db`, then `cd kb && uv run pytest`. Everything passes, and nothing is skipped.

## Step 1: Make merging impossible

The loader already follows the rules. This step makes Postgres refuse anything that breaks them, including Adminer edits and future loader bugs.

**The rules, as they hold today:**
- `founder` and `design`: both ends of every edge are in the same graph.
- `cs` and `me`: each end is either in that graph or in `common`, never in the other department's graph.
- `common`: both ends are in `common`.

**New migration `009_graph_isolation.sql`:**
- add a unique key on `kg_nodes (id, graph)`;
- give `kg_edges` three new columns:
  - `graph`, the graph of the non-`common` end, or `common` when both ends are in it;
  - `src_graph`;
  - `dst_graph`.
- fill them from the nodes. **Before adding the check below, count the edges that would break it.** Any edge from `me` to `cs` is real cross-department data, so stop and look at it rather than delete it.
- add foreign keys `(src, src_graph)` and `(dst, dst_graph)` → `kg_nodes (id, graph)`;
- add one check:
  - `src_graph IN (graph, 'common')` and `dst_graph IN (graph, 'common')`;
  - and, for `founder` and `design`, both ends equal `graph`.

**Loader** (`kg/load_pg.py`):
- `load` and `load_seed` write the three columns;
- seed export can filter edges on `graph` instead of the `src IN … OR dst IN …` subqueries.

**Tests** in `kb/tests/test_graph_schema.py`:
- `cs → founder` is refused;
- `founder → common` is refused;
- `me → cs` is refused;
- `cs → common` and `common → cs` are accepted;
- reloading `founder` leaves the counts for every other graph unchanged.

## Step 2: One seed file

- Replace the five seeds with one, `kg/seed/kg.seed.gz`. It holds every graph, written in load order (`common` first).
- `--load-seed` fills an empty database in one go.
- Per-graph `--reset --load` from JSON stays, under the existing rules in `_clear`. You rebuild one graph, then re-export the single seed.
- Vectors go in a **separate file**, `kg/seed/vectors.<model>.gz`, as 2-byte numbers. A graph edit then doesn't rewrite megabytes of vectors.
- Update `kb/tests/test_seed.py` (freshness and anonymity) and `build.py --export-seed` / `--load-seed` for the single file.

## Step 3: The retrieval API, kind A (plain SQL)

**Where:** `kb/src/kb/retrieve.py`.

**Rules:**
- `graph` is required and has no default.
- A `cs` or `me` call sees its own graph plus `common`. `founder` and `design` see only themselves.
- Every result carries a `source`.

**Reuse:**
- the views `kg_skill_canonical` and `kg_skill_material` (`kb/migrations/006_same_as.sql`), and `kg_node_courses` (`004_graph.sql`);
- the logic of prototype 1's `skill_notes`, `skill_courses` and `find_skill` (`prototype/api/kg_read.py` on `origin/wbs/2.4-prototype-v1`), moved into this module.

**Functions:**
- `questions_for(graph, skill, difficulty=(lo, hi), exclude=[ids], limit)`:
  - finds the questions that test the skill or its `same_as` duplicates;
  - orders them by edge weight, then by closeness to the wanted difficulty;
  - leaves out the ones in `exclude`.
- `skill_materials(graph, skill)`: notes with pages and resources with URL and licence, ordered by `covers` weight.
- `source_of(item)`, depending on the item:
  - a question: its document, exam, year and page;
  - a note: its document and pages;
  - a resource: its URL and licence;
  - a derived question: the notes it was made from.
- `prereqs(graph, skill, depth)`: a recursive query over `requires`.
- `goal_skills(graph, goal)`: the skills linked by `needs`, with their weights.
- `skill_courses(graph, skill)`: uses the existing view.

**Indexes:** add them on foreign-key columns that have none: `kg_questions.stem_id`, and `document_id` on notes, resources and question sources.

**Tests** in `kb/tests/test_retrieve.py`, run on the loaded seed:
- every function returns real rows for one skill in each graph;
- every `source` resolves to a document and page or a URL;
- `founder` results never contain an id from another graph;
- `me` results never contain a `cs` id.

## Step 4: Page-level citations without re-chunking

**The problem:** a note is one topic group made of several original pieces. Its `covers` links and its vector are per note, which is right, because the note is the unit of meaning. A citation should still name a page.

**The fix:** keep the pieces a note was built from.
- They already exist: `work/<graph>/04_chunks/*.json`, `pieces[]`, each with `pid`, `pages`, `text`.
- New table `kg_note_parts`: note id, order, pages, the piece's text, and a generated full-text column with a GIN index.
- The loader fills it from the pieces behind each note (`pipeline/apply_groups.py` knows which ones), for `common`, `cs` and `me`.

**At query time:**
- rank the whole note;
- the citation page is the part of that note with the highest keyword score against the question or the answer.

**Cost:** no LLM call and no extra vectors. If no part matches, cite the note's whole page range.

## Step 5: Embedding size sweep

**Decided:**
- **Model:** OpenAI `text-embedding-3-large` through LiteLLM, set by `EMBEDDING_MODEL`. Reuse the unused `embedding_model` setting in `kb/src/kb/config.py:18`. Its 8k-token input covers the longest note (about 11k characters, around 3k tokens; median 2.4k characters).
- **Storage:** `halfvec` in Postgres. The vectors seed stores 2-byte numbers too.
- **Search:** exact, with no approximate index. About 15k vectors takes milliseconds.

**Open: the size.**
1. Embed the corpus and the gold-set questions once with `-large` at 3072 dimensions.
2. Make 1536, 1024, 512 and 256 by keeping the first N numbers and re-normalising. That needs no new API calls.
3. Add one comparison row: `text-embedding-3-small` at 1536.
4. Score each on `kb/eval/retrieval_gold.jsonl`: recall@5 and MRR for skills and for notes, plus the page hit rate from step 4.
5. Pick the smallest size whose recall@5 is within about 2 points of 3072. One gold question is worth about 2 points. I expect 1024 or 512.
6. Write the result to `ops/insights/I-4xx-embedding-bakeoff.md`. Name the model and size in the README and `.env.example` (PS.md:205).

**Gold set**, `kb/eval/retrieval_gold.jsonl`:
- 50 rows, about 25 cs, 10 me, 5 common, 10 founder and design;
- each row is a student-style question, the right skills, and the right note and page;
- someone other than the graph's builder writes about a third.
- The existing `work/*/gold/gold_sample.csv` files check tagging, not retrieval, so they can't be reused as they are. Their judged notes are a good place to start writing rows.

**Script:** `kb/eval/embed_bakeoff.py`. It embeds once, caches the 3072-dimension vectors in `work/`, and prints the score table.

## Step 6: Vectors and kind B (hybrid search)

**New migration `010_vectors.sql`:**
- `kg_vectors` has these columns:
  - `graph` and `item_id` (a note, resource or skill);
  - `model`, holding the name and the size, for example `text-embedding-3-large@1024`;
  - `text_sha`;
  - `embedding`, a `halfvec` with **no fixed size**, so a judge can switch `EMBEDDING_MODEL` without a migration.
- **Every vector query filters on `model`.**
- If an index is ever needed, make it a partial one per model: `(embedding::halfvec(N)) WHERE model = '...'`.
- Skills are embedded from their name, aliases and definition. Resources from their name and summary. Notes from their whole text.
- Add a generated full-text column with a GIN index on note text, and on skill names and aliases.

**Embedding at build time:**
- the vectors are made through LiteLLM;
- they're written to `kg/seed/vectors.<model>.gz`;
- at runtime only the student's question is embedded;
- changing the size later only means rewriting that one file.

**Missing vectors: embed on first start.**
- At start-up, if `kg_vectors` has no rows for the current `EMBEDDING_MODEL`, embed every note, skill and resource through LiteLLM.
- Send them in batches. Key each vector by `(model, text hash)`, so a crash or restart carries on from where it stopped.
- The app stays up while this runs. Kind A works as normal, and `find_skills` and `passages` use keyword search only until the vectors are ready.
- Log progress and the token count. Expect about $1 and a few minutes for `-large`.
- A judge running the model we tested never triggers this, because the seed already has its vectors.

**`find_skills(graph, text, k)`:** a keyword search and a vector search over skills, merged by RRF.

**`passages(graph, text, skills=None, k=5)`:**
1. If no skills are given, call `find_skills` first.
2. Widen the scope with one recursive query to the skills' parent topic and prerequisites, plus their notes and resources. This respects the step 3 graph rules, so `cs` reaches into `common`.
3. Rank only that scope, with hybrid search merged by RRF.
4. Pick each note's citation page with step 4.
5. If the scope is empty, fall back to searching the whole course.

**Measure:** score both functions against the gold set and add the numbers to the insight.

## Step 7: Hand-off to the other streams

Stream 4 doesn't edit other streams' code, so file tasks instead.

**Stream 5 (tech-2):** the planner reads goal skills, prerequisites and courses from `retrieve.py`, not `graph.json`.

**Stream 6:**
- the Professor and the check screens use `questions_for`, `skill_materials`, `source_of` and `passages`;
- prototype 1's call sites to replace:
  - `professor.py:294,299,300,370`
  - `main.py:36,177,214,224,226,250,253,282,286`
  - `views.py:89,140,204,275,289`
  - `explain.py:68,97`

**Everyone:** plan items, questions and Professor replies carry a `sources` list.

## Admin before code

- Pull main, pick the next free task number and write the task: stream 4, with `Done when` = the step 0–3 tests pass.
- Add a note to D016: separation is now enforced by the database, `common` is shared by `cs` and `me`, and ME sits in the same database.
- Work on a new branch, `wbs/4.2-retrieval-api`, cut from fresh `origin/main` after 4.1 is merged. Or keep working on 4.1 if it isn't merged yet, since 4.2 depends on its loader.

## Order

| Step | Needs | Size |
| --- | --- | --- |
| 0 Remove AGE | nothing | an hour |
| 1 Isolation | 0 | half a day |
| 2 One seed | 1 | 2 hours |
| 3 Kind A API | 1 | 1 day |
| 4 Note parts | 1 | half a day |
| 5 Size sweep | the gold set, an OpenAI key in `.env` | half a day |
| 6 Kind B, hybrid | 4, 5 | 1 day |
| 7 Hand-off | 3, 6 | tasks only |

The gold set can be written alongside steps 0–4.

## How we check it works

1. Rebuild and start the database: `docker compose -f kb/compose.kb.yaml up -d --build db`.
2. Load every graph in order:
   - `uv run --project kb python kg/build.py --graph common --load`;
   - then `cs`, `me`, `founder` and `design` the same way.
3. Check the seed round-trip:
   - export the single seed;
   - load it into a fresh database with `--load-seed`;
   - check that the row counts match for every graph.
4. Run the database tests: `cd kb && uv run pytest`. That covers isolation, seed, retrieve and schema, and nothing should be skipped.
5. Run the graph and pipeline tests: `uv run --project kb python -m unittest kg/test_build.py kg/test_ext_graph.py`.
6. Run the size sweep: `uv run --project kb python kb/eval/embed_bakeoff.py`. It prints a score table for each size.
7. Test first-start embedding:
   - empty `kg_vectors` and start the app;
   - kind A should answer at once, and `passages` should answer with keyword search;
   - kill it halfway and restart, and check it carries on rather than starting over.
8. Spot-check by hand:
   - `questions_for('cs', <a DSA skill>, (4, 7))`;
   - `questions_for('me', <a first-year skill>, ...)`, which should return `common` questions;
   - `passages('cs', "why does my pointer code crash")`.

   Open each cited page and confirm it answers the question.
