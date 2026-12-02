---
id: T014
type: task
owner: tech-3
status: superseded
superseded_by: [T130]
stream: 7
feeds: [5]
assigned_by: tech-2
links: [T007, D010]
updated: 2026-11-13
---
# T014: Let plans carry half credits

> **Superseded on 2 Dec 2026 by [T130](T130-adobe-levers-on-the-base-service-path.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

`check(plan)` (T007, D010) can't take real courses. The plan schema stores credits as whole numbers, but 18 of the 61 CSE courses in stream 4's graph have half credits (for example 4.5). Building a plan item for one of them fails validation before the validator runs.

Where it breaks: `PlanItem.credits` and `TermSummary.credits` in `app/domain.py`, and `Course.credits` in `app/models.py`, are `int`. The ordinance's credit caps also come out as halves on the graph's scale (`experiments/prototype_1/ordinance.py`).

Suggested change: make those three fields decimals (`float` in the Pydantic models, `Numeric(4, 1)` in the table). Your call on the type.

**Done when** a `PlanItem` with `credits=4.5` validates, a stored course keeps 4.5, and `engine/tests/test_real_graph.py::test_plan_items_cannot_carry_real_half_credits` is flipped to expect success and passes (`.venv/bin/python -m pytest -q engine/tests tests`).

## Notes

- 2026-11-13 (tech-2): found while checking the engine contracts on the real graph (commit 3ded0e2 on `wbs/5.1-research`).
- 2026-11-13 (tech-2): filed by stream 5 for stream 7. If a lead must agree a cross-stream task first (team-ops), the tech lead confirms or reassigns here.
