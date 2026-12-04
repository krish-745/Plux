# Quant Finance family (`quant_finance`)

153 deterministic items for seed `0`: 78 numeric, 75 multiple choice (keys A: 18, B: 19, C: 19, D: 19).
Output: `bank/out/quant_finance.jsonl`, written by `python -m bank.families.quant_finance.generate`. Row schema matches `quant_numeric`.

## Skills (17), 9 primary items each

3 levels (easy, medium, hard) by 3 variants per skill (3 per band, passes `check_spread`). Sixteen items also carry a secondary skill (weights sum to 1.0).

| Skill | Topics |
| --- | --- |
| `x_risk_neutral_valuation` | risk-neutral q, one-period call/put, squared payoff, state price, continuous growth factor, arbitrage profit, put-call parity, two-period digital |
| `x_binomial_option_pricing` | 2- to 5-step European call/put, tree hedge ratio |
| `x_black_scholes_pricing` | call, put, time value, parity, d1, d2, straddle, digital (d1, d2 and Phi values stated in the stem) |
| `x_option_greeks` | put delta, book delta, hedge shares, gamma, delta-gamma move, vega, straddle delta, hedged P&L, position gamma |
| `x_mean_variance_portfolio` | two-asset mean, variance, sd, covariance form, target weight, 3-asset variance, diversification gap, implied correlation |
| `x_efficient_frontier` | min-variance weight (rho = 0, general, cov matrix, 3 assets), min variance, its return, tangency weight, max Sharpe |
| `x_capm_beta` | CAPM return, beta from covariance / correlation, portfolio beta, alpha, OLS beta, required stock weight |
| `x_sharpe_ratio` | Sharpe, comparison, mixes with cash, sample Sharpe, annualising, leverage, horizon scaling |
| `x_value_at_risk` | normal VaR 95/99% (z stated), mean, horizon, portfolio, expected shortfall, historical VaR, implied volatility |
| `x_bond_price_and_yield` | annual and semiannual price, zero price, current yield, premium, zero YTM, reprice, percent change, 2-year YTM |
| `x_duration_convexity` | zero duration, modified duration, price change, Macaulay (2- and 3-year), convexity, Taylor and duration-only estimates |
| `x_random_walk_and_ruin` | fair and biased ruin / reach probability, expected duration, walk variance |
| `x_brownian_motion_basics` | variance, covariance, increments, tail probability, fourth moment, correlation, sum variance, increment overlap |
| `x_martingales_in_pricing` | E[S_2] under q, S_n^2 - n, exp martingale, optional stopping (fair, biased), forward price, E[tau], E[S_tau^2] |
| `x_itos_lemma` | E[S_T], log drift, S^2 drift, S^n drift, E[S_T^2], E[ln S_T], sd of ln S_T, sqrt(S) drift |
| `x_ar_forecast_returns` | AR(1) 1-, 2-, 3-, k-step forecasts, long-run mean, forecast error variance, stationary variance, AR(2) forecast |
| `x_garch_volatility` | one-step variance and vol, long-run variance / vol, 2- and k-day forecast, path recursion, implied omega, 5-day total |

## Keys and independent checks

Every key has a first method and a second method in `generate.py`; a salt where they disagree is skipped. `test_gen.py` adds a third, test-side method per kind:
- Binomial: backward induction vs closed-form sum (generator), then full path enumeration (test).
- Black-Scholes and greeks: stated rounded values vs exact formula or finite differences (generator), then a 3000-step CRR tree (test). Tolerance covers 2-dp rounding of d1, d2.
- Ruin and walk: rational linear solve vs closed form (generator), then fixed-seed Monte Carlo (test).
- Bonds and duration: annuity formula vs direct sum, and finite-difference derivatives (generator); direct sums again in test.
- Mean-variance: closed form vs numpy quadratic form (generator), then fixed-seed multivariate-normal simulation (test).
- AR and GARCH: closed form vs iteration (generator), then Monte Carlo (test).
- Brownian motion, Ito, martingale mgf: numeric integration or min-expansion.

## MCQ and numeric

75 MCQ items: 4 distinct options, 3 named wrong computations each (forgot discounting, variance for sd, swapped q and 1-q, and so on), balanced keys. Numeric items state units and decimals; tolerance is half a unit of the last place.

## Notes and left out

- The 17 skills are in `kg/cs/ext/courses/x_l1_quant_finance.json` but not yet in `seed_data/kg/cs/kg_skills.json`, so `bank.common.check_item` would reject them. `generate.py` adds the 17 ids to `leaf_skills("cs")` at import time (no-op once seed_data holds them). Remove that shim after the seed is rebuilt.
- No unstated normal CDF values; no American options; no calibration or estimation of GARCH/AR parameters.
- `bank/test_families.py` has 274 failures in other (`quick_*`) families (`generate()` takes no seed argument). They are not from this family; every `quant_finance` case passes.

## Review fixes (A2)

- Black-Scholes: d1 and d2 are given to 4 d.p., with Phi and e^(-rT) taken at those values, "no dividends" stated, keys computed from the stated values, tolerance 0.02 (test: key within 0.02 of closed form).
- Ito moments: constants to 6 d.p. in a small table of candidate exponents (no formula in the stem), tolerance 0.02.
- VaR: normal additive returns, mean included or not, positive-loss VaR and the exact z are stated; numeric tolerance follows the stated z.
- AR: percent units and zero-mean white noise stated.
- MCQ: options outside the range of the quantity (probability outside 0 to 1, negative variance or price) are never offered; tested for all items.
