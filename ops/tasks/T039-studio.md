---
id: T039
type: task
owner: product-lead
status: superseded
superseded_by: [T173]
stream: 1
feeds: [6, 7, 5]
assigned_by: product-lead
links: [R-355, R-356, R-357, R-359, R-360, R-361, R-364, STU-01]
updated: 2026-12-01
---
# T039: Studio, where students make things

> **Superseded on 2 Dec 2026 by [T173](T173-phase-l-studio-and-open-work-marking.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** design, founder, quant reasoning and UPSC mains can't be proven by multiple choice. Studio lets students make and fix real artefacts, and grades what it can with code (`03g`).

**Do:**
1. Add a Studio tab in Arena with five workspaces:
   - **Canvas:** our own components plus colour and type tokens. Live measures for contrast, target size, grid and alignment.
   - **Pad:** sectioned text with a word count and structure detection.
   - **Sheet:** a small spreadsheet whose formulas code recomputes.
   - **Talk:** reuses M5 and M6.
   - **Game:** a market-making round and the 80-in-8 sprint.
2. The report card (STU-05): every code check with its place on the artefact, the rubric status (Practised or Counts), one next step. It saves to the Notebook.
3. Graders: planted-list matching (M13, M17 part 1); the hidden-fact customer (M17 part 2); scripted AX runs on our own agent harness (M15). Everything else is rubric-graded and stays Practised until its κ gate passes (R-356).
4. Everything works offline. Screens are drawn from JSON specs, never model HTML.

**Done when:** the `03g` §6 evals pass for M12, M13, M15, M16, M17, M20 and M21. Each workspace opens a seeded task in the judged build.

Load `design`, `ui-craft` and `copy-voice` before building.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T040](T040-deep-goal-content.md) content packs and [T083](T083-grade-open-work-and-verify-an-external-artifact.md) grade seam (known-answer fixtures can start independently)

**Studio workspaces and checked tasks**

**Rows:** R-355 R-357 R-358 R-359 R-360 R-361 R-362 R-364. **Owner:** product-lead; runtime/engine graders owned via T083; content via T040; verification via T089.
- Goal/boundary: practise and demonstrate the skill appropriate to each goal; preserve Arena surface. Reuse available UI prototypes and M12–M23 task definitions, not their sample grades. Check known outcomes in code; model judges open work only within approved rubric.
- Paths/base: `frontend/*`, product-approved `/mvp`, T040 packs/T034 goal IDs; no automatic Wires edits. Each workspace is a separately gated handoff.
- Check F: each of Canvas, Pad, Sheet, Talk, Game opens a seeded task offline with evidence at the location in the artifact. Validate M12 on 30 planted screens; M13 match ≥0.9 on 100 labels; M14 flow controls (include even though no standalone R-row); M15 separates 10/10 good/bad scripts; M16 recomputes every cell and flags missing assumptions; M17 good vs pitching pass³; M18 compares 20 decisions against expert answers; M19 stays Practised; M20 is deterministic with skill ordering; Quant M21/M22 and UPSC M23 can consume T034/ T083 contracts. A bad rubric, missing cell, or matched superficial issue must not upgrade evidence.
- Handoff: Mastery/UX. Workspace-level replay and grading label; unblock full Designer/Founder/Quant journeys only when their depth is verified, otherwise report partial. Fallback: one offline seeded workspace from agreed code-checkable tasks.
