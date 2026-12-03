---
type: handoff
from: tech-2
to: [product-lead, tech-1]
date: 2026-12-03
links: [T103, T125, T142]
---

# L3 question coverage and prerequisite replay

## Findings

- On the integration base `a25d2c3f` (bank v37), 1,568 of 4,475 L3 skill IDs have a directly linked question. Only 872 have at least one same-graph return-check candidate.
- Of 11,129 unique questions, 5,659 pass the bank-level return-check rules before student-specific exclusions. Among the 5,470 excluded, 2,783 use an unsupported format, 426 are flagged for missing context, 1,187 lack trusted status, and 1,074 are trusted but lack a direct same-graph L3 link. Counts use the first applicable reason in that order.
- The earlier learner replay reported 93 of 132 first-week plans with a prerequisite that had zero eligible questions (T142). The coverage audit did not replay those plans, so it does not establish which eligibility rules caused those dead ends.

## Reproduced on the base

Ran the base at `a25d2c3f` with bank v37, fake mode, and disposable PostgreSQL from an isolated checkout. Used the visible synthetic fixture `evals/students/named/N01.yaml` (SHA-256 `0c4ee129f34561de6fd142a04ed945e34df52a6908f53fba75094e535f631e64`). The generated first-week plan passed verification.

- The plan holds six topics behind `normal_shear_stress` (Normal and shear stress), including Couette flow and Hagen–Poiseuille flow. The week-plan API offers a `BRIDGE_VERIFY` block with three quiz items for that skill. The replay's proof eligibility check finds zero qualifying quizzes, and the shared-graph return-check query finds zero candidates.
- All 71 directly linked questions are in the shared graph and have `proposed` trust. Of the 71, 61 are flagged for missing context. Of the 10 left, four are written-answer questions and six are numeric with proposed trust. The pool was empty before student-specific exclusions.
- To reproduce, use `evals.metamorphic.run` to initialize the disposable database, build the world, and load N01. Inspect `world.latest("N01")[1]["week"]["held"]`. Compare `_assessed_items(world, "normal_shear_stress")` with the block in `prototype.api.views.week(world, "N01")`. Query `kg_edges` joined to `kg_questions` on `src = id` for direct `tests` links to the skill.
- Tech-1 can start by reviewing the six numeric questions without context flags. The product lead can use this fixture to check whether bridge scheduling should require a proof-eligible item.

The product lead owns the full cohort replay in T142. Tech-1 owns graph and question changes through T103 and T125. Rerun coverage against the combined T103 release before using these v37 counts to assign question authoring.
