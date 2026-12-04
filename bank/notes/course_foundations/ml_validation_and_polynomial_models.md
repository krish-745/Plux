---
id: note_course_ml_validation_polynomial_models
title: Cross-validation and polynomial model selection
graph: cs
course_code: CSX21
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: nonlinear_regression, w: 1.0}
sources:
  - title: An Introduction to Statistical Learning, second edition, chapter 5 Resampling Methods and chapter 7 Moving Beyond Linearity
    url: https://www.statlearning.com/
    licence: Springer (reference link)
  - title: Scikit-learn User Guide, Cross-validation
    url: https://scikit-learn.org/stable/modules/cross_validation.html
    licence: BSD 3-Clause (reference link)
---

Polynomial regression adds features such as $x^2$ and $x^3$ to the design matrix. The prediction can curve as a function of $x$, while the coefficients still enter linearly. For instance, $\hat y=b_0+b_1x+b_2x^2$ is a degree-two polynomial model that can be fitted by least squares. In exact arithmetic, adding columns to an ordinary least-squares fit cannot increase its minimum training residual sum of squares, because setting the new coefficients to zero recovers the old fit. A smaller training loss alone is therefore weak evidence for increasing the degree.

## Use held-out errors to choose a degree

In $k$-fold cross-validation, divide the training data into $k$ folds. For each candidate degree, train on all folds except one and evaluate on the omitted fold. Rotate the omitted fold so that each observation receives a prediction from a model that did not train on it. Use the same splits for each candidate. For squared error, add the held-out squared residuals and divide by their count to give every observation equal weight, including when folds are unequal. Fit any scaler or other data-dependent preprocessing inside each training fold.

Choose splits that reflect the use case. Repeated records from the same person may need to stay together. Forecasting future observations usually calls for ordered splits, with training data earlier than the validation data. When the chosen degree is selected using validation results, use a separate untouched test set or an outer cross-validation loop to estimate its performance. Repeatedly selecting a model based on the test errors turns the test set into another validation set.

## Worked example

Fit candidates of degrees 1, 2 and 5 to the same training dataset using three equal-size folds. Suppose the held-out mean squared errors are $(10,8,12)$ for degree 1, $(5,7,6)$ for degree 2 and $(3,14,10)$ for degree 5. The mean scores are 10, 6 and 9 respectively. Degree 2 wins by the validation criterion, even though degree 5 does best on the first fold. Refit degree 2 on the entire training set before evaluating it once on the untouched test set.

Assess extrapolation separately. A polynomial that behaves reasonably over the observed range can have unexpectedly large predictions outside it. Even a low validation score may provide little evidence about values beyond the domain represented in the folds.

## Check yourself

Two hypothetical folds have 10 and 20 observations, with mean squared errors of 4 and 7. What is the pooled held-out mean squared error? It is $(10 \cdot 4+20 \cdot 7)/30=6$. The simple average, 5.5, gives the smaller fold too much weight.

Further reading [resampling and polynomial models](https://www.statlearning.com/) and [cross-validation split strategies](https://scikit-learn.org/stable/modules/cross_validation.html).
