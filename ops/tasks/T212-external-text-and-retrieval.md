---
id: T212
type: task
owner: product-lead
status: open
stream: 4
approver: tech-lead
links: [T030, T211, T216, T220, DSY-01, 03g]
assigned_by: product-lead
updated: 2026-12-03
---
# T212: Text for external files, chunked and retrievable with citations

Run by: ext_orch

**Why:** no external file's text was ever loaded. Retrieval indexes only resource titles and summaries (`kb/migrations/013_vectors.sql:43-54`, `kg/load_pg.py:304-321`), so goals with no course notes (Founder, Designer, Quant, UPSC) can't be answered from their own reading (gap report 2026-12-03, gap 1).

**Do:**
1. Extract text locally (pdftotext or PyMuPDF; wiki, md, html and rst read as text), streaming members from the zips. No outside call. Measured 3 Dec: 6,259 of 6,675 first-zip PDFs are digital; the V2 zip's 2,890 PDFs get the same check.
2. Chunk by page and section; tag each chunk with the source's skill ids (from `covers` and the V2 `skills` column mapped to graph ids); provenance `external`, citation `(source_id, page)`.
3. Load chunks into the same retrieval index as course notes with a `provenance` field; `link`-status sources get no text.
4. Machine limits (3 Dec): one CPU-heavy job at a time, 2 processes, < 3 GB new disk; write text and JSON only.
5. Exam, pset and their solutions are extracted locally only and never sent to any outside service (no LLM tagging on them without the product lead's clear).

**Selection rule (product lead, 3 Dec):** add a file only if it passes the five tests in the gap report §7 (PRD need, fills a gap, best per skill, no near-duplicate, earns its place on the retrieval gold set and bank-linking eval before and after each batch). Skipped files stay in the zips.

**Check first:** add external cases to `evals/retrieval_port/gold_v2.jsonl` (≥ 10 each for Founder, Designer, Quant, UPSC), each naming the expected source and page; `evals/retrieval_port/check_gold.py` passes them.

**Done when:** retrieval returns external chunks with a (file, page) citation for a no-notes goal, the new gold cases pass, and T210 shows "text indexed" per graph. Whether Plux may *answer* from them is T220.
