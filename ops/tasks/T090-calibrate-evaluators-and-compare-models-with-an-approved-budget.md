---
id: T090
type: task
owner: tech-pm
status: superseded
superseded_by: [T109]
stream: 2
feeds: []
assigned_by: product-lead
links: [R-171, R-172, R-173, T055]
updated: 2026-12-02
---
# T090: Calibrate evaluators and compare models with an approved budget

> **Superseded on 2 Dec 2026 by [T109](T109-port-the-agent-and-eval-harnesses-onto-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — [T055](T055-eval-lab-admin-and-blocking-evals.md) splits and baselines, labelled cases, tech lead exact spend/model approvals

**Rows:** R-171 R-172 R-173. **Proposed owner:** tech-pm; tech lead authorizes exact model IDs/efforts and run/cost cap; product lead signs human-use protocol.
- Goal/boundary: test better decision quality at a fixed budget, not more fluent sample output. Reuse T010/T055 baselines and shrinking harness; people calibrate model judges, code verifiers own hard gates. Do not send restricted cases.
- Paths/base: `evals/*` on pinned candidate, calls via T008 only; T040/T089 labels, final split sealed, T051/04g budget.
- Check B→S/H: record failing generated test, shrink to minimal fixture, add replay and verify planted violation still fails. κ ≥0.6 on ~50 labelled replies before model judge scores; uncalibrated score shows unavailable. On approved live budget/deterministic mock first, 12 cells × registered call types on equal budgets, quality/latency/cost and lift vs plain; unsupported modes reported not quietly substituted. Cap approved before first live run; same correct output under smaller/faster prompt is next target only.
- Handoff: Engineering. Versioned results with human provenance and costs; fallback fake/free harness + exact pending authorization, no claims from samples.

## Progress (tech-pm, 2026-12-02)

Prep built, before the agent and with zero spend. Branch `wbs/2.8-t090-judge-compare` (`9754747e`), stream 2 paths only:
- `evals/judge/`: label sheet (50-slot CSV, labeller role, never a name), Cohen's kappa, and a gate. A model judge's score shows UNAVAILABLE unless kappa >= 0.6 on >= 50 human labels; an undefined kappa or mismatched label sets also give UNAVAILABLE.
- `evals/compare/`: 3 models x 4 efforts = 12 cells x 6 call types (explain, hint, route, reply, side_question, admin_digest), equal budget per cell, lift vs plain and vs no-model. An unsupported cell is reported UNSUPPORTED and never swapped for another; a cell over its cap stops (STOPPED_CAP). Shrink and replay: a planted violation still fails, and a replay mismatch exits non-zero.
- Budget gate: `--live` refuses without `evals/compare/budget.approved.yaml`; the live provider is not wired yet.
- Checks: `python -m pytest evals/tests/test_judge_*.py evals/tests/test_compare_*.py -q` gives 49 passed. `python -m evals.compare --fake` writes `evals/out/compare/report.{json,md}` (72 rows, 12 cells, judge UNAVAILABLE with 0 labels).

**Needs the tech lead:** a yes or no on the spend cap in `evals/compare/BUDGET_REQUEST.md`. It asks for $8 for 11 cells (Sol/high kept for red-team use only), or $12 for all 12. These are estimates; no live token numbers exist yet.
**Waits on:** the real agent, real model ids (luna, terra and sol are placeholders), wiring the live provider through T008, and 50 human labels (the product lead signs off the labelling protocol).
Caveat: the last fixes were checked by tests only. The Codex reviewer had hit its limit.

**Review closed (tech-pm, 2026-12-02):** I read the last fixes (`0c8f944f`, `60b51ba0`, `9754747e`) myself in place of the Codex pass: 0 bugs, 49 tests pass. Note: one model label that no human used makes the gate UNAVAILABLE even at 59 of 60 agreement. That follows the spec ("mismatched label sets"). If the label set grows past two classes, a fixed label list in `labels.schema.json` would be the better check. That's the tech lead's call, and nothing waits on it.
