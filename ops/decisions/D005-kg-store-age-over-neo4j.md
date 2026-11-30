---
id: D005
type: decision
date: 2026-11-11
owner: tech lead
status: superseded by D013 (2026-11-13): AGE is dropped; Postgres over Neo4j still holds
source: KG store comparison against docs/PS.md, session on 2026-11-11
confirms: D003, D004 storage split
---

# D005: Store the KG in Apache AGE on Postgres, not Neo4j

**Decision:** the knowledge graph lives in PostgreSQL 16 with Apache AGE, next to pgvector and the relational tables. We do not add Neo4j. This still holds at CS-department scale (about 6,500 nodes and 14,000 edges): both stores answer multi-hop prerequisite queries in milliseconds at that size, so speed doesn't decide it.

**Why:** the PS scores how easily judges can see and edit the data, and that favours a single store (`docs/PS.md` section 6, rubric "Data & Knowledge Base" 15%).

| Use case (PS) | Better | Reason |
| --- | --- | --- |
| Bundled DB viewer (§6, Adminer as an example) | AGE | Adminer, pgAdmin and CloudBeaver all work; Neo4j Browser needs Cypher |
| Admin page or API for profiles, scores, courses (§6) | AGE | One backend, one store |
| Edits trigger re-processing immediately (§6) | AGE | Same transaction or a trigger; Neo4j needs cross-store sync that can drift |
| Seed CSV/JSON and reset (§6) | AGE | One loader, one reset |
| Single command start, CPU-only (§6) | AGE | No extra JVM container |
| No outbound calls, licence | AGE | Nothing phones home; Apache 2.0 vs GPLv3 or commercial |
| Eligibility, credit limits, CGPA rules (§2, §5) | AGE | Plain SQL |
| Skill coverage, plan verification (§2, §4) | AGE | Checks run against one store |
| Traceable to source (§2, rubric) | AGE | Provenance joins directly to document, page and chunk tables |
| RAG over notes and student memory (§3) | AGE | pgvector and history sit in the same database |
| README "where each kind of data lives" (§6) | AGE | "Everything is in Postgres" |
| Prerequisite paths (§2) | Neo4j | Native Cypher reads more cleanly; speed is equal at this size |
| Graph visuals for the demo video and Q&A | Neo4j | Browser and Bloom work out of the box |
| Graph algorithms | Tie | NetworkX is enough at this size (D004) |

**Cost we accept:** rougher Cypher tooling, plus no built-in graph view.

**Mitigation:** render the AGE subgraph in the frontend (Cytoscape.js or vis-network, bundled locally with no CDN, because of the egress rule in PS section 6).

**Revisit if:** the graph grows by orders of magnitude, or the organisers drop the database-viewer and data-control requirements.
