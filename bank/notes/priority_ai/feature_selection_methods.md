---
id: "note_priority_ai_feature_selection_methods"
title: "Comparing a filter, a wrapper and embedded selection"
graph: "cs"
course_code: "CSX21"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: feature_selection_methods, w: 1.0}
sources:
  - title: "Feature selection"
    url: https://scikit-learn.org/stable/modules/feature_selection.html
    licence: BSD-3-Clause
---

Feature selection chooses input columns to retain in a model. A filter ranks or screens features by a statistic computed before fitting the final predictor. For example, a variance filter can remove constant columns, which cannot distinguish observations. A supervised filter can rank columns by their individual association with a training label. Screening columns independently is fast, but an individual statistic can miss interactions between features.

A wrapper evaluates subsets by fitting a predictor and scoring it. A forward wrapper starts with the empty subset and tries adding each remaining feature. It keeps the addition with the best validation score under the stated selection rule, then repeats. Backward selection begins with a larger subset and tries removals. These methods are greedy. The best first feature can be absent from the best pair. Exhaustive search can catch this, but the number of subsets increases exponentially with the number of available features.

Embedded approaches obtain a selection signal from the fitted model. L1 regularisation can produce exact zero coefficients, so the nonzero coefficients provide a sparse set of retained features. Some other estimators assign importance scores used for elimination. Selection based on coefficient magnitudes depends on how features were scaled and how the regularisation strength was chosen. If scores or selection rules use labels, fit the selector within the training split of each validation fold. Choosing features using held-out labels leaks information into the reported score.

## Worked example

Suppose the single-feature validation scores are A=76, B=74 and C=73. The pair scores are AB=78, AC=80 and BC=87. A two-step greedy forward wrapper first selects A. It can now reach AB or AC and chooses AC, with score 80. The highest-scoring pair overall is BC at 87. The 7-point gap comes from the first greedy choice. If the problem defines a feature-count penalty, apply it to every candidate before comparing models of different sizes.

## Check yourself

A filter retains features with variance at least 2. For variances (1,2,3), it keeps the last two columns and drops the first. An embedded selector later fits coefficients (0,−4) for the retained columns. Under a nonzero-coefficient rule, only the last original column remains. Its negative sign is irrelevant to whether it is selected. Check each stage in order and use the original IDs if the problem asks you to report feature names. Apply the fitted stages in the same order to new records.

Record both the final subset and the rule that gave it.
