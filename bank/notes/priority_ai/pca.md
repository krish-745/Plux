---
id: "note_priority_ai_pca"
title: "Projection and reconstruction in PCA"
graph: "cs"
course_code: "CSX21"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: pca, w: 1.0}
sources:
  - title: "Principal component analysis"
    url: https://scikit-learn.org/stable/modules/decomposition.html#pca
    licence: BSD-3-Clause
---

Principal component analysis gives new axes along directions of decreasing variance. The first principal axis is a unit vector giving the largest variance of the centered data. The next adds as much variance as possible subject to being orthogonal to the first, and later axes obey the same restriction. To work a projection exercise, subtract the training mean from the observation and take its dot product with an axis. This dot product is the observation's component score.

A covariance eigenvalue measures variance along the associated principal axis. The share explained by one component is its eigenvalue divided by the sum of all eigenvalues. For a multi-component target, sort eigenvalues largest first and add their shares until the target is met. For example, eigenvalues 6, 3 and 1 give shares 60%, 30% and 10%. Two leading components meet a target of 85%. A component with smaller variance can still be useful if the goal is prediction, since PCA does not use labels to rank axes.

To reconstruct after keeping only selected components, turn each score back into a vector by multiplying it by its corresponding axis. Add these retained contributions, then add the training mean. The omitted components form the residual. With orthonormal axes, the squared reconstruction error is the squared norm of the centered observation minus the sum of the squared retained scores. This shortcut works because the retained and discarded components are perpendicular.

## Worked example

Let the mean be (2,1) and the observation be (2,11). The centered observation is (0,10). Keep the unit axis (3/5,4/5). The score is 8, so the centered reconstruction is (24/5,32/5). After adding the mean, the estimated observation is (34/5,37/5). Its residual from the original observation is (−24/5,18/5). Squaring the two residual coordinates and adding gives 36. The orthogonality shortcut gives the same answer, 100−64 = 36.

## Check yourself

Suppose the covariance eigenvalues are 9, 5, 3 and 1. What fewest leading components explain at least three quarters of the training variance? The total is 18. One component explains 9/18. Two explain 14/18, which exceeds the target, so two suffice. As a separate check for a projection calculation, verify that the supplied axis has unit length. If the problem gives a direction vector instead, normalise it before interpreting the dot product as a score.

Fit the mean and PCA axes using training rows alone. Save those quantities to transform new observations consistently. Re-estimating the axes on a validation split would change the meanings of its component scores.
