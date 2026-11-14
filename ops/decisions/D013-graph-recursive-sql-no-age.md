---
id: D013
type: decision
date: 2026-11-13
owner: tech-1
status: agreed
source: I-401 (image size, AGE against recursive SQL), I-403 (graph query language); agreed with the tech lead on 2026-11-13
supersedes: D005
---

# D013: The skill graph lives in plain Postgres tables, queried with recursive SQL, without Apache AGE

**Decision:** the knowledge graph lives in ordinary Postgres 16 tables (`kg_nodes`, `kg_edges` and one table per kind of item; `kg/SCHEMA.md`, `kb/migrations/004_graph.sql`). Multi-hop queries, such as all prerequisites of a skill or every course a topic belongs to, are recursive SQL (`WITH RECURSIVE`). Apache AGE is not used. Postgres stays the one store, next to pgvector. D005's choice of Postgres over Neo4j still holds; only the AGE part is dropped.

**Why:**
- **Same answers, faster.** On the CSE graph, recursive SQL got all 30 prerequisite closures right, the same as AGE Cypher, at about 0.8 ms per query against about 21 ms (I-401).
- **Smaller image.** Without AGE, the Postgres image can be `pgvector/pgvector:pg16` with nothing added, about 0.6 GB against 3.2 GB for the current AGE build (I-401). This matters because the organisers' written answer counts the image toward the 5 GB limit.
- **No release-candidate risk.** The packaged AGE for PG16 is a release candidate (I-401).
- **Plain SQL is enough at our size and shape** (I-403). Foreign keys guard both ends of every edge, and the admin page and any SQL viewer read the tables directly.

**What we give up:** Cypher for exploring the graph, and graph tooling that expects AGE. If a later need is a pattern that recursive SQL cannot express, this is revisited.

**Consequences:**
- `kb/docker/postgres/Dockerfile` (stream 7) moves to the plain pgvector base without AGE.
- D003 says the database is outside the 5 GB limit so that AGE could stay. That reason no longer holds, and D003 itself is still open against the organisers' written answer.
- Nothing in streams 4, 5 or 6 may depend on AGE or Cypher.
