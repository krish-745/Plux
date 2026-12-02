---
id: T070
type: task
owner: tech-2
status: superseded
superseded_by: [T138]
stream: 5
feeds: []
assigned_by: product-lead
links: [R-231, R-232, R-243, T034, T047, T052]
updated: 2026-12-01
---
# T070: Checked graph routes, walk-back and exam ordering

> **Superseded on 2 Dec 2026 by [T138](T138-checked-routes-walk-back-and-exam-order.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — [T034](T034-kg-kb-endterm.md) G-EDGE reviewed, [T047](T047-build-item-families.md) signals, [T052](T052-wire-the-engine-in-shadow.md) proof, [T071](T071-historical-paper-signals-and-sourced-practice.md) marks only for mark-specific path

**Rows:** R-231 R-232 R-243. **Proposed owner:** tech-2; graph data via tech-1, agent `explain_path` via T050, visible UI via product lead.
- Goal/boundary: use graph value students can verify. Reuse checked `requires` and `tests` maps, prefer deterministic ordering. No model invents edge or marks.
- Paths/base: active planner/validator stream 5; T034 G-EDGE, T047 signals, T052 and T071; schema to T065/T080. Block graph-driven offers when G-EDGE is not signed.
- Check S→F: Dijkstra misses twice and picks weakest unproven direct prerequisite, no proven/distant/proposed one; equal gaps order by valid direct dependent count; two verified courses count shared proof once and identify both; exam order follows verified marks, no-paper route retains ordinary order. Counterexample edge bypass must return gated.
- Handoff: Adaptation. Fixture IDs, preserve/ordering reasons, route and guard for views. Fallback write replay over an approved synthetic graph without enabling product gate.
