---
id: "note_priority_ai_da_logistic_classification"
title: "Reading logistic scores, probabilities and odds"
graph: "cs"
course_code: "CSX15"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: da_logistic_classification, w: 1.0}
sources:
  - title: "Logistic regression"
    url: https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression
    licence: BSD-3-Clause
---

A binary logistic model computes a linear score z by adding an intercept and a weighted sum of the input features. It maps that score to a positive-class probability using the sigmoid p = 1/(1 + exp(−z)). The probability increases with z. At z = 0, it equals 1/2, so a classifier with a 1/2 threshold can compare scores directly with zero. If a problem says ties go to class 1, a score of zero predicts 1.

Odds and probability are different ways of describing the same prediction. For probability p, the odds ratio for positive versus negative is p/(1−p). An odds ratio r converts to probability r/(1+r). The score z is the natural logarithm of the odds ratio. If z increases by an amount d, the odds are multiplied by exp(d). Two feature changes add their contributions to the score and multiply their effects on the odds. A doubling of odds can have very different probability effects depending on the starting point.

Interpret a feature coefficient while holding all other features fixed. A coefficient gives the change in log-odds for a one-unit feature increase. The effect on probability depends on the initial score. For example, predictions already near one have little room to rise, while middle-range predictions can move by a larger amount. The decision threshold comes from the task. A screening system can use a different threshold from a system where false positives are expensive.

## Worked example

Take z = −4 + 2x₁ + x₂, and let x₂ = 1. At x₁ = 1, the score is −1 and the probability is below 1/2. At x₁ = 2, the score is 1 and the probability is above 1/2. To get the boundary exactly, solve −3 + 2x₁ ≥ 0. This gives x₁ ≥ 3/2, and the first positive integer input that predicts class 1 is 2. We used the sigmoid's monotonicity without evaluating any exponential.

## Check yourself

If positive odds are 2:3 and a feature change triples those odds, the new odds are 6:3. Convert using positive mass over total mass. The new probability is 6/9 = 2/3, whereas the starting probability was 2/5. In a word problem, check whether a multiplier is attached to odds or to probability before applying it.

One practical check is to test the threshold at z = 0 before doing other arithmetic. If your conversion returns a value other than one half there, revisit the sign inside the exponential and the order of the odds.
