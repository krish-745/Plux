---
id: T285
type: task
owner: tech-1
status: blocked
stream: 4
approver: tech-lead
links: [T252, T239, T240, T230, R-023, R-027, DQ-11, 10b]
feeds: [5, 2]
assigned_by: tech-3 (proposed; the tech lead confirms)
updated: 2026-12-05
---
# T285: Load the checked core-engineering questions into the ME courses (no new goal)

**Why:** five ME core courses can't prove anything today. Materials (MEX14) and Measurements (MEX20) have 0 keyed questions, and Manufacturing I and II (MEX24, MEX33) have 4 and 6. Heat and Mass Transfer (MEX18) has 22 over 41 skills. Every ME student takes these, so their cards stay "not checkable yet" (R-023). T240 asks you to write questions for exactly these courses.

tech-3 already wrote 126 of them in T252 (`wbs/3.11-core-engg-data`, `seed/core_engg/items/`), over 42 skills in those five courses. Each is a real problem with units. Its key is computed by the formula and again by a different method (finite differences, RK4, bisection, numerical integration), and the generator stops when the two disagree. A test fails on the template pattern that sank an earlier batch.

**Why it's blocked:** the tech lead parked T252 on 4 Dec ("it does not load"), because of the GATE ME goal. PRD `10b` D2 says no ME-only goal nodes, and T239 is decided as no. These questions aren't a goal. They belong to ME core courses that the product already has. So we need one line from the tech lead: may the items alone come in by path?

**Do (only after the tech lead's yes):**
1. Port only `seed/core_engg/items/` into `bank/families/core_*`. Leave out everything else in T252: the `goal_gate_me` proposal, the GATE ME mock, the PSU rows and `resources_me.jsonl` (it failed review: 16 of 20 sampled links were wrong).
2. Drop the rows the A3 review marked `disagree` (`seed/core_engg/review/`).
3. Check each item's skill IDs against the ME graph on the base, and its `tests` weights.
4. Put them into the next bank release through G1 and the quarantine gate.
5. Write the counts on T240. If a unit is still under 2 keyed questions, it stays T240's work.

**Check:**
- `uv run --project kb --with pytest python -m pytest seed/core_engg/items -q` before the port
- your bank family tests after it

**Done when:** on the base, MEX14, MEX18, MEX20, MEX24 and MEX33 each have at least 80% of their units at 2 or more keyed questions, and DQ-11 shows the new counts.

**Not in this ticket:** a GATE ME goal or a separate core-engineering graph. Both are out under PRD `10b` D2 and T239. ME students reach GATE, analytics, software and the other goals through the shared skill pool. The ME graph is the core-engineering graph.
