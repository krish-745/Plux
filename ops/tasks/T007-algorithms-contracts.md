---
id: T007
type: task
owner: tech-2
status: superseded
superseded_by: [T138]
stream: 5
feeds: [4, 6, 7]
assigned_by: product-lead
links: [D007]
updated: 2026-11-11
---
# T007: Propose how skills roll up to cards, and the engine's interfaces

> **Superseded on 2 Dec 2026 by [T138](T138-checked-routes-walk-back-and-exam-order.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

The graph has hundreds of leaf skills; `docs/product.md` has about 35 journey cards. Propose the mapping (default: a card groups leaf skills, evidence is recorded per leaf skill and rolled up, the bar sits on the card). Define `check(plan)`, `next_step(student, minutes)` and `diagnose(card)` signatures with tests on two of the three students. Work on `wbs/5.1-research`.

**Done when** The mapping and interfaces are in `ops/decisions/` with product-lead's and tech-lead's yes, and stub tests run.
