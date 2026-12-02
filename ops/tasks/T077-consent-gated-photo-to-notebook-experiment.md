---
id: T077
type: task
owner: null
status: superseded
superseded_by: [T175]
stream: 1
feeds: []
assigned_by: product-lead
links: [R-219, T075]
updated: 2026-12-01
---
# T077: Consent-gated photo-to-Notebook experiment

> **Superseded on 2 Dec 2026 by [T175](T175-phase-l-student-note-uploads.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — Parked unless product lead reopens; tech lead local/OCR/privacy; [T075](T075-persist-notes-without-leaking-content-into-proof.md) state

**Rows:** R-219. **Owner:** UNASSIGNED until product lead reopens parked work and tech lead approves local handling; not removed from scope.
- Goal/boundary: learn from a lawful Board/slide photo without proof or private-image export. Reuse T004 privacy follow-up and T075 tagged blocks; local parse assists, code checks consent, removes forbidden content and records exposure only.
- Paths/base: backend OCR/Notebook seam owned by assigned stream, UI only with product lead; no work on private inputs until consent/storage plan approved.
- Check B→F after decision: run 10 permitted board photos, no faces or exam paper, ≥8 correctly tagged. Plant an unsupported/acutely private synthetic input; reject before downstream requests, no proof or sensitive storage on decline, null skill fallback. Correct-skill photo saves to Notebook and may offer practice only.
- Handoff: Privacy/UX. Only aggregate output/fixture IDs, no source images in agent. Fallback synthetic non-photo tagging and redaction fixtures.
