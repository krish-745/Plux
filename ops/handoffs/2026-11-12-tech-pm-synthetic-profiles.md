---
date: 2026-11-12
handle: tech-pm
stream: 2
branch: wbs/2.1-synthetic-profiles
task: T005
feeds: [3, 4, 5, 6, 7]
---
# Handoff: 60 synthetic students built

## What changed
- `evals/students/` on `wbs/2.1-synthetic-profiles`: 60 generated students + 3 named (N01–N03 from
  `docs/product/students.md`), each with a visible profile and a hidden answer key. `generate.py` rebuilds
  them deterministically; `check.py` passes (edge cases true in the data, Appendix A personas, PS §4 spread,
  99% pairwise coverage, named students match the PRD, no labels in visible files). See its README.
- Labels (edge cases, group, anchor) live only in `hidden/`; the app must never read it.
- `evals/.gitattributes` keeps LF so the byte-for-byte determinism check passes on Windows.

## Half-done
- S001–S009 (interview anchors): only I001's traits are real; the rest is generated.
  Review against the persona file outside the repo; fix in `anchor_specs()`.
- Assumed values, all marked `assumed`: course codes from wbs/4.1@d279766 (unmerged), elective slots,
  credit headroom, 7.5 minor cut-off, 10-point grade scale.
- I001's dimensions and edge cases are still a proposal.

## Do first next time
1. Ask product-lead: 60 + 3 named (PRD, as built) or 3 inside the 60 (I001)?
2. Review S001–S009.
3. Continue T005: `evals/events.yaml` (PRD 8.5), the one-command harness, the CSE quality report.

## Open questions
- Count (above). Owner: product-lead.
