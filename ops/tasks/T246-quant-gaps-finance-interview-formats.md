---
id: T246
type: task
owner: tech-3
status: doing
stream: 3
approver: tech-lead
links: [T217, T218, T237, T240, T126, SCO-17, 03g]
feeds: [4, 5, 6]
assigned_by: tech-3 (self; the tech lead confirms the owner change)
updated: 2026-12-04
---
# T246: Close the Quant data gaps: finance skills, interview briefs and firm formats (tech-3)

**Why:** PRD `03g` §4 says Quant goes first because it's the cheapest goal to prove. The KB audit on 4 Dec found four gaps:
1. `goal_quant` had no option pricing, Greeks, portfolio theory, VaR, stochastic calculus, or time series beyond ACF and PACF.
2. Econ already teaches most of this in HSX61 Corporate Finance and HSX72 Financial Markets and Derivatives, but those skills sit in the Econ graph, `build.py` can't link a CS goal to them, and both courses have 0 keyed questions.
3. The M5 probability interview had only 5 briefs.
4. Only one firm test format, the 80-in-8 sprint, was written down as "reported".

**Branch:** `wbs/3.10-quant-gaps`, made from the base (`wbs/6.4-unified-backend` 903d4263). I tried merging `wbs/5.36-quant-formats` first and got 12 conflicts in engine, db and main files owned by other streams, so this branch adds mostly new files and lands cleanly on its own.

**Paths outside stream 3:** `kg/` and `bank/` belong to stream 4. tech-1 reviews them at the merge window.

**Do (built or running on 4 Dec):**
1. Add a new outside course, `kg/cs/ext/courses/x_l1_quant_finance.json`, with 17 skills in 5 topics: option pricing (risk-neutral, binomial, Black-Scholes, Greeks), portfolio and risk (mean-variance, efficient frontier, CAPM, Sharpe, VaR), fixed income (price and yield, duration), stochastic processes (random walk and ruin, Brownian motion, martingales, Itô's lemma), and time series (AR forecasts, GARCH). Done in 8534a4d4.
2. Link `goal_quant` to these 17 skills plus 2 existing CS time-series skills: 240 to 259 skills, weights 0.6 to 1.0. Done in 8534a4d4.
3. Write `kg/cs/ext/quant_finance_econ_equivalents.json`. It maps each new skill to its Econ twin (for example `x_black_scholes_pricing` to `black_scholes_model`), so T126's merged graph can turn them into `same_as` edges. Done in 8534a4d4.
4. Build item family `bank/families/quant_finance`: 9 code-checked items per skill, each checked by a second method in its test.
5. Add 10 more M5 briefs in `bank/scripts/roleplay/briefs.json` (15 in total), each with its answer checked by code in `check_probability.py`.
6. Add link-only resources in `kg/cs/ext/resources/x_quant_finance_links.json`: MIT OCW 18.S096 and 15.401, NPTEL derivatives and stochastic-process courses, QuantEcon. Each has a licence and an `as_of` date.
7. Firm test formats in `engine/data/quant_firm_formats.yaml`, from public candidate reports and firm pages, each labelled `status: reported` with a source URL and `as_of`. This is the Antigravity lane.

**Check:**
- `uv run --project kb python kg/build.py --graph cs` with no errors
- `uv run --project kb pytest bank/families/quant_finance bank/scripts/roleplay bank/test_families.py -q`
- `scripts/base-check.sh wbs/3.10-quant-gaps`

**Done when:** the checks pass on the base after the merge window, every new Quant skill has 2 or more keyed questions and 2 or more linked resources (DQ-11), and `POST /mock/quant-interview` (from T218) can pick from all 15 briefs once 5.36 lands.

**Built (4 Dec, tech-3):** all 7 steps are on `wbs/3.10-quant-gaps`, made from the base 903d4263, in commits 8534a4d4, 59b16167, e2726d77 and 7df6c0b7 (8534a4d4's message says T244 by mistake; it is this ticket).
- The graph has 17 new skills, and `goal_quant` went from 240 to 259 skills. `build.py --graph cs` runs clean.
- 153 code-checked items: `bank/families/quant_finance`, 6 tests pass.
- 15 M5 briefs, up from 5: `bank/scripts/roleplay`, 17 tests pass.
- 43 link-only resources (MIT OCW, NPTEL, QuantEcon).
- 20 reported firm formats across 14 firms.

Built with Claude subagents (Sonnet and Haiku) and one Antigravity lane, because the Codex proxy was down.

**Open, for the merge window:**
1. The 17 new skill ids are not in `seed_data/kg` until stream 4 cuts the next bank release. Until then, `bank/families/quant_finance/generate.py` adds them to `bank.common.leaf_skills("cs")` when the module loads. Remove that once the seed is rebuilt.
3. Two failures exist on the base without this branch: the `quick_*` families in `bank/test_families.py` fail, and 36 tests in `prototype/api/tests` fail to load. They are flagged here, not fixed.
4. Once `wbs/5.36-quant-formats` (T218) lands, check that `POST /mock/quant-interview` picks from all 15 briefs.

**4 Dec, later:** Antigravity reviewed 20 sampled items and all 15 briefs. It found 1 wrong key and 8 unclear items or briefs. The fixes are in e6f33af3 and 914c7d8c on the branch: exact Black-Scholes inputs, stated conventions, no impossible MCQ options, every brief ending in its question, and wider answer triggers, with tests for each. Every new skill now has 2 or more resources.

**Not in this ticket:** keys for HSX61 and HSX72's own Econ questions (T240), the merged skill graph (T126), and the GRE, M20 and M22 formats (T218, already built on 5.36).

**Owner change confirmed (tech lead, 4 Dec):** tech-3 builds in `kg/` and `bank/` for this ticket, and tech-1 reviews the graph wiring before the merge window. It uses only data already collected (product decision of 3 Dec).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
