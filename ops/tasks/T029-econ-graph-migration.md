---
id: T029
type: task
owner: tech-3
status: superseded
superseded_by: [T124]
stream: 3
feeds: [4]
assigned_by: tech-1
links: []
updated: 2026-11-18
---
# T029: Check the econ edit to kb/migrations/007

> **Superseded on 2 Dec 2026 by [T124](T124-one-source-path-with-rights-checked.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** The economics graph (BS in Economics, kg/econ) loads into Postgres like cs and me. The `kg_nodes.graph` CHECK in `kb/migrations/007_graph_column.sql` listed only cs, me, founder, design and common, so tech-1 added `econ` to it on `wbs/4.1-knowledge-graphs` (commit d4eef18, 2026-11-18). kb/ is stream 3's path, so this is yours to accept or redo.

**Why 007 itself and not a new 010:** `migrate()` reruns every file in order on each connect. 007 drops and re-adds the CHECK, so once econ rows exist, a CHECK widened in a later file fails at 007 on the next connect. Tried and seen failing.

**Done when:** you accept the edit, or replace it with a different fix. If you replace it, `uv run --project kb python kg/build.py --graph econ --load-seed --reset` still loads.

**Not in scope:** the econ graph itself (stream 4).
