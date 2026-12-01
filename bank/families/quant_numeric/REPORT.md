# Quant numeric family (`quant_numeric`)

153 deterministic items for seed `0`: 78 numeric, 75 multiple choice (keys A: 19, B: 19, C: 18, D: 19).
Output: `bank/out/quant_numeric.jsonl`, written by `python -m bank.families.quant_numeric.generate`.

## Skills (17), 9 primary items each

Each skill has 3 levels (`easy`, `medium`, `hard`) by 3 variants (`0`, `1`, `2`), giving 9 primary items per skill (3 per band). Eleven cross-skill items also carry a secondary skill tag (weights summing to `1.0`). Every skill passes `bank.common.check_spread` (`>= 2` items per band) and has at least 9 tagged items total.

| Skill | Easy | Medium | Hard | Total tagged (primary + secondary) | Numeric / MCQ | Formulas & problems covered |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `binomial_theorem` | 3 | 3 | 3 | 9 (9 + 0) | 4 / 5 | Binomial coefficients $\binom{n}{k} a^k b^{n-k}$, constant terms in $(ax^p + bx^{-q})^n$, coefficient sums $(a+b)^n$, $\sum k\binom{n}{k}$, $\sum k^2\binom{n}{k}$, and two-binomial product coefficients |
| `x_distributions_normal_bernoulli_poisson` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | Binomial PMF and tail probabilities, Poisson PMF, $P(X \ge 2)$, independent Poisson sums, conditional Poisson $P(X=1 \mid X \ge 1)$, and normal tail/interval probabilities using stem-stated $\Phi(z)$ and $e^{-\lambda}$ |
| `x_confidence_intervals` | 3 | 3 | 3 | 9 (9 + 0) | 4 / 5 | One-sample $z$- and $t$-intervals, Wald proportion and two-proportion CIs, sample-size planning $n = \lceil(z^*\sigma/E)^2\rceil$, pooled two-sample $t$-interval, Wilson score CI, and confidence-level rescaling |
| `x_hypothesis_testing` | 4 | 4 | 4 | 12 (9 + 3) | 8 / 4 | One-sample and two-sample $z$-statistics, one-proportion and pooled two-proportion $z$-tests, critical $\bar{x}$, reject/fail-to-reject decisions, statistical power $1-\beta$, and power sample sizing |
| `x_p_values` | 3 | 4 | 3 | 10 (9 + 1) | 5 / 5 | One-sided and two-sided $p$-values from stated $\Phi(z)$, proportion and two-sample $z$-test $p$-values, exact binomial tail $p$-values, and Bonferroni-adjusted $p$-values |
| `da_simple_multiple_regression` | 3 | 4 | 3 | 10 (9 + 1) | 6 / 4 | OLS slope and intercept from summary sums, predictions, through-origin slope, orthogonal and correlated 2-predictor normal equations, affine rescaling of variables, and residuals |
| `da_regression_diagnostics` | 3 | 3 | 4 | 10 (9 + 1) | 5 / 5 | $R^2$, adjusted $R^2_{\text{adj}}$, individual residuals, $\mathrm{SSE}$ from pairs and sums, $\mathrm{VIF} = 1/(1-r_{12}^2)$, Cook's distance $D_i$, and overall regression $F$-statistic |
| `anova` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | One-way $\mathrm{SSB}$, $\mathrm{MSB}$, and $F = \mathrm{MSB}/\mathrm{MSW}$ from group sizes/means/variances or raw small samples (equal and unequal group sizes), plus recovering $\mathrm{SSW}$ from an ANOVA table |
| `acf_pacf` | 3 | 3 | 3 | 9 (9 + 0) | 4 / 5 | Theoretical $\mathrm{AR}(1)$ $\rho(k)=\phi^k$ and $\gamma(k)=\phi^k \sigma_\varepsilon^2/(1-\phi^2)$, sample lag-1 and lag-2 ACF on short series, $\mathrm{AR}(2)$ Yule-Walker $\rho(3)$, and lag-2 PACF $\phi_{22}=(\rho_2-\rho_1^2)/(1-\rho_1^2)$ |
| `markov_chains_basics` | 3 | 3 | 3 | 9 (9 + 0) | 6 / 3 | 2- and 3-state $k$-step probabilities $P^2$, $P^3$, and $\mu_0 P^k$, plus 2- and 3-state stationary distributions via detailed balance and $(P^T - I)\pi = 0$ |
| `random_vectors_covariance` | 4 | 4 | 3 | 11 (9 + 2) | 6 / 5 | $\mathrm{Var}(aX \pm bY)$, bilinear $\mathrm{Cov}(aX+bY, cX+dY)$, $w^T \Sigma w$ in 2D and 3D, $\mathrm{Cov}(AX) = A\Sigma A^T$, minimum-variance portfolio variance, $\mathrm{Corr}(X, aX+bY)$, and $\det(A\Sigma A^T)$ |
| `mvn_joint_marginal_conditional` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | Bivariate normal conditional mean and variance, marginal variance of linear combinations, conditional tail probability $P(Y > c \mid X = x_0)$, trivariate normal Schur-complement mean and variance, and precision-matrix $\mathrm{Var}(Y \mid X) = 1/Q_{22}$ |
| `x_eigenvalues_eigenvectors` | 3 | 5 | 3 | 11 (9 + 2) | 5 / 6 | Larger and smaller eigenvalues of $2\times 2$ symmetric matrices, eigenvector ratio $v_2/v_1$, SPD spectral condition number, spectral reconstruction $A = \sum \lambda_i u_i u_i^T$, eigenvalues of $A^2 + kA$, and $3\times 3$ rank-1-shifted eigenvalues |
| `x_linear_algebra_svd` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | $\sigma_1$ and $\sigma_2$ of $2\times 2$ orthogonal-column, rank-1, triangular, and general matrices, $\kappa_2(A)=\sigma_1/\sigma_2$, Eckart-Young rank-1 error $\sigma_2$, nuclear norm $\|A\|_*$, and spectral norm of $2\times 3$ matrices |
| `constrained_optimization_kkt` | 3 | 3 | 3 | 9 (9 + 0) | 4 / 5 | Equality-constrained quadratic minimization and multiplier $\lambda$, Cobb-Douglas utility maximization, 3D quadratic on a hyperplane, linear objective on a circle, weighted harmonic quadratic, and shifted quadratic distance |
| `x_two_sided_quotes` | 4 | 4 | 4 | 12 (9 + 3) | 8 / 4 | Symmetric bid/ask from fair value and spread, mid-price and half-spread, round-trip P&L with and without fees, spread in basis points, partial-fill mark-to-market P&L, adverse selection P&L, and Glosten-Milgrom expected P&L and breakeven spread |
| `x_inventory_skew` | 3 | 3 | 3 | 9 (9 + 0) | 4 / 5 | Linear skew rule $r = V - \gamma q$ for long and short inventory, Avellaneda-Stoikov reservation skew $r = V - \gamma\sigma^2\tau q$, post-fill quote updates, skewed round-trip P&L, zero-skew inventory threshold, and 3-trade mark-to-market paths |

## Bands and difficulty

Difficulty parts follow the generator rubric:
- `concepts`: `min(4, 1 + level + (1 if two_skills else 0))`
- `length`: `min(4, 1 + level + (1 if level > 0 and variant == 2 else 0))`
- `insight`: `min(4, 1 + level + (1 if variant == 1 else 0))`
- `calculation`: `min(4, 1 + level + (1 if (variant != 0 and level < 2) or (level == 2 and variant == 2) else 0))`

Raw score distribution across the 153 items:
- Easy (`4`: 16, `5`: 16, `6`: 19) -> 51 items
- Medium (`8`: 13, `9`: 4, `10`: 31, `11`: 3) -> 51 items
- Hard (`12`: 15, `13`: 19, `14`: 16, `15`: 1) -> 51 items

## Keys and independent cross-checks

Every item is computed by a primary method and verified against an independent second method; any salt that disagrees is skipped:
- Binomial theorem: closed-form binomial/derivative identities vs polynomial convolution and direct `math.comb` sums.
- Distributions & $p$-values: stem-stated 4-dp $\Phi(z)$ and $e^{-\lambda}$ arithmetic vs `math.erf` / `math.exp`, and binomial PMF formulas vs $2^n$-outcome enumeration.
- Confidence intervals & hypothesis testing: closed-form endpoints/statistics/power vs variance-form checks, CI-duality checks, and `numpy` sample statistics.
- Regression & diagnostics: summary-sum formulas and Cramer's rule vs rational Gauss-Jordan elimination and `numpy.polyfit` / `numpy.linalg.lstsq` / `numpy.corrcoef`.
- ANOVA: centered $\mathrm{SSB}$ / $\mathrm{SSW}$ vs expanded $\sum n_g \bar{y}_g^2 - N\bar{y}^2$ and $\mathrm{SST} = \mathrm{SSB} + \mathrm{SSW}$.
- ACF / PACF: direct centered cross-products and Durbin-Levinson vs `numpy.correlate` and rational Toeplitz / Yule-Walker elimination.
- Markov chains: matrix powers and rational $(P^T - I)\pi = 0$ elimination vs explicit path enumeration and $P^{80}$ / $P^{100}$ iteration.
- Covariance & MVN: bilinearity and Schur complements vs `numpy` matrix products and precision-matrix inversion $1/(\Sigma^{-1})_{22}$.
- Eigenvalues & SVD: quadratic characteristic roots / orthogonal-column / spectral norms vs `numpy.linalg.eigvalsh` and `numpy.linalg.svd`.
- KKT optimization: closed-form Lagrangian solutions and Cauchy-Schwarz vs rational KKT linear elimination and 1D substitution.
- Market making & inventory skew: cash-flow plus mark-to-market valuation vs step-by-step spread capture and skew decomposition.

## Multiple choice and numeric formatting

- All 75 MCQ items have 4 distinct options (distinct strings and numeric values), balanced keys (`A`: 19, `B`: 19, `C`: 18, `D`: 19), and 3 named mistakes in `distractor_reasons`.
- All 78 numeric items explicitly state units and exact integer/decimal rounding in the stem (`tolerance = 0.0` for exact integers, `0.5 * 10^(-dp)` for rounded values, and `0.0005`/`0.001` where stem-stated 4-dp table constants are paired with `erf`/`exp`).
- All solutions are 2 lines long, written in our own words.

## Left out

- No unstated normal CDF, $t$-table, $F$-table, or exponential constants; every required table value is given in the stem.
- No inequality KKT constraints with active/inactive slack-case branching; equality constraints only.
- No continuous-time Markov chains or absorbing-time systems with irrational eigenvalues.
- No multi-period dynamic inventory optimization (HJB PDEs); quote-skew items state the exact linear or quadratic-risk reservation rule in the stem.

## Tests

`bank/families/quant_numeric/test_gen.py` verifies `check_item`, `check_spread`, per-skill band counts (`>= 5` total and `>= 2` per band), solution line counts (`2` to `5`), byte-identical determinism against `bank/out/quant_numeric.jsonl`, independent stem-parsed re-solving of 24 items covering all 17 skills, MCQ option/reason/key balance, difficulty distribution, and multi-seed validity across seeds `0..4`.
