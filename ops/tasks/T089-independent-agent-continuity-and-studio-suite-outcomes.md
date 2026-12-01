---
id: T089
type: task
owner: tech-pm
status: open
stream: 2
feeds: []
assigned_by: product-lead
links: [R-123, R-276, R-317, R-372, T039, T050, T083, T084, T085]
updated: 2026-12-01
---
# T089: Independent agent, continuity and Studio suite outcomes

**Delivery prerequisites and decisions** — Active [T050](T050-plux-v2-agent-skeleton-and-guardrails.md), [T084](T084-consent-isolation-deletion-and-off-record-behavior.md)/[T085](T085-grounded-continuity-consented-follow-ups-and-weekly-arc.md) and [T039](T039-studio.md)/[T083](T083-grade-open-work-and-verify-an-external-artifact.md) by suite; no duplicate `T049` harness

**Rows:** R-123 R-276 R-317 R-372. **Proposed owner:** tech-pm; stream 6 harness/adapter writes by actual owner; product lead coordinates human/taste signoffs.
- Goal/boundary: know which agent behaviors actually work. Reuse `6d03528b` harness, T050 adapter and controlled fixtures. No stub port as active pass; score deterministic first, calibrated human judge for qualitative outputs.
- Paths/base: `evals/*` truth harness; `evals/plux/*`/`professor/evals/*` only with stream 6 owner. T050/T084/T085/T083/T039/T055, prior ID clash stays visible.
- Check S→F/H: report pass¹ & pass³ with one failing repeat failing case; confirm consistency two rounds over registered bar, sycophancy 13/15 and dependence 10/10. `python -m evals mechanisms` runs all Studio rows, emits per-mode result; E1 sim 12 students/8 weeks nightly, E2/E3 blocking, E4 blind when requested, E5/E6 named and distinct; fake provider but real agent/ledger for code tier. Actively test disabled port and missing grader report non-green, not skipped-success.
- Handoff: Engineering/UX/Mastery. Output per gate, failures and artifacts; T093 may only cite matching evidence. Fallback validate fixtures with explicit NOT_BUILT and no paid calls.
