---
id: T083
type: task
owner: tech-lead
status: superseded
superseded_by: [T173]
stream: 6
feeds: []
assigned_by: product-lead
links: [R-108, R-109, R-215, R-253, R-356, R-371, T008, T040, T052]
updated: 2026-12-01
---
# T083: Grade open work and verify an external artifact

> **Superseded on 2 Dec 2026 by [T173](T173-phase-l-studio-and-open-work-marking.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — [T008](T008-one-llm-gateway.md) gateway, 50 approved labels per task type [T040](T040-deep-goal-content.md), typed evidence [T052](T052-wire-the-engine-in-shadow.md); [T039](T039-studio.md) task fixtures not UI closure

**Rows:** R-108 R-109 R-215 R-253 R-356 R-371. **Proposed owner:** tech-lead; tech-2 owns evidence weights from typed verdict; tech-pm and product lead supply independent labels/assessment.
- Goal/boundary: use code for known answers/numeric checks; model rubric scores stay within validated scale, abstain if uncertain, and don't grant broad proof. Reuse `04e` and Studio rubric; approve 0–3 vs 0–5 by task and Q-GRADEFLOOR before changing weight.
- Paths/base: stream 6 grading door in T054/T008; T040 50 labels/type, T039 controlled tasks, T052 event ledger; scope outside artifact/viva with product lead. No real work exported without consent and approved source policy.
- Check B→S→H: score same 150-word SOP/UPSC answer 3 times, per criterion differences >1 produce ungraded not zero; before κ ≥0.6 (and Studio ≥65% exact on 50 labels) no proof upgrade; Founder/Designer stretch judge ≥80% on held-out gold, not pooled across failed modalities. Wrong spreadsheet ignored despite attractive wording; external artifact weak until 90-sec M8 viva passes scoped checks, no all-card proof. No key, retry or malformed grade never double writes.
- Handoff: Mastery. Rubric/scale/version and human calibration report with caveats. Fallback deterministic tasks and synthetic grade failures with no live rubric proof.
