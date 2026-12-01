---
id: T090
type: task
owner: tech-pm
status: open
stream: 2
feeds: []
assigned_by: product-lead
links: [R-171, R-172, R-173, T055]
updated: 2026-12-01
---
# T090: Calibrate evaluators and compare models with an approved budget

**Delivery prerequisites and decisions** — [T055](T055-eval-lab-admin-and-blocking-evals.md) splits and baselines, labelled cases, tech lead exact spend/model approvals

**Rows:** R-171 R-172 R-173. **Proposed owner:** tech-pm; tech lead authorizes exact model IDs/efforts and run/cost cap; product lead signs human-use protocol.
- Goal/boundary: test better decision quality at a fixed budget, not more fluent sample output. Reuse T010/T055 baselines and shrinking harness; people calibrate model judges, code verifiers own hard gates. Do not send restricted cases.
- Paths/base: `evals/*` on pinned candidate, calls via T008 only; T040/T089 labels, final split sealed, T051/04g budget.
- Check B→S/H: record failing generated test, shrink to minimal fixture, add replay and verify planted violation still fails. κ ≥0.6 on ~50 labelled replies before model judge scores; uncalibrated score shows unavailable. On approved live budget/deterministic mock first, 12 cells × registered call types on equal budgets, quality/latency/cost and lift vs plain; unsupported modes reported not quietly substituted. Cap approved before first live run; same correct output under smaller/faster prompt is next target only.
- Handoff: Engineering. Versioned results with human provenance and costs; fallback fake/free harness + exact pending authorization, no claims from samples.
