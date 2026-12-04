---
id: "note_priority_ai_matrix_factorization_embeddings"
title: "Scoring with latent user and item factors"
graph: "cs"
course_code: "CSX40"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: matrix_factorization_embeddings, w: 1.0}
sources:
  - title: "Matrix Factorization"
    url: https://developers.google.com/machine-learning/recommendation/collaborative/matrix
    licence: CC-BY-4.0
---

Matrix factorisation represents a user and an item by short vectors of latent factors. The dot product of those vectors estimates a preference or rating. Pair factors in the same coordinate, multiply them, and add the products. If the model includes biases, add the global offset, user bias, and item bias to the dot product. Biases allow the model to capture broad tendencies separately from interactions. For example, a user may give high ratings overall, and a popular item may receive a high base score regardless of the user.

A factor model stores compact vectors and can score pairs that were absent from training data. During fitting, the loss commonly compares predictions against observed ratings or interactions and adds regularisation to keep the factors from growing unnecessarily. Missing entries require an explicit modelling choice. In an observed-rating objective, sum errors on observed entries only. A system based on implicit feedback can give some missing entries weight as possible negative evidence. The exercise must specify which rule applies.

When ranking two items for the same user, the global and user biases cancel in the score difference. The item bias can still change the order. Two item vectors with the same norm can give different dot products with a user's vector because the direction of alignment matters. Likewise, raw inner product can favour vectors with a larger norm. The scoring function is part of the recommendation design and must match the assumptions of the problem.

## Worked example

Use a user vector (2,1), global bias 3, and user bias −1/2. Item A has factors (1,2) and bias 1/2. Item B has factors (2,0) and bias 0. Both dot products equal 4. A's prediction is 4+3−1/2+1/2=7, while B's is 4+3−1/2=13/2. For this pair, the difference is 1/2. Computing only the latent scores would give a tie because the differing item biases supply all the separation.

## Check yourself

Assume zero biases and let a user have unknown factors (a,b). Observed item factors (1,0) and (1,1) have ratings 3 and 7. The first observation gives a=3. Substitution in the second gives b=4. An item with factors (2,−1) receives score 2(3)−4=2. This tiny exact fit illustrates how observations constrain latent factors. A real fit usually has many users and items, noisy ratings, and more unknowns, so it uses an optimisation procedure.

When computing a score by hand, write factor products and bias terms separately. This makes it easier to spot a missing coordinate or a bias counted twice.
