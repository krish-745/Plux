---
id: T018
type: task
owner: tech-pm
status: superseded
superseded_by: [T120]
stream: 2
feeds: [3, 4]
assigned_by: tech-pm
links: [D015, T012]
updated: 2026-12-01
---
# T018: Retrieval and OCR gold sets as Langfuse runs (D015)

> **Superseded on 2 Dec 2026 by [T120](T120-ground-on-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**What:**
- **Retrieval gold set:** once T012 has moved the gold sets to `evals/kb/`, the 50 retrieval gold queries become a Langfuse dataset.
- **Retrieval runs:** each run (sparse, dense, hybrid, and later the windowed-vector pilot) becomes a dataset run. Each query is one `retriever` observation scored with `recall_at_5`.
- **OCR gold pages:** each page gets a word-F1 score keyed by page hash. Page images and text never go to Langfuse.

**Done when:** keyword and hybrid search can be compared side by side in Langfuse on the same 39 scorable queries, and `python -m evals` still runs with tracing off.

## Notes

- 2026-11-14 tech-pm: code is in (`wbs/2.2-harness` 4cbcfbd, `evals/kb_runs.py`, 9 tests). `upload` puts the 39 scorable queries into dataset `kb-retrieval-gold` (hashes and pages only). `run sparse hybrid` makes one dataset run per mode, with a `retriever` observation and `recall_at_5` on each query, plus the run mean. `ocr <file>` scores word F1 and CER per gold page id. Tracing off: it prints what it would send and exits 0. Tested with a fake Langfuse client and a fake search. Not yet run for real: this laptop has no Langfuse keys, no KB database (Docker down) and no `kb` package. Left to do: run it once against Langfuse and stream 3's DB after 3.1 merges, and confirm keyword and hybrid show side by side.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T008](T008-one-llm-gateway.md) approved dev seam

**Keep per-suite tracing usable in dev, off in release**

**Rows:** R-174. **Owner:** tech-pm; T016/T017 path owners handle the gateway/runtime, tech lead approves any connected tracing.
- Goal/boundary: reproduce eval results without shipping connected telemetry. Reuse existing retrieval/OCR comparisons and D015; code emits redacted score results without private trace content.
- Paths/base: `evals/*` with approved dev tracing seam; T055 and T088 check release defaults, no change to shipped egress.
- Check B→F: two retrieval methods on the same gold set appear as labelled dev experiments in approved dev mode; no-key run produces local scored artifacts, all traces marked off/no external calls in release Compose. A planted user-text or token field must be redacted before exporting any dev record. No external tracing run without approval.
- Handoff: Engineering. Redacted dev score examples and no-egress receipt. Fallback fake trace collector in isolated dev and clear live-skip notice.
