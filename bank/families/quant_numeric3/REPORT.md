# `quant_numeric3` Family Report

## Summary
- **Family:** `quant_numeric3` (CS knowledge graph)
- **Generator:** [generate.py](file:///C:/Users/rahul/Downloads/funda-41-ainum/bank/families/quant_numeric3/generate.py)
- **Output:** `bank/out/quant_numeric3.jsonl`
- **Total items:** 120 (60 `numeric`, 60 `mcq`) across 20 skills (6 items per skill: 2 `easy`, 2 `medium`, 2 `hard`).
- **Deterministic seed:** `0`

## Counts per Skill and Band

| Skill ID | Easy | Medium | Hard | Total | Formulas / Topics |
| --- | --- | --- | --- | --- | --- |
| `uniform_exponential` | 2 | 2 | 2 | 6 | $\text{Uniform}(a, b)$ CDF; $\text{Exp}(\lambda)$ survival $e^{-\lambda t}$; competing exponentials $P(X<Y) = \lambda_1/(\lambda_1+\lambda_2)$ |
| `sampling_distributions` | 2 | 2 | 2 | 6 | Standard error $\sigma/\sqrt{n}$; $\text{Var}(\bar{X}_1 - \bar{X}_2)$; one-sample $t$-statistic |
| `poisson_distribution` | 2 | 2 | 2 | 6 | $P(X=1) = \lambda e^{-\lambda}$; sum $P(X+Y \le 1)$; conditional $E[X \mid X+Y=n]$ |
| `point_estimation_unbiased` | 2 | 2 | 2 | 6 | MLE variance bias $-\sigma^2/n$; optimal inverse-variance weight; minimum combined variance |
| `pmf_pdf` | 2 | 2 | 2 | 6 | Discrete PMF normalization; continuous PDF normalization $c x^k$; $E[X] = \frac{k+1}{k+2}b$ |
| `normal_distribution` | 2 | 2 | 2 | 6 | $\text{Var}(aX+bY)$; lognormal $E[e^X] = e^{\mu+\sigma^2/2}$; lognormal $\text{Var}(e^X)$ |
| `expectation_variance` | 2 | 2 | 2 | 6 | $\text{Var}(aX+b) = a^2\text{Var}(X)$; $E[X^2] = \text{Var}(X) + E[X]^2$; $\text{Var}(X+Y)$ with correlation $\rho$ |
| `eigenvalues_eigenvectors` | 2 | 2 | 2 | 6 | Product of eigenvalues ($\det A$); larger eigenvalue of $2\times 2$ symmetric matrix; eigenvalue of $A^2 + cA$ |
| `central_limit_theorem` | 2 | 2 | 2 | 6 | Sum variance $n\sigma^2$; $\text{SD}(\hat{p}) = \sqrt{p(1-p)/n}$; CLT z-score for sum $S_n$ |
| `cdf` | 2 | 2 | 2 | 6 | $F(x_2)-F(x_1)$; median from $F(m)=0.5$; CDF of $\max(X_1,\dots,X_n)$ for $U(0,1)$ |
| `x_sliding_window` | 2 | 2 | 2 | 6 | Fixed-$k$ max subarray sum; min-length subarray with sum $\ge S$; count of subarrays with sum $= k$ |
| `x_recursion_and_backtracking_permutations` | 2 | 2 | 2 | 6 | $P(n, k)$; multiset word permutations; non-adjacent permutations $n! - 2(n-1)!$ |
| `x_partial_derivatives` | 2 | 2 | 2 | 6 | First partial $\partial f/\partial x$; mixed partial $\partial^2 f/\partial x\partial y$; directional derivative $D_u f$ |
| `x_frequency_counting` | 2 | 2 | 2 | 6 | Mode frequency; equal-value index pairs $\sum \binom{c_v}{2}$; Two-Sum pair count |
| `x_calculus_gradients` | 2 | 2 | 2 | 6 | $\|\nabla f\|_2^2$; maximum rate of increase $\|\nabla f\|_2$; 3D $\nabla f(p)\cdot v$ |
| `x_bias_variance_trade_off` | 2 | 2 | 2 | 6 | $\text{MSE} = \text{Bias}^2 + \text{Var} + \sigma^2$; solving for $|\text{Bias}|$; shrinkage estimator MSE |
| `taylor_two_var` | 2 | 2 | 2 | 6 | 1st-order Taylor approximation; 2nd-order quadratic term; 2nd-order Taylor of $e^{x+2y}$ |
| `step_counting` | 2 | 2 | 2 | 6 | Triangular double loop $n(n+1)/2$; triple loop $\binom{n}{3}$; halving-while-loop step count |
| `statistical_outliers` | 2 | 2 | 2 | 6 | Tukey upper fence $Q_3 + 1.5\,\text{IQR}$; outlier count via $1.5\,\text{IQR}$; modified z-score |
| `orthogonal_subspaces_projection` | 2 | 2 | 2 | 6 | Scalar projection $\frac{u\cdot v}{\|v\|}$; orthogonal residual $\|u-\text{proj}_v u\|^2$; projection onto 2D subspace $W\subset\mathbb{R}^3$ |
| **Total** | **40** | **40** | **40** | **120** | — |

## Candidate Skills Left Out (20 of 40)
The following candidate skills were excluded because they are primarily conceptual/recall-oriented, tooling-based, or overlap with the selected 20 skills:
- `x_statistics_questions`: meta-category overlapping with `sampling_distributions`, `expectation_variance`, and `central_limit_theorem`.
- `simulating_distributions`: code-generation/MC workflow without a single deterministic scalar key.
- `distributions_outliers`: overlaps with `statistical_outliers`.
- `bootstrap_subsampling`: stochastic resampling without a single closed-form key unless seeded.
- `x_calculus_derivatives`: overlaps with `x_partial_derivatives` and `x_calculus_gradients`.
- `var_models`: multi-equation matrix notation better suited to open-form derivations.
- `ts_outliers_anomalies`: overlaps with `statistical_outliers`.
- `ts_imputation`: overlaps with `x_missing_values` and time-series windows.
- `special_matrices`: primarily definition/property classification.
- `sn_data_bias`: conceptual sampling-bias taxonomy.
- `simple_partial_multiple_correlation`: overlaps with `dav_simple_regression` and `dav_multiple_regression`.
- `second_order_taylor_view`: overlaps with `taylor_two_var`.
- `risk_loss_decision`: conceptual decision-theory framing.
- `probabilistic_data_models`: conceptual modeling.
- `partial_derivatives`: overlaps with `x_partial_derivatives`.
- `normal_unknown_mean_variance`: overlaps with `sampling_distributions` ($t$-statistic).
- `nonparametric_regression`: conceptual/kernel bandwidth trade-offs.
- `nonparametric_density_estimation`: conceptual/Parzen window trade-offs.
- `nonlinear_regression`: overlaps with `dav_multiple_regression`.
- `nonconvex_optimization`: conceptual landscape properties.
