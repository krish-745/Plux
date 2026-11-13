---
id: T018
type: task
owner: tech-pm
status: open
stream: 2
feeds: [3, 4]
assigned_by: tech-pm
links: [D015, T012]
updated: 2026-11-13
---
# T018: Retrieval and OCR gold sets as Langfuse runs (D015)

**What:**
- **Retrieval gold set:** once T012 has moved the gold sets to `evals/kb/`, the 50 retrieval gold queries become a Langfuse dataset.
- **Retrieval runs:** each run (sparse, dense, hybrid, and later the windowed-vector pilot) becomes a dataset run. Each query is one `retriever` observation scored with `recall_at_5`.
- **OCR gold pages:** each page gets a word-F1 score keyed by page hash. Page images and text never go to Langfuse.

**Done when:** keyword and hybrid search can be compared side by side in Langfuse on the same 39 scorable queries, and `python -m evals` still runs with tracing off.
