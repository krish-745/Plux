---
id: "note_priority_ai_early_stopping"
title: "Tracing patience and the restored checkpoint"
graph: "cs"
course_code: "CSX26"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: early_stopping, w: 1.0}
sources:
  - title: "EarlyStopping"
    url: https://keras.io/api/callbacks/early_stopping/
    licence: Apache-2.0
---

Early stopping monitors a validation metric after each training epoch. When the metric fails to improve for a sustained run, training halts. The idea is to prevent additional training from hurting generalisation once a model starts fitting detail or noise specific to the training set. A model can continue to improve on training data long after its performance on held-out validation data levels off. For test evaluation, use a separate split that was not part of checkpoint selection.

Patience is the number of consecutive failures the training procedure tolerates according to its convention. The exercises here halt when the counter reaches the patience value. Set the first monitored epoch as the initial best unless the question specifies an initial baseline. When lower is better, a lower loss improves on the best. When a minimum improvement is specified, use the problem's rule for equality. If the improvement must exceed min_delta, an improvement equal to min_delta counts as a failure.

Keep two records while tracing the procedure. The first is the best qualifying metric and its epoch. The second is the number of consecutive epochs since the last qualifying improvement. A qualifying epoch replaces the best checkpoint and resets the counter. A failing epoch increments the counter and leaves the stored best alone. Compare with the best qualifying metric, rather than with the immediately preceding epoch or with a lower loss that failed the threshold. An implementation can save the best weights and restore them when training halts.

## Worked example

Validation losses are 20, 17, 16, 14, 14, 15. Improvements must exceed 2, with patience 2. Epoch 1 stores 20. Epoch 2 succeeds because the loss fell by 3, and stores 17. Epoch 3 fails because its gain is 1. Epoch 4 succeeds because 17−14 equals 3, resetting the counter and storing epoch 4. Epochs 5 and 6 both fail. Training stops at epoch 6 and restoration returns epoch 4. The minimum-delta comparison at epoch 4 uses 17, the last qualifying best.

## Check yourself

Take validation losses 8, 6, 7, 6, 5 with strict improvement and patience 2. Epoch 2 stores a best loss of 6. Epoch 3 has one failure. Epoch 4 equals the best and supplies the second consecutive failure. Training stops before epoch 5, so even though the list includes a lower loss at the next epoch, the restoration can use only epoch 2. Distinguish epochs actually run from hypothetical later values.
