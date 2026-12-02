---
id: T075
type: task
owner: product-lead
status: open
stream: 1
feeds: []
assigned_by: product-lead
links: [R-178, R-186, T050, T052, T067]
updated: 2026-12-01
---
# T075: Persist notes without leaking content into proof

**Acceptance dependencies:** [T050](T050-plux-v2-agent-skeleton-and-guardrails.md), [T052](T052-wire-the-engine-in-shadow.md), [T067](T067-daily-review-calibration-and-weak-to-checked-capture.md).

**Rows:** R-178–R-186. **Accountable owner:** product-lead; tech lead and tech-2 own persistence/proposal and evidence filters under their approved paths.
- Goal/boundary: save useful learning and replay it as practice. Reuse `8aaff527` Notebook scenes/deck/local draft logic but migrate/keep persistence only under approved policy. Code renders source IDs, deduplicates and orders; model drafts cited proposals only.
- Paths/base: `frontend/*`, T050 proposal and approved storage, T052 picker, T067; tech lead resolves cross-device, privacy boundary and seed gaps before backend assignment.
- Check F: save Board/scene, question, side reply, dock and free text, reload and play-check; five blocks/two courses ordering; lint rejects raw HTML/unvetted URL. Flag two mock questions, Save only after test; deck shows saved mistake once when due then fresh eligible sibling. “Merge notes” consent/diff/decline/undo, 18/20 valid proposals and zero uncited sentences; “Make me notes” weak skills first and honest no-note case. Local one-page export offline. Ten saves/read/retry can't move mastery, can't open Notebook during proof, answered item/exposed form never proof.
- Handoff: UX/Mastery/Privacy. Versioned block examples and no-evidence replay to T055. Fallback controlled local prototype tests labeled not integrated.
