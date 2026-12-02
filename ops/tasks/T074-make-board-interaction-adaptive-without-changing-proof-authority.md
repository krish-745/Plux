---
id: T074
type: task
owner: product-lead
status: superseded
superseded_by: [T170]
stream: 1
feeds: []
assigned_by: product-lead
links: [R-202, R-223, R-224, T050, T052, T073]
updated: 2026-12-01
---
# T074: Make Board interaction adaptive without changing proof authority

> **Superseded on 2 Dec 2026 by [T170](T170-phase-l-board-runtime.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — [T073](T073-code-drawn-lessons-grading-and-stock-fallback.md) verified stock/renderer, [T050](T050-plux-v2-agent-skeleton-and-guardrails.md) tool context, [T052](T052-wire-the-engine-in-shadow.md) scope proof, M11 approval

**Rows:** R-202 R-223 R-224. **Proposed owner:** product-lead; tech-lead owns tool integration; approvals on planted mistake semantics.
- Goal/boundary: ask about a node, catch a deliberate error, and hear less when established. Reuse checked Board commands from T073 and T050 typed context; code controls focus, error/correction path and evidence.
- Paths/base: `frontend/*`; no design choice in this ticket; T073/T052 exact checked policy. Tech lead/product lead authorize M11 landed scope.
- Check F: click one of two visually similar nodes and ask what it is; answer targets correct ID and source; no selection asks clarification. A seeded checked mistake visibly resolves before the end even if student misses; only eligible catch logs M11 evidence. At Intermediate no unsolicited narration except miss/request, lower-level control still helps; generated false key can't pose as intentional mistake.
- Handoff: UX/Mastery. Per-beat trace with success/empty/offline examples. Fallback demonstrate only safety/selection protocol with stock scenes.
