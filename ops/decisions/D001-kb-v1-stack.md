---
id: D001
type: decision
date: 2026-11-10
owner: tech-3
status: agreed by stream owner; tech lead to confirm items marked (TL)
---

# D001: Knowledge base V1 stack and scope

**Decided**

1. **Scope:** ingest the full `KB_V1_Data` dev corpus (deduplicated) into one database. Every file is inventoried, extracted, chunked and searchable. LLM-derived structure (skills, ALUs, question mappings) goes deepest on the target programmes first, per PS 2.1 ("one or two programmes in depth").
2. **Store:** PostgreSQL 16 as the single source of truth, with pgvector and full-text search. Apache AGE is a graph view materialised from relational edge tables. If AGE and pgvector can't share one image within a 1-day spike, the same edges are served by recursive CTEs. (TL)
3. **OCR:** text-layer pages are extracted locally (PyMuPDF), at no cost. Scanned pages go to the Chandra API first, by priority, under a hard cap of the $10 free credit. The rest go to a local OCR on the dev GPU. OCR is **build-time only** and never part of the runtime image (PS 5 and 6). (TL)
4. **LLM:** an OpenRouter free model or a Gemini API key, always called through LiteLLM with config from env vars, for build-time extraction. The model we tune on is named in `.env.example`.
5. **Embeddings:** a local open-licence model served through LiteLLM. Choose between a small model and BGE-M3 on measured recall and the runtime image size. (TL: query-time embedding must run CPU-only inside compose.)

**Why:** one process holds the truth, provenance and both indexes; the graph is rebuildable from it. The $10 OCR credit and free-tier LLM quotas can't cover the full corpus, so paid or limited calls go only where text extraction fails or where judgement is needed.

**Consequences**

- Institute material is sent to Chandra and the LLM provider for the dev corpus, with the stream owner's authorisation. Personal documents (CVs, cover letters, student-authored reports) are excluded first.
- What ships is a curated, anonymised subset that passes `scripts/anonymity-check.sh`. The product lead approves which files ship.

**Plan:** `ops/tasks/T001-kb-v1.md`.
