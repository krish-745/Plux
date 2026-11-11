---
id: T006
type: task
owner: eng (stream 4)
status: open
stream: 4
feeds: [2, 5, 6]
assigned_by: product-lead
links: [D004, D005, D007]
updated: 2026-11-11
---
# T006: Merge the two skill graphs into one

`wbs/4.1-skill-graph` (JSON + `kg/build.py`) and `wbs/3.1-kb-ingest` (SQL migrations, retrieval) model the same graph twice. Adopt cse_kbv1 section 0 row 1: `kg/*.json` is the reviewed source, `build.py` validates it and loads Postgres (AGE + pgvector). CSE includes AIDS. Take over `kb/src/kb/retrieval.py`, `load.py` and migration 003 from stream 3.

**Done when** One schema doc, `kg/build.py` loads Postgres, retrieval tests pass on the merged graph, and tech-pm signs off the schema.
