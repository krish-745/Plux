# Probability and statistics item-family report

The hard tier now uses multi-step or non-obvious constructions: conditional counting, two-draw Bayes, complements, three-set inclusion-exclusion, indicator expectations, pooled estimates, confidence intervals and decisions, transformations, regression residuals and a plug-in MLE. Probability keys are checked by finite enumeration; statistics keys are checked against NumPy. No items were dropped for a disagreement with the independent check at seed 0.

| Family | Easy MCQ / numeric | Medium MCQ / numeric | Hard MCQ / numeric | Total |
| --- | --- | --- | --- | --- |
| Probability | 34 / 35 | 13 / 18 | 25 / 25 | 150 |
| Statistics | 13 / 22 | 13 / 15 | 11 / 16 | 90 |

Raw difficulty counts (raw score: item count):

- Probability: 4: 10, 5: 6, 6: 18, 7: 35, 8: 25, 9: 1, 10: 5, 12: 18, 13: 23, 14: 9.
- Statistics: 4: 3, 5: 3, 6: 13, 7: 16, 8: 6, 9: 10, 10: 9, 11: 3, 12: 17, 13: 7, 14: 3.

Each band has at least three raw scores, and no score contains more than 40% of a family. Scores use method-specific concepts, solution steps and insight, plus the arithmetic workload of the actual item. Medium probability examples now include unequal-prior Bayes and the complement of a two-set union. Small paired statistics samples keep the easy calculations manageable; statistics also passes the skill spread check across 20 tested seeds.

Numeric-only instructions now appear only on numeric items; MCQ stems omit the exact-value, rounding and binary-entry instructions. Both families pass `check_spread`. MCQ answer keys A/B/C/D are 18/18/18/18 for probability and 9/9/9/10 for statistics. The tests also check reproducible output and answer agreement; statistics checks 20 seeds for duplicate questions and numerically duplicate MCQ options.

Five hard examples (the outputs contain the full items):

1. Three fair four-sided dice sum to 6. Given the sum, find the chance at least one die is 1. Of the 10 ordered outcomes with sum 6, one has no 1, so the answer is **9/10**.
2. Choose one of two equally likely 10-ball urns with 3 and 9 red balls. Two draws without replacement are red. The two-red likelihoods are 6/90 and 72/90; the posterior for the first urn is **1/13**.
3. Three groups have sizes 6, 6 and 6; pairwise overlaps 4, 2 and 4; and triple overlap 2. Inclusion-exclusion gives 18 - 10 + 2 = **10** people in at least one group.
4. Pool samples [3, 6, 4, 6, 10, 1] and [8, 10, 5, 5], with known standard deviation 2 and critical value 2. The pooled mean is 5.8, and the lower confidence endpoint is 5.8 - 4/sqrt(10) = **4.535** to three decimals.
5. Fit y on x for [(3, 8), (2, 7), (3, 5), (8, 13), (2, 4), (8, 18)]. The fitted slope is about 1.70968 and intercept about 1.75806; the first prediction is about 6.8871, so its residual is **1.113** to three decimals.

Verification:

```text
kb\.venv\Scripts\python.exe -m bank.families.probability.gen
kb\.venv\Scripts\python.exe -m bank.families.statistics.gen
kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider
..................                                                       [100%]
18 passed in 0.93s
```

The files are left uncommitted as requested. No network or model API was used. The repository's Entire Brain brief failed because its brain plugin is not installed.
