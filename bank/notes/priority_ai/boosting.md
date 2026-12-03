---
id: "note_priority_ai_boosting"
title: "Updating residuals and weights in boosting"
graph: "cs"
course_code: "CSX21"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: boosting, w: 1.0}
sources:
  - title: "Ensemble methods"
    url: https://scikit-learn.org/stable/modules/ensemble.html
    licence: BSD-3-Clause
---

Boosting trains an ensemble of weak learners in sequence. The next learner uses information about where the current ensemble performs poorly. Different boosting algorithms encode this information in different ways. For a squared-loss gradient boosting regressor, the negative gradient at the current prediction is the target minus that prediction, also called the residual. The next weak learner is fit to those residuals. The existing prediction then receives the new learner's output multiplied by the learning rate.

The residual changes after every prediction update. If a correction equals the current residual and the learning rate is one half, the update removes one half of the remaining error at that point. Another correction uses the new residual, so two updates reduce the original residual to one quarter. A weak learner seldom fits all residuals exactly. Problems that assume an exact correction at one point allow a simple trace and help isolate the effect of shrinkage.

AdaBoost classification assigns weights to training examples. A boosting round can increase the influence of misclassified examples, so the following learner pays more attention to them. After a weight update, normalise so the weights sum to one. A learner's weighted error is the sum of the current weights for examples it misclassifies. When combining binary learners labelled −1 and +1, multiply each prediction by its learner weight and sum. The sign of the resulting score supplies the ensemble class if the score is nonzero.

## Worked example

Consider four equally weighted examples. A weak learner misclassifies the first and fourth. A simplified update doubles mistaken weights, holds the others fixed, and renormalises. Before normalising, the weights are proportional to (2,1,1,2). After normalising, they are (1/3,1/6,1/6,1/3). Now suppose the next learner misclassifies examples one and two. Its weighted error is 1/3+1/6=1/2. Using the initial uniform weights happens to give the same total in this setup, but it would differ if the learner missed the two heavier examples.

## Check yourself

A gradient boosting prediction is 4, the target is 10, the next learner's output is 5, and the learning rate is 1/5. The update adds 1, yielding a prediction of 5. The new residual is 5. Here the first residual was 6, so the fitted weak learner output differed from the residual. This distinction matters when tracing actual models. For checking arithmetic, always write the current prediction, the learner output, and the learning rate before computing the next prediction.
