---
id: T283
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
links: [T246, T217, T126, T236, SCO-17, 03g, DQ-11]
feeds: [5, 6]
assigned_by: tech-3 (proposed; the tech lead confirms)
updated: 2026-12-05
---
# T283: Put the new Quant finance work into the Quant graph, and join it to Econ

**Why:** PRD `03g` §4 says Quant goes first, because it's the cheapest goal to prove. tech-3 built the missing Quant pieces in T246 on `wbs/3.10-quant-gaps` (914c7d8c):
- 17 new skills in a new outside course, `kg/cs/ext/courses/x_l1_quant_finance.json`: option pricing and the Greeks, portfolio theory and CAPM, VaR, fixed income, stochastic processes, AR and GARCH.
- `goal_quant` grows from 240 to 259 skills.
- 153 code-checked questions in `bank/families/quant_finance`.
- 43 link-only resources (MIT OCW, NPTEL, QuantEcon).

None of it is on the base yet. One part needs you: `kg/cs/ext/quant_finance_econ_equivalents.json` maps each new skill to the Econ skill that teaches the same idea (for example Black-Scholes to Econ's `black_scholes_model`). `build.py` can't link across graphs, so that map just sits there. Until it turns into `same_as` edges, an Econ student who passes HSX72 Financial Markets and Derivatives gets no credit toward Quant, and Quant never points a student at the Econ courses that teach it.

**Do:**
1. Review the graph side of 3.10: the new course file, the `goal_quant` weights (0.6 to 1.0) and the skill names. You own `kg/` and `bank/`, so this is your check before it merges.
2. Port 3.10 onto the base at a merge window, with the tech lead's yes. It's mostly new files, so it should land without conflicts. The base is `wbs/6.4-unified-backend`.
3. When the merged skill graph from T126 step 1 lands, turn the 17 entries in the equivalents file into `same_as` edges. Then one proof counts in both places (DAT-09).
4. Put the 153 `quant_finance` items into the next bank release through G1 and the quarantine gate, with skill IDs and keys.
5. Measure again: every `goal_quant` skill with weight 0.7 or more should have 2 or more keyed questions (DQ-11) and at least 1 linked resource.

**Check:**
- `uv run --project kb python kg/build.py --graph cs` runs clean
- `uv run --project kb pytest bank/families/quant_finance -q`
- after step 3, a test that each equivalents entry is a `same_as` edge in the loaded graph

**Done when:** on the base, `goal_quant` has 259 skills, the 17 finance skills each have 2 or more keyed questions, and HSX72's matching skills show "Counts in 2 courses" through `same_as`.

**Not in this ticket:** firm formats and the M5 briefs. They're engine and bank data that tech-3 already built in T246, and they land with it.
