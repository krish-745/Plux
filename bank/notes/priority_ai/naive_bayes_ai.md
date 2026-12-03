---
id: "note_priority_ai_naive_bayes_ai"
title: "Scoring and normalising naive Bayes classes"
graph: "cs"
course_code: "CSX13"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: naive_bayes_ai, w: 1.0}
sources:
  - title: "Naive Bayes"
    url: https://scikit-learn.org/stable/modules/naive_bayes.html
    licence: BSD-3-Clause
---

A naive Bayes classifier constructs a score separately for every candidate class. Start with the class prior, the chance of seeing that class before observing the input. Multiply it by the feature likelihoods for the observed input under that class. The classifier compares these unnormalised scores to choose a label. To get posterior probabilities, divide each score by the sum of scores across candidate classes.

The independence assumption applies within a class. Under this assumption, the joint likelihood of several observed feature states is the product of their individual conditional likelihoods. Two features may still be correlated across the entire dataset. For Bernoulli naive Bayes, each feature has binary present and absent states. If the probability of presence under class A is p, an absent feature contributes 1−p to class A's likelihood. A question that lists probabilities for the actual observed states has already done this conversion.

A zero likelihood from a small sample can force the entire class score to zero. Add-one smoothing for a binary feature adds one pseudo-count to the present state and one to the absent state. If a class has n training records and the feature appears in c of them, the smoothed presence probability is (c+1)/(n+2). The absent probability is (n−c+1)/(n+2). Multinomial naive Bayes uses a different denominator based on the number of token categories and their counts, so keep the variant clear.

## Worked example

Classes A and B have priors 2/3 and 1/3. The input contains X and omits Y. For A, probabilities of X present and Y present are 3/4 and 1/2. For B, they are 1/2 and 1/4. A receives score (2/3)(3/4)(1/2) = 1/4. B receives score (1/3)(1/2)(3/4) = 1/8. The scores add to 3/8. Dividing gives posterior probabilities 2/3 and 1/3. The absence of Y mattered for both scores and used a different complement for each class.

## Check yourself

Suppose class A has four records and X appears in none. The add-one smoothed chance of observing X is (0+1)/(4+2) = 1/6. The chance of an absence is 5/6. Check that the probabilities sum to one before using them. On a larger input, each additional feature state contributes another factor. The product can become numerically tiny, which is why implementations often accumulate log-likelihoods and add the log prior.

If a question asks only for the predicted class, compare the unnormalised scores directly. The normalisation denominator is the same for every class. If it asks for the chance of the winning class, keep the losing class's score in the denominator.
