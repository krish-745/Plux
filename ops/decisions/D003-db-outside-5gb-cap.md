---
id: D003
type: decision
date: 2026-11-10
owner: tech-3
status: agreed by stream owner; written confirmation from the organisers still to be obtained
source: Adobe meeting, reported by tech-3 on 2026-11-10
supersedes: the image-size reading in D001 and the open item in D002
---

# D003: The database no longer counts towards the 5 GB image limit

**What changed:** in the latest meeting, Adobe said the 5 GB limit no longer applies to the database. The limit still applies to the rest of the system: the application code and every other image in the compose project.

**Drift to flag:** `docs/PS.md` section 6 still says "a total image size under 5 GB". Until the organisers confirm the change in writing, this decision governs our planning, but the PS text is unchanged. If the written rule differs from what was said in the meeting, the written rule wins and this decision is revisited.

**Consequences for T001**

- The Postgres image (PG16 + AGE + pgvector, 3.2 GB) is outside the budget, so Apache AGE stays and the recursive-CTE fallback is no longer needed.
- The full corpus can be indexed and stored in the database, including all chunks and vectors. The database size is not capped by the image limit.
- The embedding model, served behind LiteLLM, now competes only with application code for the 5 GB. That makes a CPU embedding container (all-MiniLM-L6-v2 or a larger BGE model) affordable.
- What ships is still a curated, anonymised subset (D001). A bigger database budget does not change the anonymity or licensing rules.

**Action:** ask the organisers to confirm the rule in writing, and record the reply here.
