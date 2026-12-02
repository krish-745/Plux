---
id: T067
type: task
owner: tech-2
status: superseded
superseded_by: [T137]
stream: 5
feeds: []
assigned_by: product-lead
links: [R-032, R-033, R-152, R-153, R-161, R-163, T046, T052]
updated: 2026-12-01
---
# T067: Daily review, calibration and weak-to-checked capture

> **Superseded on 2 Dec 2026 by [T137](T137-daily-review-and-calibration.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — [T052](T052-wire-the-engine-in-shadow.md)/[T046](T046-review-timing-fsrs-vs-irt-vs-fastk-vs-ladder.md) clock, [T075](T075-persist-notes-without-leaking-content-into-proof.md) and [T068](T068-calendar-exam-windows-and-offline-bookings.md) inputs; can start with stable fixtures without waiting for full UI

**Rows:** R-032 R-033 R-152 R-153 R-161 R-163. **Proposed owner:** tech-2; UI via product lead and T065, agent source/capture via stream 6.
- Goal/boundary: missed work and external learning surface as the next check without manufacturing proof. Reuse v1 scheduling and `/mvp` deck/Notebook affordances. Code chooses items, due time and evidence; model can draft teach-back wording.
- Paths/base: stream 5 schedule/selection, T052/T046, T075/T068, T034 source-labelled class mapping. T065 consumes a small deck contract.
- Check S→F: pinned clock gives 3–5 same student/day cards twice; right-swipe followed by a miss doesn't prove. Correct calibration at 20 and unchanged engine weight before 50; planned class 10:00→two mapped questions after 11:00; missing course mapping produces empty. Mark outside work or quick-capture skill: next deck checks it, stays weak until pass; artificial zero bank emits teach-back and cannot advance to Proven. Duplicate event and style-only twin unchanged.
- Handoff: Mastery/Adaptation. Seeded payloads and expected card IDs with signed clock, unlocks T065. Fallback run ladder with synthetic calendar and no mocked live metrics.
