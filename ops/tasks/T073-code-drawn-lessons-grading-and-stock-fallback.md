---
id: T073
type: task
owner: product-lead
status: superseded
superseded_by: [T170]
stream: 1
feeds: []
assigned_by: product-lead
links: [R-043, R-044, R-045, R-139, R-140, R-158, T008, T052, T057]
updated: 2026-12-01
---
# T073: Code-drawn lessons, grading and stock fallback

> **Superseded on 2 Dec 2026 by [T170](T170-phase-l-board-runtime.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — [T008](T008-one-llm-gateway.md) scene generation/grade contract, [T052](T052-wire-the-engine-in-shadow.md) evidence and [T057](T057-adobe-cases-data-behind-the-plan.md) bank; frontend start date chosen by owner

**Rows:** R-043 R-044 R-045 R-139 R-140 R-158. **Proposed owner:** product-lead for Board delivery; tech-lead owns server generation/grade via T008, independent T055 checks.
- Goal/boundary: Board shows checks and lessons with known actions, not model-written executable UI. Existing `/mvp` stores scenes, has pointer and lint/fallback; sample grade or template compile is not server acceptance. Code compiles, validates, calculates and hides answer keys; model drafts allowable scene structure.
- Paths/base: `frontend/*` on selected `/mvp`; server assets/registry owned separately; T008 typed scene and T052 grade path, T057 released cards. Keep generator/cache budget explicit; live run needs tech-lead budget.
- Check B→F: compile ten stock scenes with lint and beat diffs; 50 labelled sentences ≥95% correct tags and pointer before word on capture; 20 generated lessons validate or fall back; planted wrong answer rejected, client bundle has no generated grade secrets. Gradable traversal/sort/probability/confusion-matrix views each have independent code test; deep-goal readiness audit and next 2 pre-generated, at least one per course family present, cached <300 ms. 18 tone templates and lint rejects prohibited reaction; human taste only when requested.
- Handoff: Mastery/UX. Flag stock/generated plus graded/cache/version evidence. Fallback stock paths/no paid generation; do not mark generated requirement passed.
