---
id: "note_priority_ai_dropout"
title: "Following masks and scaling in dropout"
graph: "cs"
course_code: "CSX26"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: dropout, w: 1.0}
sources:
  - title: "torch.nn.Dropout"
    url: https://docs.pytorch.org/docs/stable/generated/torch.nn.Dropout.html
    licence: BSD-3-Clause
---

Dropout applies a random binary mask to activations during training. Each masked activation sends zero downstream. The dropout probability p is the chance of masking an activation, and the keep probability is q = 1−p. In the independent version, every activation gets its own random draw. When a question gives a realised mask, one means keep and zero means drop. Treat the mask as given in that case and compute the resulting tensor directly.

In inverted dropout, a retained value x becomes x/q in the training pass. Its expected value stays x because q × (x/q) + (1−q) × 0 = x. Standard inverted dropout therefore uses the identity operation at inference, with no need for extra scaling. The preservation statement concerns expectation over masks. A single training pass can produce a much larger or smaller sum than evaluation mode, and later nonlinear layers can change how those training-time fluctuations propagate.

For n independent activations with common keep probability q, the expected retained count is nq. The probability that exactly k survive is the number of ways to choose k keep positions times q to the power k and (1−q) to the power n−k. This counts all masks with the required number of ones. The size of the retained activations matters for summed output, but has no effect on the retained count when keep probabilities are fixed.

## Worked example

Suppose activations are (2,4,6), q = 1/2, and the mask is (1,0,1). Multiplying by the mask first gives (2,0,6). Scaling the kept values by 1/q gives (4,0,12), with total 16 for this pass. The unmasked total was 12. If we average repeated mask draws, each coordinate's expected value returns to its original value, so the expected total is 12.

## Check yourself

One activation has value 3, q = 1/2, and independent masks across two passes. In one pass the output is either 0 or 6 with equal chances. The mean is 3. The mean square is 18, so the variance is 18−9 = 9. In two passes, the chance of masking this activation both times is 1/4. Mask probabilities describe a random experiment, so the same original activation can be retained on one pass and removed on the next. During evaluation, keep the original value in both passes to remove that source of randomness.

With independent masks, variances add when you sum activation outputs. With a shared mask, outputs can move together. Use the independence assumption only where the exercise or implementation supplies it.
