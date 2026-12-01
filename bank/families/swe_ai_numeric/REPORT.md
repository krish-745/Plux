# Software and AI engineering numeric family (`swe_ai_numeric`)

162 deterministic items for seed 0: 108 numeric, 54 multiple choice. Graph cs (skills in `seed_data/kg/cs`).
Output: `bank/out/swe_ai_numeric.jsonl`, written by `python -m bank.families.swe_ai_numeric.generate`.

## Counts per skill and band

| Skill | easy | medium | hard |
|---|---|---|---|
| sql_select_where | 3 | 3 | 3 |
| sql_joins | 3 | 3 | 3 |
| sql_aggregation | 3 | 3 | 3 |
| sql_subqueries | 3 | 3 | 3 |
| recursion_vs_iteration | 3 | 3 | 3 |
| merge_sort | 3 | 3 | 3 |
| quick_sort | 3 | 3 | 3 |
| x_big_o | 3 | 3 | 3 |
| x_hashmap_hashset | 3 | 3 | 3 |
| classification_metrics | 3 | 3 | 3 |
| ds_model_evaluation | 3 | 3 | 3 |
| regression_metrics | 3 | 3 | 3 |
| sigmoid_log_loss | 3 | 3 | 3 |
| logistic_regression_intro | 3 | 3 | 3 |
| regularization_l1_l2 | 3 | 3 | 3 |
| linear_regression_gradient_descent | 3 | 3 | 3 |
| ds_decision_trees | 3 | 3 | 3 |
| attention_in_generative_models | 3 | 3 | 3 |

Each skill has 9 items: 3 per level, and variants 0 and 2 are numeric, variant 1 is multiple choice.

## Difficulty

Parts by level: easy (1, 1, 2), medium (2, 2, 3), hard (3, 3, 4). Calculation is 1 + level + (1 if mcq), capped at 4. Raw totals: easy 5 to 6, medium 9 to 10, hard 13 to 14.

## Formulas and keys

- SQL (4 skills): sqlite3 in-memory query vs a plain Python filter, join, group or subquery.
- Recursion: direct execution vs an iterative loop; fib call count vs 2 fib(n+1) - 1; halving steps vs bit length.
- Merge sort: top-down comparison count vs bottom-up count (identical for lengths 4 and 8).
- Quicksort: Lomuto pivot index vs the rank of the pivot; value at index 0 vs the first smaller element.
- Big-O: loop nests counted at n = 32, 64 vs closed form at n = 128, 256; exponent by log2 ratio, rounded.
- Hash set and map: built-in set and dict vs a list with linear membership, or association list.
- Classification and evaluation: formulas on the four counts vs counts over (truth, prediction) pairs.
- Regression metrics: MSE, MAE and R-squared by direct sums vs the expanded square identity and sum of positive parts.
- Sigmoid and log-loss: 1/(1+exp(-z)) vs 0.5 (1 + tanh(z/2)); log-loss in ln form vs softplus form.
- Logistic intro: sigmoid of a two-feature score; threshold count; log-loss bias gradient sigma(z) - y.
- Ridge (1-D): sum(xy) / (sum(x^2) + lambda) exact vs float with limit_denominator. Lasso: sign(z) max(|z| - lambda, 0) by threshold test vs sorted bisect count.
- Gradient descent: per-point loop vs expanded sums, learning rate as a fraction.
- Decision trees: Gini as 1 minus squared shares, and as 2pq for the weighted split; information gain by log2 vs natural log.
- Attention: scores q dot k divided by sqrt(4) = 2 exact; softmax direct vs max-shifted.

Irrational values are rounded to 3 decimal places in both methods before comparing.

## Left out

- No real dataset, no sklearn, no model training beyond one or two gradient steps.
- No multi-head attention, no masking, no deeper trees, no lasso beyond one soft-threshold step.
- Big-O items use loop nests with exponents 1 to 3 only, so no log factors appear in numeric keys.
- Table names and values are invented; no text from any course or book.

## Tests

`bank/families/swe_ai_numeric/test_gen.py`: every item passes `check_item`; `check_spread` is empty; stems unique; no stem repeats a sentence (table rows excluded); answer form stated once for numeric items; solutions 1 to 5 sentences; 20 sampled items re-solved; rerun is byte-identical to `bank/out/swe_ai_numeric.jsonl`; mcq reasons match the key.
