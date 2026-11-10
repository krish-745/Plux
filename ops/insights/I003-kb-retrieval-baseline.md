---
id: I003
type: insight
date: 2026-11-10
owner: tech-3
task: T001 Phase 4 (baseline on a slice)
---

# Retrieval baseline on a slice

**Slice:** 276 documents (all CS courses, curricula, rules, and every document a gold query points to; no textbooks). That is 9,903 pages and 13,211 chunks, embedded with all-MiniLM-L6-v2 on CPU in 11 minutes.

**Queries:** 25 page-level (topic and exam-question), 7 rule queries and 8 course facts. All are auto-seeded from page text and not yet reviewed by a person.

| Mode | Recall@1 | Recall@5 | Recall@10 | MRR | Rules doc in top 5 | p50 latency |
| --- | --- | --- | --- | --- | --- | --- |
| Full-text (Postgres) | 0.80 | 0.92 | 0.92 | 0.85 | 7/7 | 4 ms |
| Dense (MiniLM, pgvector HNSW) | 0.28 | 0.52 | 0.60 | 0.38 | 6/7 | 7 ms |
| Hybrid (RRF) | 0.80 | 0.88 | 0.96 | 0.84 | 6/7 | 12 ms |

Course facts answered by SQL: 8/8.

**Reading**

- The seeded queries quote the page, which favours keyword search, so these numbers flatter full-text search.
- Dense alone is weak on this corpus. Pages are noisy (slides, OCR) and the queries are short.
- Hybrid recovers most of full-text's precision and finds more by rank 10 (0.96).
- Dense dropped from 0.80 (earlier, on a 1.5k-page corpus) to 0.52 here, so distractors hurt it a lot.

**Next**

- Write 20 paraphrased queries by hand. That is the real test of dense and hybrid.
- Try BGE-base or a reranker if dense stays weak.
- Index the full corpus once OCR finishes.
- Serve the embedding model behind LiteLLM (open item for the tech lead).
