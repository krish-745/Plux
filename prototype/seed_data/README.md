# Seed data

Everything the app loads at start-up, as plain JSON, plus the scripts that produced it.

```
seed_data/
  course_facts.json        per-course facts for the study planner (semester, odd/even offering, prerequisites, how each was derived)
  resource_solutions.json  problem-set solutions, keyed by source sha256, with title, URL, publisher, licence, attribution
  kg/                      the knowledge graphs, one folder each
  vectors/                 precomputed embeddings for skills, questions, notes and courses
  part_vectors/            precomputed embeddings for note chunks, and a skill-name cache
  generators/              the scripts that built kg/ and the vectors
```

## kg/

One folder per graph. `cs`, `me` and `econ` sit on top of `common`; `founder`, `design` and `upsc` stand alone.

| Graph | Skills | Questions | Notes | Resources | Courses | Edges | Goals |
|---|---|---|---|---|---|---|---|
| common | 412 | 3,316 | 1,785 | 59 | 87 | 8,216 | none |
| cs | 1,820 | 10,165 | 2,069 | 15,007 | 318 | 59,484 | AI engineer, GATE CS, MS, Quant, Software engineer |
| me | 1,019 | 1,580 | 2,706 | 295 | 47 | 8,832 | none |
| econ | 1,091 | 1,290 | 596 | 161 | 52 | 5,170 | none |
| founder | 72 | 542 | 0 | 455 | 37 | 2,005 | Founder |
| design | 83 | 620 | 5 | 681 | 25 | 2,789 | Designer |
| upsc | 80 | 221 | 37 | 526 | 26 | 1,970 | UPSC civil services |

Each folder has the same files:

| File | Contents |
|---|---|
| `kg_skills.json`, `kg_topics.json` | skills and topics |
| `kg_nodes.json`, `kg_edges.json` | graph nodes and typed links (prerequisite, covers, ...) |
| `kg_questions.json`, `kg_answers.json`, `kg_answer_grading.json`, `kg_hints.json`, `kg_question_sources.json` | practice questions, answer keys, grading rules, hints, where each came from |
| `kg_notes.json`, `kg_note_parts.json` | teaching notes and their chunks |
| `kg_resources.json`, `documents.json`, `teaching_sources.json` (not in `upsc`) | source documents; each carries a licence, attribution and sha256 |
| `kg_courses.json`, `kg_programme_slots.json`, `kg_goals.json` | courses, programme structure, learning goals |

## vectors/ and part_vectors/

Model `text-embedding-3-large`, 768 dimensions, one folder `text-embedding-3-large@768` in each.

- `vectors/…/part-*.json`: 30,330 rows of `item_id`, `text_sha`, `embedding`. `text_sha` is the hash of the embedded text, so a stale vector can be detected.
- `part_vectors/…/part-000.json`: note-chunk vectors (2,301 rows).
- `part_vectors/…/skill_name_vectors.text-embedding-3-large@768.json`: 4,565 precomputed skill-name embeddings (base64 float16, keyed by the hash of the skill name), so skill names are not re-embedded at start-up.
- `meta.json` in each folder: model, dimensions, row count.

## generators/

Copies of the scripts that made the data above. They are provenance: they need the rest of the Funda source tree (database layer, graph checks, migrations, source archive) and a Postgres database, so they do not run from this folder alone.

| Script | What it does |
|---|---|
| `build.py` | builds a graph from its course and question sources, checks it, and exports the seed JSON |
| `load_pg.py` | loads the seed JSON into Postgres, and exports it back |
| `regen_hints.py` | regenerates hints into the seed |
| `regen_vectors.py`, `vectors.py` | embeds every item whose vector is missing or stale and writes `vectors/` |
| `release.py` | freezes a versioned question-bank release from the seed |
| `regen.sh` | runs the steps above in order |
| `embed_bakeoff.py` | the comparison that chose the embedding model and dimensions |
