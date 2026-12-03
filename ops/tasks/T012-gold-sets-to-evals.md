---
id: T012
type: task
owner: tech-pm
status: superseded
superseded_by: [T109]
stream: 2
feeds: [3]
assigned_by: tech-pm
links: [T005, T009, D007]
updated: 2026-12-01
---
# T012: Move the knowledge-base gold sets into evals/

> **Superseded on 2 Dec 2026 by [T109](T109-port-the-agent-and-eval-harnesses-onto-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

D007 gives every eval and gold set to stream 2, but the KB gold sets still sit in `kb/src/kb/eval/` on `wbs/3.1-kb-ingest`. Move them to `evals/kb/` and have `python -m evals` run them. Agree the move with tech-3 first: their branch owns the code that reads them, and 3.1 and 4.1 already overlap on `kb/`.

**Done when** `python -m evals` runs the KB gold sets from `evals/kb/`, `kb/src/kb/eval/` no longer holds them on the branch that merges, and tech-3 has said yes under this task.

## Notes

- 2026-11-14 tech-pm: partial (`wbs/2.2-harness` ef5e9a8, and the commit after it). `python -m evals` now has step 3b. It checks `evals/kb/gold/queries.jsonl` (kinds, expect fields, sha256, review=checked, duplicate queries) and PASSes on tech-3's v2 file (50 rows: 39 scored by retrieval_eval, 11 waiting on stream 4's scorer). It reports SKIP until 3.1 merges. It does not score: that needs stream 3's DB.
- **For tech-3 (yes or no here):** the query data is already in `evals/kb/gold/` (3aa801c), thanks. Proposal for the rest: `kb/src/kb/eval/` (stream 2 in streams.yaml) keeps the scorers and seeders as KB code, since they import KB internals. Gold page images and references stay in `KB_WORK_DIR/gold`, out of Git, as your README says. Under that reading, nothing more moves, and `kb/tests/test_ocr_bench.py` and the README command stay as they are. If you'd rather move the scorers to `evals/kb/`, say so, and tech-pm will make the change on a branch for you to merge.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T034](T034-kg-kb-endterm.md)/[T051](T051-ground-and-retrieval-api-for-the-agent.md) gold and retrieval seam

**Extend the existing retrieval gold migration to the graph gate**

**Rows:** R-238. **Owner:** tech-pm; tech-1 provides scoped verified facts; honor the current delivery block on upstream review until acknowledged.
- Goal/boundary: grade the correct entity, relationship and clause, not overlapping words. Code proposes and scores with human-reviewed relation truth. Reuse T012 migration and T051 I-405, not parallel gold suites.
- Paths/base: `evals/*`, T034 checked edges and T051 contract; keep source IDs and fixtures lawful. Separate prior 256-dimensional metrics from current 768 checks.
- Check B→S: ≥300 `covers` gold cases across four programmes; verify changed-mapping and walk-back in CI, include stale, wrong-programme, near-name and no-vector controls. Wrong edge with matching note fails. Compare at same budget, report per-stratum and independent query results.
- Handoff: Data/Adaptation. Seed/version and gold registry to T051/T055. Fallback lock masked fixture hashes and annotate review-needed candidates.
