---
id: T030
type: task
owner: tech-1
status: superseded
superseded_by: [T103]
stream: 4
feeds: [2, 5, 6]
assigned_by: tech-1
links: [D016, D018, D020, I-405, T031, T032]
updated: 2026-11-19
---
# T030: Retrieval over the knowledge graphs, steps 0 to 6 of the retrieval plan

> **Superseded on 2 Dec 2026 by [T103](T103-one-stream-4-release-on-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** `docs/architecture/kg-retrieval-plan.md` (on `wbs/2.5-prototype-1-1`). The app needs one retrieval API over every graph that keeps the graphs apart, cites the page, and finds a topic by meaning as well as by word.

**Built** on `wbs/2.5-prototype-1-1` (local commits, not pushed on 2026-11-19):
- Step 0: the Postgres image is `pgvector/pgvector:0.8.0-pg16`, with no AGE; walks over several steps are recursive SQL.
- Step 1: `kb/migrations/010_graph_isolation.sql`. Postgres refuses an edge between graphs: cs, me and econ reach only `common`, founder and design reach nothing.
- Step 2: one seed, `kg/seed/kg.seed.gz`, with a block per graph in load order (common, cs, me, econ, founder, design).
- Step 3: `kb/src/kb/retrieve.py`, kind A (`questions_for`, `skill_materials`, `source_of`, `prereqs`, `goal_skills`, `skill_courses`), lifted from prototype 1.1.
- Step 4: `kb/migrations/012_note_parts.sql` and `kg/note_parts.py`; a note citation names the page of its best-matching part.
- Step 5: `kb/src/kb/eval/embed_bakeoff.py`; result in I-405.
- Step 6: `kb/migrations/013_vectors.sql` and `kb/src/kb/vectors.py`; `find_nodes`, `resolve` and `passages` fuse word match and vectors by RRF over the D020 rows. The prototype embeds on first start and reads kb's search, one copy.

**Done when:** `cd kb && uv run pytest` and the prototype suite pass on the seed, and tech-pm (stream 2) accepts `kb/src/kb/eval/` and the 38 draft gold rows, which sit on stream 2's path.
