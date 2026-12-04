---
id: T252
type: task
owner: tech-3
status: parked
stream: 3
approver: tech-lead
links: [T239, T240, T213, T230, T237, T033, 10b]
feeds: [4]
assigned_by: tech-3 (self; the tech lead confirms the owner change)
updated: 2026-12-04
---
# T252: Core-engineering and GATE ME data, staged in seed/ for the unified backend (tech-3)

**Why:** the 4 Dec KB audit found core engineering is the thinnest area. There's no GATE ME or PSU goal. Materials (MEX14) and Measurements (MEX20) have 0 keyed questions, and Manufacturing I and II and Heat Transfer have only 4, 6 and 22. The 88 NPTEL ME courses aren't linked to any ME skill.

**Against an open call:** PRD `10b` D2 says no ME-only goals, and on 3 Dec we agreed to stop collecting. The user (tech-3) chose to build this anyway as a staged proposal. T239 holds the decision, so none of this loads until the product lead says yes there.

**Branch:** `wbs/3.11-core-engg-data`, merged with `wbs/6.4-unified-backend` (base-check OK). Every file is new and under `seed/core_engg/` (stream 3), so it lands without conflicts.

**Built (4 Dec):**
1. `collected/`: GATE ME syllabus outline (133 topics, from the official PDF) and paper pattern; 11 PSUs that hire through GATE ME; 8 MIT OCW ME courses, links only.
2. `goal/`: a `goal_gate_me` proposal with 123 graph skills weighted 1.0, 0.7 or 0.4, a mock blueprint on the official pattern, and 10 syllabus topics that have no skill yet (Laplace transforms, PDEs, complex variables, Fourier series, flywheels and governors, additive manufacturing, planar rigid-body dynamics, integral theorems).
3. `items/core_items.py`: 126 questions over 42 skills in MEX14, MEX18, MEX20, MEX24 and MEX33. Each is a real problem with units. Its key is computed by the formula and again by a different method (finite differences, RK4, bisection, numerical integration), and the generator stops if they disagree.
4. `resources/`: 96 NPTEL and OCW courses mapped to ME skills (1,440 links). **Failed review:** A3 found 16 of 20 sampled links wrong, because courses inherited every skill of a loosely matched course. Not for loading until it's redone with a per-link check.
5. `review/a3.jsonl`: Antigravity checked 80 sampled rows: 56 agree, 20 disagree, 4 unsure. That led to removing 3 off-syllabus goal skills, fixing 1 duplicate and 2 ambiguous questions, and flagging the resource mapping.

**Thrown out on review:** 135 template questions ("q=(a*b)/c with a=7") and a second batch with wrong keys. A test now fails on the template pattern. GATE CS Compiler and Architecture needed nothing: all 58 skills already have 3 or more keyed items.

**Hand-off to tech-1 (after T239 says yes):** the goal goes to `kg/me/goals.json`, the mock to `bank/mocks/blueprints/`, the items to `bank/families/core_*`, and the PSU rows to `seed/dated`. Leave out rows A3 marks `disagree`. `seed/core_engg/README.md` has the details.

**Open:** redo `resources_me.jsonl` with a per-link check; have a person read the remaining goal weights.

**Check:** `uv run --project kb --with pytest python -m pytest seed/core_engg -q` (17 pass) and `scripts/base-check.sh wbs/3.11-core-engg-data`.

**Done when:** the tests pass on the base after a merge window, with the tech lead's yes.

**Decision (tech lead, 4 Dec): parked; it does not load.** T239 is decided as no (PRD 10b D2). Keep the branch as it is for reference; don't merge it. Owner change confirmed only for the record.
