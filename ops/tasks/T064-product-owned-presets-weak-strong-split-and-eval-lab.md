---
id: T064
type: task
owner: product-lead
status: superseded
superseded_by: [T164]
stream: 1
feeds: []
assigned_by: product-lead
links: [R-053, T055, T058, T059]
updated: 2026-12-01
---
# T064: Product-owned presets, weak/strong split and Eval Lab

> **Superseded on 2 Dec 2026 by [T164](T164-admin-and-eval-lab-reads-the-bundle.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — [T059](T059-adobe-cases-eight-case-suite-and-split-screen.md) API replay, [T055](T055-eval-lab-admin-and-blocking-evals.md)/presets, [T058](T058-adobe-cases-explanations-and-infeasible-reply.md) words; chosen /mvp storefront and concrete integration slot

**Rows:** R-053. **Proposed owner:** product-lead; tech-pm supplies result schemas/evidence, no split-screen assignment to them.
- Goal/boundary: show actual before/after from the same saved baseline and trusted reason, not sample math. Reuse `/mvp` Admin panels and `adminLab` sample tests; only persisted results can close this.
- Paths/base: `frontend/*`, selected integration point; T055 admin data, T056–T059 eight outcomes, T054 endpoint examples; T042 timeline and T087 receipts. Product lead confirms original six vs eight preset relationship, variant and start date.
- Check F: run all eight judge presets from snapshots each in <1 min with status/diff/reason, stale and blocked states visible, cases 5/6 equal snapshot and target IDs; compare to runner. Live action labelled with undo; later real event makes unsafe undo fail without deleting it. Show eval runs/model grid/source-status metrics from handoff, not placeholders presented as results. Simulate a stale evidence hash and a forged sample verdict; neither passes.
- Handoff: UX/Adobe. Preset replay and outcome links to T093. Fallback read-only fixture view when product lead requests it; independent T059 closes on its own evidence.
