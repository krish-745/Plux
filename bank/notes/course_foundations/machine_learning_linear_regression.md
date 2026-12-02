---
id: note_course_ml_linear_regression
title: Least squares, gradient descent and model evaluation
graph: cs
course_code: CSX21
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: ml_definition_tasks, w: 0.20}
  - {skill: least_squares_normal_equation, w: 0.40}
  - {skill: linear_regression_gradient_descent, w: 0.40}
sources:
  - title: Google Machine Learning Crash Course, linear regression
    url: https://developers.google.com/machine-learning/crash-course/linear-regression
    licence: CC BY 4.0
  - title: Linear least squares, normal equations
    url: https://en.wikipedia.org/wiki/Linear_least_squares
    licence: CC BY-SA 4.0
---

When a model predicts a numerical measurement such as a temperature or duration, the task is usually regression. Classification predicts a category or probabilities over categories. Clustering groups observations without supplied class labels. Choosing the task determines how you define a good prediction, how you split your data, and what kind of error you report.

In one-variable linear regression, a model predicts $\hat y=a+bx$ using an intercept $a$ and a slope $b$. Use $X$ for the design matrix, including a column of ones for the intercept. The least-squares objective is the sum of squared residuals. The residual for observation $i$ is $y_i-\hat y_i$. Squaring gives large errors greater influence than small errors and makes the objective differentiable.

## Two ways to fit the model

Setting the gradient to zero gives the normal equations $X^T X\beta=X^Ty$, where $\beta$ contains all coefficients. A full-column-rank design has a unique least-squares solution. In a practical numerical implementation, prefer a least-squares solver using a stable factorisation. Forming the squared matrix can amplify conditioning problems, and an exact inverse may be unavailable when features repeat.

Gradient descent updates the coefficients in the direction that reduces the objective locally. With the loss written as half the mean squared error, the gradient is $X^T(X\beta-y)/n$ for $n$ rows. Take the current coefficients and subtract the learning rate times that gradient. The learning rate determines the size of each step. Very large steps can overshoot. Measuring two features on very different scales can make a single learning rate inefficient.

## Worked example

Consider observations $(0,1), (1,3), (2,5)$. The training line $1+2x$ matches all three observations and therefore has zero squared error. To see one gradient step, start with both coefficients zero. The residuals written as predictions minus observations are $-1, -3, -5$. The average gives intercept gradient $-3$. The average after multiplication by $x$ gives slope gradient $-13/3$. A step of size $0.1$ gives new coefficients $0.3$ and approximately $0.433$.

If all three observations were used to fit the line, their zero error is a training result. A claim about generalisation needs separate data. A validation set can help choose settings and a test set can estimate performance once the choices are fixed. For time-ordered data, a split based on observation time helps avoid training on the future.

## Check yourself

For the fitted line, a new observation at $x=3$ has measured value 8. The prediction is 7 and the squared error is 1. If you refit the model using this point, set aside new observations to estimate generalisation.

Further reading [linear regression](https://developers.google.com/machine-learning/crash-course/linear-regression) and [least-squares equations](https://en.wikipedia.org/wiki/Linear_least_squares).
