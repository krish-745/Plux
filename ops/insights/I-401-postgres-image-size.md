---
id: I-401
type: insight
date: 2026-11-12
stream: 4
owner: tech-1
feeds: [6, 7]
links: [D003, D004, D005, T006]
---
# The Postgres image can drop from 3.22 GB to 626 MB, and AGE is optional at our size

**Question.** The organisers' written answer: the 5 GB limit covers the Docker image; only the data volume comes on top; no external database, data ships with the submission. D003 assumed the Postgres image is outside the limit. What does our Postgres image cost, can it be smaller, and does the smaller one still do what T006 needs?

**Setup.** 2026-11-12, Docker 29.9.3, linux/amd64. Both images run the same checks: the 5 existing tests (`kb/tests/test_load.py`, `kb/tests/test_age_pgvector.py`) and a spike that loads the real CSE graph (`kg/cse/out/graph.json`: 4,655 vertices, 7,570 edges) and compares every answer with a Python ground truth. Scripts and the slim Dockerfile: `kg/spikes/pg_image/` on `wbs/4.1-skill-graph` (`spike.py` loads and checks, `compare.py` times AGE against SQL, `recall.py` measures vector recall).

Slim Dockerfile (tested):

    FROM pgvector/pgvector:pg16
    RUN apt-get update \
     && apt-get install -y --no-install-recommends postgresql-16-age \
     && rm -rf /var/lib/apt/lists/*
    CMD ["postgres", "-c", "shared_preload_libraries=age"]

**Results**

| Check | Current (`kb/docker/postgres/Dockerfile`) | Slim |
| --- | --- | --- |
| Image size (`docker image ls`, uncompressed on disk) | **3.22 GB** | **626 MB** |
| PostgreSQL / OS | 16.15, Debian 12 | 16.15, Debian 12 |
| AGE / pgvector | 1.5.0 / 0.8.0 (compiled) | 1.6.0~rc0 / 0.8.7 (packages) |
| Existing 5 tests | 5 passed | 5 passed |
| Load CSE graph into AGE | 21.0 s, counts match | 14.7 s, counts match |
| Multi-hop prerequisites, AGE Cypher (the 30 deepest skills, chains up to 47) | 30/30 correct, 20.9 ms/query | 30/30 correct, 23.8 ms/query |
| Same 30 skills, recursive SQL (D004 option D) | 30/30 correct, 0.8 ms/query | 30/30 correct, 0.7 ms/query |
| One-hop: questions and notes per skill | 30/30 correct | 30/30 correct |
| HNSW on 5,000 `halfvec(384)` (10 MB) | built in 2.7 s | built in 1.2 s |
| Top-10 recall at `ef_search` 40 / 100 / 200 | 0.84 / 0.92 / 1.00 | 0.84 / 0.91 / 1.00 |
| Restart to ready | 2.6 s | 2.6 s (first start, empty volume: 2.4 s) |
| Data survives restart | not checked | yes |

Prerequisite timings (`compare.py`) are the median of 3 runs after a warm-up run that also checks correctness. Sizes are `docker image ls` on Docker 29.9.3, uncompressed; compressed download sizes on Docker Hub are smaller (base `apache/age` 566 MB, `pgvector/pgvector:pg16` 156 MB). The organisers did not say which they measure, so plan with the uncompressed figure.

**Why the current image is big.** The official `apache/age` image keeps its build toolchain: LLVM 16 and 19 dev packages (about 1 GB), gcc, and AGE's source in `/age` (93 MB). Our Dockerfile adds a 775 MB layer on top. None of it is needed at run time.

**Findings**
1. The slim image saves about 2.6 GB of the 5 GB with no difference in any check above.
2. Recursive SQL answers prerequisite paths correctly and about 30 times faster than AGE Cypher on the same 30 skills at CSE size. AGE is not needed for correctness or speed here; its remaining value is Cypher for multi-hop exploration (D004) and graph tooling.
3. Vector search needs `SET hnsw.ef_search = 100` or more; the default (40) missed 16% of true top-10 neighbours. Random vectors are a harder case than real note embeddings, so this is a worst case.
4. Startup (under 3 s) is far inside the PS's "a few minutes".

**Risks**
- AGE `1.6.0~rc0-2.pgdg12+1` is a release candidate. The checks above pass, but they cover our queries only.
- `pgvector/pgvector:pg16` is a moving tag. Pin a digest before submission.
- Graph names must be at least 3 characters (both versions).

**Recommendation (confidence: medium-high for size, medium for AGE).**
- Stream 7 switches `kb/docker/postgres/Dockerfile` to the slim version above, with the base pinned to a digest.
- D003 records the organisers' written answer and is revisited (its owner).
- Tech lead decides between: (a) keep AGE (D005) on the slim image, accepting the release candidate, or (b) drop AGE and use recursive SQL on the same base without the AGE line (image slightly smaller, no release-candidate risk, faster prerequisite queries, no Cypher).
- Untested third route for (a): a multi-stage build that compiles final AGE 1.5.0 on the slim base and copies only the built files. It would remove the release-candidate risk at about the same size.
- T006 sets `hnsw.ef_search` in `retrieval.py`.

**Not tested:** real note embeddings, all departments at once, graphs larger than CSE.
