# Economics numeric family (`econ_numeric`)

117 deterministic items for seed 0: 78 numeric, 39 multiple choice.
Output: `bank/out/econ_numeric.jsonl`, written by `python -m bank.families.econ_numeric.generate`.

## Skills (13), 9 items each

| Skill | easy | medium | hard |
|---|---|---|---|
| nash_equilibrium | 3 | 3 | 3 |
| normal_form_games | 3 | 3 | 3 |
| solow_model_steady_state | 3 | 3 | 3 |
| market_equilibrium | 3 | 3 | 3 |
| demand_curve | 3 | 3 | 3 |
| supply_curve | 3 | 3 | 3 |
| monopoly_profit_maximisation | 3 | 3 | 3 |
| cost_concepts | 3 | 3 | 3 |
| expected_utility_lotteries | 3 | 3 | 3 |
| risk_aversion_concave_utility | 3 | 3 | 3 |
| budget_constraint | 3 | 3 | 3 |
| unemployment_definition | 3 | 3 | 3 |
| multiple_regression_matrix_fit | 3 | 3 | 3 |

Each skill has 3 items per band. Variant 1 is multiple choice, variants 0 and 2 are numeric.

## Difficulty

Parts by level: easy (1, 1, 2), medium (2, 2, 3), hard (3, 3, 4). Calculation is 1 + level + (1 if mcq), capped at 4.

## Keys and checks

- Nash: unilateral-deviation test vs best-response intersection.
- Mixed 2x2: indifference formula, then both players' payoffs checked equal at the mix.
- Solow: steady state k^(1-alpha) = s/(n+delta), checked by residual s y = (n+delta) k or a square root.
- Market equilibrium: solve demand = supply, checked by substitution into both curves; tax case checked by quantity match at buyer and seller prices.
- Demand and supply curves: substitution, inverse-curve check, finite difference (elasticity), integral (producer surplus).
- Monopoly: MR = MC, checked by profit symmetry about Q*; deadweight loss checked by integral of the markup.
- Cost concepts: direct substitution, AFC + AVC, central difference for MC (exact for quadratics).
- Expected value and utility: probability-weighted sum vs integer-count weighted sum; expected utility uses sqrt of perfect-square outcomes.
- Certainty equivalent: squared expected utility, checked by square root back-check; risk premium = EV - CE.
- Budget: intercept, slope, and affordable good-2 quantity, checked by substituting into the budget.
- Unemployment: direct ratio vs complement ratio.
- Regression: normal equations by Gauss elimination; two regressors checked by centred Cramer solve.

## Left out

- No general-equilibrium, bargaining, or game-theory beyond 2x2 and 3x3 pure equilibria.
- No log utility (irrational values); sqrt only, outcomes perfect squares.
- No tax incidence beyond the per-unit seller tax; no consumer or producer surplus skill items beyond supply.
- No regression with more than two regressors or with inference.

## Tests

`bank/families/econ_numeric/test_gen.py`: every item passes `check_item`; `check_spread` is empty; stems unique; no stem repeats a sentence; the exact-fraction note appears at most once; 20 sampled items re-solved; rerun is byte-identical to `bank/out/econ_numeric.jsonl`; mcq reasons match the key.
