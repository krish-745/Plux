# quant_units1: code-keyed questions

Items: 144 (12 skills x 12).

| Skill | Easy | Medium | Hard | Total |
|---|---:|---:|---:|---:|
| `bagging` | 4 | 4 | 4 | 12 |
| `bayes_classifier` | 4 | 4 | 4 | 12 |
| `bayes_decision_theory` | 4 | 4 | 4 | 12 |
| `bayes_minimax_estimators` | 4 | 4 | 4 | 12 |
| `beta_gamma` | 4 | 4 | 4 | 12 |
| `bootstrap_subsampling` | 4 | 4 | 4 | 12 |
| `cosine_similarity_ranking` | 4 | 4 | 4 | 12 |
| `misclassification_cost` | 4 | 4 | 4 | 12 |
| `normal_unknown_mean_variance` | 4 | 4 | 4 | 12 |
| `kernel_density_estimation` | 4 | 4 | 4 | 12 |
| `nonparametric_density_estimation` | 4 | 4 | 4 | 12 |
| `simple_partial_multiple_correlation` | 4 | 4 | 4 | 12 |

## Computations and question shapes

- `bagging`: majority output from prediction labels; alternate shape finds the absolute vote margin.
- `bayes_classifier`: MAP class from prior-likelihood scores; alternate shape normalizes the scores for P(C1|x).
- `bayes_decision_theory`: choose the lower posterior-risk action; alternate shape computes the minimum risk value.
- `bayes_minimax_estimators`: compare row-wise maximum losses; alternate shape reports the minimum worst-case loss.
- `beta_gamma`: Beta-Bernoulli predictive mean and integer-shape Gamma mean, both with exact fractions.
- `bootstrap_subsampling`: average listed resample means; alternate shape computes the population variance of those means.
- `cosine_similarity_ranking`: rank candidates by cosine; alternate shape computes a squared cosine score.
- `misclassification_cost`: weighted sum of false-positive and false-negative costs; alternate shape computes the signed difference.
- `normal_unknown_mean_variance`: one-sample t statistic with unknown variance; alternate shape calculates the estimated standard error.
- `kernel_density_estimation`: uniform-kernel density count divided by n times 2h; alternate shape counts observations in the support.
- `nonparametric_density_estimation`: one-dimensional kNN density k/(2nr); alternate shape finds the kth-neighbour radius.
- `simple_partial_multiple_correlation`: partial correlation from three pairwise correlations; alternate shape reports the simple x-y correlation.

## Difficulty by band

The easy, medium, and hard builders use progressively larger counts and values. KDE grows from 3 to 5 to 8 observations; kNN grows from 4 to 6 to 9 observations; the t-statistic sample sizes are 4, 9, and 16.

## Reviewer changes

- Added two computation shapes per skill, including per-item nudge and step hints tied to safe input values.

## Skills skipped

No assigned skill was skipped. Other entries in the task list were outside this 36-skill batch; they were not classified as recall-only or opinion-only.
