---
id: I-403
type: insight
date: 2026-11-12
stream: 4
owner: tech-1
feeds: [5, 6, 7]
links: [D004, D005, I-401, T006]
---
# Stream 4 queries the skill graph with recursive SQL, not AGE Cypher or the ISO graph standards

**Outcome (2026-11-12, tech-1, stream 4 owner).** We use recursive SQL on plain Postgres tables. This drops AGE, which D005 chose, so D005 needs the tech lead's yes before it is updated; until then, T006 builds nothing that depends on AGE.

**Question.** For skill-graph traversals (prerequisite chains, coverage), should we query with recursive SQL, with Cypher through Apache AGE, or with the new ISO graph standards (GQL, SQL/PGQ)? Which is the most current choice, and what would the standards cost us?

**Method.** A desk comparison in one session, built on I-401's measurements. No new benchmark. Facts marked *(unverified)* come from memory and were not checked online.

## The three options

- **Recursive SQL**: `WITH RECURSIVE` over `kg_edges`. SQL:1999, core Postgres.
- **Cypher through Apache AGE**: openCypher inside Postgres (D005).
- **ISO graph standards**: **GQL** (ISO/IEC 39075, 2024), a standalone graph language, and **SQL/PGQ** (SQL:2023 part 16), which adds `GRAPH_TABLE (... MATCH ...)` to SQL. Cypher was the main source of GQL's syntax, but AGE's openCypher is neither GQL nor SQL/PGQ.

The same query (all prerequisites of a skill, any depth) in recursive SQL and SQL/PGQ:

```sql
-- Recursive SQL (PG 16 today)
WITH RECURSIVE pre(id) AS (
  SELECT dst FROM kg_edges WHERE src = 'skill.x' AND type = 'requires'
  UNION
  SELECT e.dst FROM kg_edges e JOIN pre p ON e.src = p.id AND e.type = 'requires'
)
SELECT id FROM pre;

-- SQL/PGQ (SQL:2023 part 16)
CREATE PROPERTY GRAPH kg
  VERTEX TABLES (kg_nodes KEY (id) LABEL node)
  EDGE TABLES (kg_edges KEY (src, dst, type)
    SOURCE KEY (src) REFERENCES kg_nodes (id)
    DESTINATION KEY (dst) REFERENCES kg_nodes (id)
    LABEL requires);   -- simplified: the real one filters type = 'requires', e.g. through a view

SELECT * FROM GRAPH_TABLE (kg
  MATCH (a WHERE a.id = 'skill.x') -[IS requires]->{1,} (b)
  COLUMNS (b.id));
```

## Recursive SQL vs AGE Cypher

| | Recursive SQL | AGE Cypher |
| --- | --- | --- |
| Prerequisite query at CSE size (I-401) | 0.7 ms, 30/30 correct | 23.8 ms, 30/30 correct |
| Release risk | None, core Postgres | Slim image only has `1.6.0~rc0`; otherwise a 3.22 GB image or our own build |
| Data copies | One: `kg_edges` is the graph | Two: tables plus the AGE graph, rebuilt after each load; admin edits can drift |
| DB viewer (PS §6) | Plain tables | AGE's internal tables are hard to read in Adminer |
| Joins to pgvector, documents, students | Native | `cypher()` calls wrapped and cast from `agtype` |
| Multi-hop readability | Verbose | Short: `(a)-[:REQUIRES*]->(b)` |
| LLM writing queries | Very good | Good (most GraphRAG examples use Cypher) |
| Pitch | "Plain Postgres" | "Graph database" |

## Recursive SQL vs the ISO standards

| | Recursive SQL | SQL/PGQ / GQL |
| --- | --- | --- |
| Runs on our PG 16 | Yes | No |
| Postgres support | Core | SQL/PGQ: a patch in development; whether PG 19 shipped it is *(unverified)*. GQL: not planned for Postgres |
| Storage | Plain tables | SQL/PGQ: a graph defined over plain tables, no copy. GQL: usually a native graph store |
| Unbounded depth (our chains reach 47) | Yes | In the standard, yes; implementations vary, and early PG patches lacked variable-length paths *(unverified)* |
| Cycles, shortest path, returning the path | `CYCLE` clause (PG 14+); the rest by hand | Built in: `TRAIL`/`ACYCLIC`/`SIMPLE`, `ANY SHORTEST`, path variables |
| Joins to the rest of our data | Native | SQL/PGQ: native (`GRAPH_TABLE` sits in `FROM`). GQL: none |
| Speed | 0.7 ms (I-401) | Not measured; SQL/PGQ usually compiles to the same recursive joins |
| LLM writing queries | Very good | Fair: newer syntax, less training data |
| Pitch | "Plain Postgres" | "ISO graph standard" |

## What leaving Postgres for the standards would mean

| Option | Language | Fit with the PS | Cost to us |
| --- | --- | --- | --- |
| Postgres 19, if SQL/PGQ shipped *(unverified)* | SQL/PGQ | Yes | Nearly none: new image, add `CREATE PROPERTY GRAPH` |
| Oracle Database 23ai Free | SQL/PGQ, plus built-in vectors | Local Docker; proprietary licence; free edition caps of about 2 CPU, 2 GB RAM, 12 GB data *(unverified)*; image of several GB hurts the 5 GB budget | Rewrite migrations 001-003, `retrieval.py`, `load.py`; lose pgvector and the simple Adminer story |
| DuckDB + `duckpgq` | SQL/PGQ | Embedded and small; the extension must be bundled (it downloads at install by default, which breaks the egress rule); unbounded paths *(unverified)* | Not a server, one writer, weak for admin edits; vectors only through experimental `vss`; rewrite `kb/` |
| Neo4j | Cypher, moving toward GQL | GPLv3 Community, JVM | Rejected in D005: two stores, sync, viewer story |
| TuGraph | Claims ISO GQL *(depth unverified)* | Apache 2.0, local Docker | Small community and little LLM knowledge; separate store from vectors and student data |
| NebulaGraph 5 | GQL mainly in enterprise *(unverified)* | Heavy for 5k nodes | Two stores |
| Spanner Graph, Fabric graph, Neptune, Ultipa | GQL or near it | No: cloud or commercial, breaks the no-outbound and local-run rules | n/a |

## Findings

1. No option is "the 2026 frontier" today on our stack. The frontier is the ISO standards (GQL, SQL/PGQ), and neither runs on PG 16.
2. Every route to them outside Postgres undoes D005 (one store, Adminer, pgvector next to the graph, stream 3's `kb/` code) to replace a 0.7 ms query that already works.
3. SQL/PGQ queries plain vertex and edge tables. `kg_nodes` and `kg_edges` in the T006 schema draft (`kg/SCHEMA.md`) already have that shape, so moving to it later needs no data change.

## What we do

- The graph lives in plain `kg_nodes` and `kg_edges` tables. There is no AGE graph to rebuild after a load.
- Traversals are recursive SQL inside SQL functions (for example `prereqs(skill_id)`), so callers in streams 5 and 6 never see the query language. Cycles are guarded with the `CYCLE` clause.
- The Postgres image is the slim `pgvector/pgvector:pg16` base from I-401 without the AGE line: no release candidate, slightly smaller (stream 7).
- `kg/SCHEMA.md`'s AGE section and `kb/tests/test_age_pgvector.py` follow once the tech lead agrees to change D005.
- If a shippable Postgres gains SQL/PGQ before 6 Dec, we may add `CREATE PROPERTY GRAPH` over the same tables and swap the function bodies. Callers don't change.

**What we give up:** Cypher's short multi-hop syntax and the "graph database" line in the pitch. The graph picture was always going to be drawn in the frontend (D005).

**Not checked:** PG 19 SQL/PGQ status and whether it supports `{1,}`; Oracle Free limits and image size; `duckpgq` unbounded paths; TuGraph and NebulaGraph GQL depth. None of them changes the outcome; only the first matters, for the optional SQL/PGQ step.
