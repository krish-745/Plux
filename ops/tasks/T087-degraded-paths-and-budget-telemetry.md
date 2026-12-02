---
id: T087
type: task
owner: null
status: superseded
superseded_by: [T156]
stream: 7
feeds: []
assigned_by: product-lead
links: [R-273, R-274, T008, T051, T054]
updated: 2026-12-01
---
# T087: Degraded paths and budget telemetry

> **Superseded on 2 Dec 2026 by [T156](T156-degraded-paths-and-budget-telemetry.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — Runtime role split; [T008](T008-one-llm-gateway.md), [T051](T051-ground-and-retrieval-api-for-the-agent.md), [T053](T053-speech-in-and-out.md) (voice if shipped), [T054](T054-contracts-freeze-and-daily-integration.md) pin

**Rows:** R-273 R-274. **Owner:** UNASSIGNED until runtime split is settled; tech-pm measures, tech lead and tech-3 propose owning seam.
- Goal/boundary: keep valid next actions under load or outage and report costs honestly. Reuse model door, `perf.py` and prototype eval tests; code records redacted typed timing and fallback, no model grades its own cost.
- Paths/base: stream 7 process/DB/speech exporters and stream 6 gateway by each owner; T008/T051/T053/T054, T055 egress and T064 cost view.
- Check S→F: independently force provider hang/429, no vectors, speech down and slow DB with remembered vs cold student; judge code-led/word-only/text/read-only statuses against 04g §6. No error dump nor stale result labelled fresh; core decisions still verify. Capture p50/p95, per-type and per active simulated day cost under pinned model and budget, cached vs fresh and empty-key evidence. Mutate telemetry sample (missing cost or secrets) and require explicit unknown or redaction, no made-up zero.
- Handoff: Engineering. Component outage/fallback matrix and redacted samples to T064/T062. Fallback prioritize no-key fake outage matrix pending model/run budget.
