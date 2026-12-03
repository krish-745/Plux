---
id: T071
type: task
owner: tech-1
status: open
stream: 4
feeds: []
assigned_by: product-lead
links: [R-165, R-191, R-199, T034, T041, T057]
updated: 2026-12-01
---
# T071: Historical paper signals and sourced practice

**Acceptance dependencies:** [T034](T034-kg-kb-endterm.md), [T041](T041-deep-goal-source-map-collection.md), [T057](T057-adobe-cases-data-behind-the-plan.md).

**Rows:** R-165 R-191 R-199. **Accountable owner:** tech-1; source review tech-3, product lead owns display.
- Goal/boundary: practice reflects actual exam format without copying restricted paper text; code computes counts and evidence windows, humans verify sample tags. Reuse T034/T041 and timed mock fixtures, classify generated items honestly.
- Paths/base: `kg/*`, `bank/*`, `seed_data/*`; T057 licensed items, T068 real dates, tech-2 uses marks in T070. Never fetch/ingest link-only materials into provider context.
- Check B→S→F: ≥3 dated permitted papers yields n/m; no dated/matching papers yields no badge; human sample ≥18/20 tags. Predict newest held-out paper from top 5 older topics on each of 3 courses; test ≥half marks coverage per stated spike, report variance. Match format and origin in practice, do not accept a lookalike bad tag or a fabricated date; enable “Mock this paper” only with valid inputs.
- Handoff: Data/Personalisation. Permission and coverage manifest, fixtures and signoff. Fallback synthetic historical-papers control plus unavailable-source state.

## v34 academic recovery handoff

Start with the objective unverified-key queue from T034, then route key-only items and missing figures to their specific fixes. Keep exam year, item locator, source hash and rights attached to each published item. For GATE, check the already replayed original draft forms against the judged bank and normal student entry point. Report source-linked historical paper coverage and verified practice coverage as separate counts.
