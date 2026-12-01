---
id: note_course_categorical_tables_odds
title: Contingency tables, independence and odds ratios
graph: econ
course_code: HSX48
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: contingency_table_structure, w: 0.30}
  - {skill: independence_expected_counts, w: 0.30}
  - {skill: odds_ratio_association, w: 0.40}
sources:
  - title: Penn State STAT 504, two-way tables and independence
    url: https://online.stat.psu.edu/stat504/lesson/3
    licence: Penn State (reference link)
  - title: Odds ratio, definition and interpretation
    url: https://en.wikipedia.org/wiki/Odds_ratio
    licence: CC BY-SA 4.0
---

A contingency table counts observations for each combination of two categorical variables. The sum along a row describes the number of observations in a row group. The sum down a column describes the number in a response category. If you want the response distribution within each group, divide each cell by its row total. Dividing by the grand total instead gives the joint proportion. Those denominators answer different questions.

## Describe a difference and compare against independence

For a binary outcome in a group, with outcome probability $p$, its odds are $p/(1-p)$. An odds ratio compares the odds in one group to those in another group. For a table whose two rows are $(a,b)$ and $(c,d)$ with success in the first column, the odds ratio for the first group relative to the second is $(a/b)/(c/d)=ad/(bc)$ when the denominators are nonzero. For example, an odds ratio of two means twice the odds. The probability ratio need not be two. State which outcome and group are in the numerator. Swapping one pair of levels reverses the ratio.

If group and outcome are independent, the model's expected proportion in each cell is the product of the two marginal proportions. Multiply by the total to get the expected count, or use the equivalent formula $E_{ij}=R_i C_j/N$. Compare with observed cell counts to see where the association comes from. An expected count is allowed to be fractional. Small expected counts are a reason to check the conditions for an asymptotic test. A zero cell can make the simple odds-ratio estimate zero or infinite, and an exact analysis or a model suited to sparse data may be preferable.

## Worked example

In a voluntary study-support programme, 30 of 50 students who attended a session completed a later exercise. Among 50 who did not attend, 20 completed it. The completion probabilities are $0.60$ and $0.40$. The odds of completion are $30/20=1.5$ and $20/30=2/3$. The odds ratio is $2.25$. The probability ratio is $1.5$. These numbers differ even though they are computed from the same observations.

The table has 100 students, 50 completions and 50 students with attendance. Under independence, the expected count in the attended-and-completed cell is $50(50)/100=25$. The observed count is 30. The difference is evidence of association within this sample, but attendance was voluntary, so the table alone cannot identify the causal effect of attending.

## Check yourself

If you switch the outcome to non-completion, the odds ratio is $1/2.25$ and the causal limitation remains. If each row is doubled with the same proportions, the odds ratio stays the same while the amount of evidence against independence can change.

Further reading [two-way tables](https://online.stat.psu.edu/stat504/lesson/3) and [odds ratios](https://en.wikipedia.org/wiki/Odds_ratio).
