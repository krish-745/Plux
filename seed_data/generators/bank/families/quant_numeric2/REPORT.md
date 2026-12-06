# Quant numeric 2 family (`quant_numeric2`)

189 deterministic items for seed `0`: 106 numeric, 83 multiple choice (keys A: 21, B: 21, C: 20, D: 21).
Output: `bank/out/quant_numeric2.jsonl`, written by `python -m bank.families.quant_numeric2.generate`.

## Skills (21), 9 primary items each

Each skill has 3 levels (`easy`, `medium`, `hard`) by 3 variants (`0`, `1`, `2`), giving 9 primary items per skill (3 per band). Eleven cross-skill items also carry a secondary skill tag (weights summing to `1.0`). Every skill passes `bank.common.check_spread` (`>= 2` items per band) and has at least 9 tagged items total.

| Skill | Easy | Medium | Hard | Total tagged (primary + secondary) | Numeric / MCQ | Formulas & problems covered |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `x_matrix_multiplication` | 3 | 3 | 5 | 11 (9 + 2) | 7 / 4 | Matrix products $AB$ and $BA$, $\operatorname{tr}(AB)$, bilinear form $u^T A v$, $A^3$, sum of entries of $ABC$, upper-triangular powers $A^k$, rank-1 outer product powers $(uv^T)^3$, $\operatorname{tr}(ABA^T)$ |
| `x_vectors_and_matrices` | 3 | 4 | 4 | 11 (9 + 2) | 5 / 6 | Dot products $u \cdot v$, Euclidean norm $\|u\|_2$, $L_1$ distance $\|u-v\|_1$, scalar and vector projections $\operatorname{proj}_v(u)$, cosine similarity, orthogonality parameter $t$, residual norm $\|u - \operatorname{proj}_v(u)\|_2^2$, $\|Ax\|_2^2 - \|x\|_2^2$ |
| `matrix_rank` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | Rank of $2\times 2$, $3\times 3$, and $3\times 4$ integer matrices, rank-dropping parameter $k$ (linear and quadratic determinants), sum of rank-1 outer products, $\operatorname{rank}(AB)$ |
| `gram_schmidt_qr` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | $R_{11} = \|v_1\|_2$, $R_{12} = q_1^T v_2$, orthonormal components of $q_1, q_2, q_3$, $R_{22}$, $R_{23}$, $R_{33}$, and $R_{11}R_{22}R_{33} = |\det(A)|$ |
| `x_random_variables` | 3 | 3 | 5 | 11 (9 + 2) | 6 / 5 | Expected sum of $k$ fair $d$-sided dice, coin-flip and $\pm 1$ score variances, without-replacement card expectations, sum-of-dice variance, linear scaling $\operatorname{Var}(aS+b)$, hypergeometric variance, expected distinct faces $d(1-((d-1)/d)^n)$, $\operatorname{Var}(aS_1 - bS_2)$, second moment $E[S^2]$ |
| `sum_product_rules` | 3 | 3 | 5 | 11 (9 + 2) | 6 / 5 | Product-rule code counts, union of lengths via sum rule, 3-digit distinct-digit parity counts, constrained 4-character strings, complement digit counts, ordered even-sum pairs, 4-digit distinct-digit multiples of 5, role assignments, 3-dice constrained outcomes |
| `probability_inequalities` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | Markov upper bound $\mu/a$, Chebyshev upper and lower bounds $\sigma^2/c^2$ and $1 - 1/k^2$, tighter $\min(\text{Markov}, \text{Chebyshev})$, sample-mean Chebyshev bound $\sigma^2/(n\varepsilon^2)$, Chebyshev sample sizing $\lceil \sigma^2/(\delta\varepsilon^2)\rceil$, second-moment variance recovery, dice-sum Chebyshev tail, worst-case Bernoulli $n = \lceil 1/(4\delta\varepsilon^2)\rceil$ |
| `generating_functions` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | Coefficients $[x^k](1+x+x^2)^a(1+x)^b$, negative binomial $[x^k](1-x)^{-m}$, $[x^k](1-x^a)/(1-x)^m$, bounded-tuple $[x^k](x+x^2+x^3+x^4)^m$, unordered coin change for $\{1,2,5\}$, $\{1,5,10\}/\{2,3,5\}$, and capped 10-cent coin change, $[x^k]\frac{1}{(1-ax)(1-bx)}$, bounded integer-sum solutions |
| `linear_homogeneous_recurrences` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | Distinct-root and repeated-root $n$-th terms, closed-form coefficient solving $a_n = A r_1^n + B r_2^n$ and $a_n = (C_1 + C_2 n)r^n$, recovering $(p, q)$ from $a_0..a_3$, dominant-root limiting ratio $a_{n+1}/a_n$, complex-root oscillatory recurrences |
| `pigeonhole_principle` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | Basic $k + 1$ and generalized $k(m-1)+1$ pigeonhole bounds, modular remainder collisions, pairing $\{1,\dots,2n\}$ for fixed sum $2n+1$, odd-part divisibility forcing, sub-square point collisions, unequal multi-color thresholds $\sum(t_i-1)+1$, composite room-slot buckets, modular arithmetic-chain bounds for $|x-y|=d$ |
| `convex_functions` | 3 | 3 | 4 | 10 (9 + 1) | 6 / 4 | Second derivative curvature $f''(x_0)$, cubic convexity threshold $f''(x) \ge 0$, Jensen's midpoint gap, 2D and 3D Sylvester Hessian convexity thresholds, Hessian determinant, strong-convexity constant $\lambda_{\min}(H)$, Hessian condition number $\kappa$, eigenvalue-shift convexity margin |
| `critical_points_hessian_test` | 3 | 3 | 4 | 10 (9 + 1) | 6 / 4 | 1D quadratic vertex, 1D cubic second-derivative classification, separable 2D critical points, 2D Hessian classification (minimum, maximum, saddle), Hessian determinant and extrema of $x^3 + y^3 - 3axy$ and $x^3 - 3ax + by^2$, global minimum of SPD quadratics in 2D and 3D |
| `lagrange_multipliers` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | Minimum-norm point on a 2D/3D hyperplane, weighted quadratic under linear sum constraint, multiplier $\lambda$, maximizing $xy$ on $ax+by=m$, squared distance from point to line, coupled 2D SPD quadratic under linear constraint, 3D harmonic-weighted KKT optimum, budget-constrained quadratic utility |
| `gradient_descent` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | $k$-step 1D quadratic iterates $x_2, x_3$ and objective decay $f(x_2)$, 1D convergence stability bound $\eta_{\max} = 2/f''$, 2D diagonal and coupled quadratic iterates $(x_2, y_2), f(x_3, y_3), y_4$, minimax optimal learning rate $\eta^* = 2/(\lambda_{\min}+\lambda_{\max})$ |
| `linear_regression_intro` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | OLS slope $\hat{\beta}_1 = S_{xy}/S_{xx}$, intercept $\hat{\beta}_0 = \bar{y} - \hat{\beta}_1\bar{x}$, predictions $\hat{y}(x_{\text{new}})$, $\mathrm{SSE}$, $R^2$, and affine-transformed OLS intercept on 5-point datasets |
| `bias_variance_decomposition` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | $\operatorname{Bias}(c\bar{X}_n)^2$, $\operatorname{Var}(c\bar{X}_n)$, $\mathrm{MSE} = \operatorname{Bias}^2 + \operatorname{Var}$, ridge shrinkage $\frac{1}{1+\lambda}\bar{X}_n$, oracle shrinkage factor $c^*$ and optimal $\mathrm{MSE}^*$, shrinkage toward prior target $\theta_0$, MSE dominance threshold $\theta_{\max}$ |
| `chi_square_tests` | 3 | 3 | 3 | 9 (9 + 0) | 6 / 3 | Goodness-of-fit $\chi^2 = \sum (O_i - E_i)^2/E_i$ across 3 uniform and 4 general categories (including missing category deduction), $2\times 2$ Pearson $\chi^2$, critical-value rejection decisions, and Yates continuity-corrected $2\times 2$ $\chi^2$ (every stem states the critical value) |
| `beta_binomial_model` | 3 | 4 | 3 | 10 (9 + 1) | 6 / 4 | Conjugate Beta posterior mean, MAP mode, sequential multi-batch updates, posterior variance, recovering success count $s$ from posterior mean, pseudo-count prior parametrization, 2-trial Beta-Binomial probability, required consecutive successes for target posterior mean |
| `posterior_predictive` | 3 | 3 | 5 | 11 (9 + 2) | 6 / 5 | Single-trial predictive success and failure probabilities, Laplace's rule of succession, 2-trial joint success and exact-1-success Beta-Binomial probabilities, sequential predictive updates, Beta-Binomial variance in $m$ trials, $\ge 2$ successes in 3 trials, discrete two-hypothesis Bayes predictive probability |
| `hidden_markov_models` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | 2-state HMM forward variables $\alpha_2(S_1), \alpha_3(S_1)$, joint sequence probabilities $P(O_{1:2}), P(O_{1:3}), P(O_{1:4})$, filtered state posteriors $P(X_t=S_1 \mid O_{1:t})$, one-step predictive observation probability $P(O_3 \mid O_{1:2})$ |
| `x_updating_quotes_on_order_flow` | 3 | 3 | 3 | 9 (9 + 0) | 5 / 4 | Mid updates $V_{t+1} = V_t \pm \alpha s$ on single and multi-trade sequences, post-trade bid/ask quotes, signed-volume linear price impact $V_{t+1} = V_t + \lambda q_t$, state-dependent spread widening, inventory-skewed post-trade quotes, 3-trade dealer mark-to-market P&L, minimum consecutive buys to cross initial ask |

## Bands and difficulty

Difficulty parts follow the generator rubric:
- `concepts`: `min(4, 1 + level + (1 if two_skills else 0))`
- `length`: `min(4, 1 + level + (1 if level > 0 and variant == 2 else 0) + (1 if level == 0 and variant == 1 else 0))`
- `insight`: `min(4, 1 + level + (1 if variant == 1 else 0) + (1 if level == 2 and variant == 2 else 0))`
- `calculation`: `min(4, 1 + level + (1 if (level == 0 and variant == 2) or (level == 1 and variant != 0) or (level == 2 and variant == 2) else 0))`

Raw score distribution across the 189 items:
- Easy (`4`: 21, `5`: 21, `6`: 21) -> 63 items
- Medium (`8`: 20, `9`: 1, `10`: 41, `11`: 1) -> 63 items
- Hard (`12`: 17, `13`: 21, `14`: 4, `15`: 18, `16`: 3) -> 63 items

## Keys and independent cross-checks

Every item is computed by a primary method and cross-checked by an independent second method; any candidate whose two methods disagree or whose MCQ distractors collide is skipped and retried:
- Matrix multiplication, vectors, rank & QR: exact integer/rational arithmetic, RREF, and Gram-Schmidt vs `numpy` `@`, `matrix_power`, `matrix_rank`, `det`, and `qr`.
- Random variables, counting & inequalities: closed-form linearity/hypergeometric/combinatorial formulas vs exhaustive outcome enumeration (`itertools.product`), hypergeometric PMFs, and exact `Fraction` bounds.
- Generating functions & recurrences: polynomial convolution, coin-change DP, and matrix/recurrence iteration vs `math.comb` inclusion-exclusion, partial fractions, and complex/rational closed forms.
- Pigeonhole principle: adversary/pigeonhole formulas vs explicit odd-part and modular-chain avoiding set constructions.
- Convexity, critical points, Lagrange & gradient descent: analytic gradients/Hessians, rational KKT Gauss-Jordan elimination (`gauss_solve`), and scalar updates vs finite differences, `numpy.linalg.eigvalsh`, `numpy.linalg.solve`, and `matrix_power`.
- Linear regression & bias-variance: exact rational OLS and MSE formulas vs `numpy.polyfit`, `numpy.corrcoef`, and grid/calculus checks.
- Chi-square, Beta-Binomial & posterior predictive: cell sums and Beta conjugate formulas vs $2\times 2$ / GOF algebraic shortcuts, `math.lgamma` Beta-Binomial PMFs, and discrete Bayes updates.
- HMM & order-flow quotes: forward DP recursion and step-by-step trade simulation vs exhaustive $2^T$ hidden-path enumeration and net-flow / per-trade P&L formulas.

## Left out

- No $n \times n$ matrices larger than $4\times 4$ or non-rational QR factors requiring irrational roots in `R` unless clean integer/rational norms apply.
- No non-homogeneous recurrences or third-order recurrences; second-order linear homogeneous recurrences only.
- No multi-constraint KKT inequality slack branching; single linear equality constraint on quadratics only.
- No Viterbi decoding path-string answers in HMMs (kept strictly to forward/filtered/predictive probabilities as specified).
- No continuous-time limit-order-book queueing models; quote updates use explicit discrete per-trade rules stated in each stem.

## Tests

`bank/families/quant_numeric2/test_gen.py` verifies `check_item`, `check_spread`, per-skill band counts (`>= 5` total and `>= 2` per band), solution line counts (`2` to `5`), byte-identical determinism against `bank/out/quant_numeric2.jsonl`, independent stem-parsed re-solving of 23 items covering all 21 skills, MCQ option/reason/key balance, difficulty distribution, and multi-seed validity across seeds `0..4`.
