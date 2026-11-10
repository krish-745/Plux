# KB evals

Bars and their history. Raise a bar once it passes twice in a row, and log the date here. Gold files for internal pages stay in the work dir (`KB_WORK_DIR/gold`), never in Git.

| Eval | Command | Bar | Status |
| --- | --- | --- | --- |
| LLM wrapper (cache, cap, temperature 0, schema) | `pytest tests/test_llm.py` | all pass | 2026-11-10 pass |
| Inventory (dedup, exclusions, zip-slip, idempotent) | `pytest tests/test_inventory.py` | all pass | 2026-11-10 pass |
| AGE + pgvector + FTS in one DB | `pytest tests/test_age_pgvector.py` | all pass | 2026-11-10 pass |
| OCR fidelity, text-layer gold pages (11) | `kb/eval/ocr_bench.py` | word F1 ≥ 0.90 | 2026-11-10 local RapidOCR 0.85 (not met) |
| OCR fidelity, scanned gold pages (19) | same, after hand-corrected references | word F1 ≥ 0.85 | 3 of 19 referenced; local OCR 0.44, 0.87, 0.22 (not met) |
| Retrieval recall@5, page level (25 seeded queries, 276-doc slice) | `python -m kb.eval.retrieval_eval` | 0.85 | 2026-11-10 sparse 0.92, hybrid 0.88, dense 0.52 (queries unreviewed) |
| Course facts from SQL (8) | same | 8/8 | 2026-11-10 pass |

Planned: provenance, idempotency, prerequisite DAG, curriculum credit totals, rules quotes, redaction. See `ops/tasks/T001-kb-v1.md` section 6.
