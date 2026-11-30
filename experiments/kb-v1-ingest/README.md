# kb v1 ingest (stream 3, parked 2026-11-30)

The first knowledge-base build from `wbs/3.1-kb-ingest`: inventory, OCR route (text layer, Chandra, RapidOCR), the
`documents` / `document_pages` / `reviews` tables, the catalogue (migration 002) and a page-chunk retrieval index with
`vector(384)` (migration 003, `retrieval.py`).

It was moved out of `kb/` when 3.1 aligned with tech-1's 4.1 schema. tech-1 had already dropped the catalogue,
retrieval and page tables on 4.1 (`4e1e45b`, 2026-11-14): the app reads only `documents` and the `kg_*` tables
(`kb/migrations/001`, `004`-`013`), searched by `kb/src/kb/retrieve.py`. Nothing in `prototype/` read `chunks`.

Kept for its OCR and inventory code, which tech-1's `pipeline/` can still draw on. It no longer imports as the `kb`
package: `pyproject.toml`, `uv.lock` and `Dockerfile.age-pgvector` are the 3.1 versions, kept so it can be rebuilt.
`kb.load` (4.1's documents loader) comes back with the `pipeline/` merge, because it needs `pipeline/codes.py`.
