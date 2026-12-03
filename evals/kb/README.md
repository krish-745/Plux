# KB evals

Bars and their history. Raise a bar once it passes twice in a row, and log the date here. Gold page images and reference transcriptions stay in the work dir (`KB_WORK_DIR/gold`), never in Git. The retrieval gold queries are in Git at `evals/kb/gold/queries.jsonl` (v2, 50 rows, 2026-11-13). Each row holds a query, file hashes and page numbers; `seed_query` keeps the original auto-generated line (one short line from the page). `retrieval_eval.py` scores the `topic`, `pyq_topic`, `rule` and `course_fact` kinds (39 rows); `multi_page`, `summarise_module` and `rule_unanswerable` (11 rows) need scorer support from stream 4.

| Eval | Command | Bar | Status |
| --- | --- | --- | --- |
| LLM wrapper (cache, cap, temperature 0, schema) | `pytest tests/test_llm.py` | all pass | 2026-11-10 pass |
| Inventory (dedup, exclusions, zip-slip, idempotent) | `pytest tests/test_inventory.py` | all pass | 2026-11-10 pass |
| AGE + pgvector + FTS in one DB | `pytest tests/test_age_pgvector.py` | all pass | 2026-11-10 pass |
| OCR fidelity, text-layer gold pages (11, gold v2) | `kb/eval/ocr_bench.py` | word F1 ≥ 0.90 | 2026-11-10 local RapidOCR 0.85 (not met); 2026-11-13 gold v2, Chandra fast 0.977 against checked references (met once; raw text layer was wrong on 7 of 11, see I002 v2) |
| OCR fidelity, scanned gold pages (14, gold v2) | same, after checked references | word F1 ≥ 0.85 | 2026-11-13 Chandra fast 0.974 on 14 agent-checked references (met once); RapidOCR not rerun |
| Retrieval recall@5, page level (25 seeded queries, 276-doc slice) | `python -m kb.eval.retrieval_eval` | 0.85 | 2026-11-10 sparse 0.92, hybrid 0.88, dense 0.52 (queries unreviewed) |
| Course facts from SQL (8) | same | 8/8 | 2026-11-10 pass |

Planned: provenance, idempotency, prerequisite DAG, curriculum credit totals, rules quotes, redaction. See `ops/tasks/T001-kb-v1.md` section 6.
