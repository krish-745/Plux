---
id: T068
type: task
owner: product-lead
status: superseded
superseded_by: [T174]
stream: 1
feeds: []
assigned_by: product-lead
links: [R-143, R-160, R-162, R-192, R-220, R-228, T033, T050, T056]
updated: 2026-12-01
---
# T068: Calendar, exam windows and offline bookings

> **Superseded on 2 Dec 2026 by [T174](T174-phase-l-milestone-scheduling.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — [T033](T033-minors-rules-online-credit.md) real dates, [T056](T056-adobe-cases-planner-and-engine-behaviour.md) calendar behavior, [T050](T050-plux-v2-agent-skeleton-and-guardrails.md) startup wording; [T067](T067-daily-review-calibration-and-weak-to-checked-capture.md) clock contract only

**Rows:** R-143 R-160 R-162 R-192 R-220 R-228. **Proposed owner:** product-lead; tech-2 supplies calendar effects, tech-3 sources verified inputs.
- Goal/boundary: help the student in the time they really have; code computes dates, session sizing, exports and quiet rules, model explains only what changed. Reuse `/mvp` exam display and verifiable T056 constraints.
- Paths/base: `frontend/*`; T033 dates, T056 and T067, T078, T050 startup line; no claimed synthetic date as source.
- Check F: compare exam date vs absent and before vs exam week; quiet packs/quests, Shaky prep prioritized, calendar freeze and keep-warm budget coherent after recurring meeting. Choose after-dinner moment, admin provenance and reminder; after 3 misses offer change not unilateral write. End session shows one booking; download `.ics`, import offline and follow deep link, no third-party request, no stray deadline on timezone or no-date fixture.
- Handoff: Adaptation/UX. Calendar fixture and typed fallback (no date means ask once). Fallback use synthetic dates for acceptance development only.
