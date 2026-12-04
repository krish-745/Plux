---
id: T009
type: task
owner: tech-3
status: superseded
superseded_by: [T124]
stream: 3
feeds: [2, 4]
assigned_by: product-lead
links: [D007]
updated: 2026-11-11
---
# T009: One source registry and one catalogue path

> **Superseded on 2 Dec 2026 by [T124](T124-one-source-path-with-rights-checked.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

Three branches extract the same data: `wbs/3.2-site-scraper` (website: rules, minors, semester tables), `wbs/3.3-source-registry` (source notes) and `wbs/3.1-kb-ingest` (curriculum PDFs, inventory). Fold them into one pipeline under `kb/` with one source registry (sha256, licence, date) and one course record per code. Hand retrieval to stream 4 (T006), gold sets to stream 2 (T005), compose to stream 7.

**Done when** `scripts/overlap-check.sh` shows no stream-3 overlap, and each CSE course code has exactly one record with its sources.

## Note from tech-pm (2026-11-13)

Open electives are missing from the catalogue, including design-thinking, which Meher's 6.4 row and PRD 6.2 need. Without them, M-04 (every recommendation exists in the knowledge base) fails on that row. Details are under T005.
