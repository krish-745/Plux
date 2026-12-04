---
id: note_course_cv_image_filters
title: Pixels, linear filters and edge detection
graph: cs
course_code: CSX28
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: digital_image_representation, w: 0.20}
  - {skill: image_capture_sampling, w: 0.10}
  - {skill: image_convolution, w: 0.45}
  - {skill: edge_detection, w: 0.25}
sources:
  - title: Digital image, raster image representation
    url: https://en.wikipedia.org/wiki/Digital_image
    licence: CC BY-SA 4.0
  - title: Kernel in image processing, convolution and boundary handling
    url: https://en.wikipedia.org/wiki/Kernel_(image_processing)
    licence: CC BY-SA 4.0
  - title: Sobel operator, discrete gradient approximation
    url: https://en.wikipedia.org/wiki/Sobel_operator
    licence: CC BY-SA 4.0
---

An image can be represented as an array indexed by row and column. A grayscale pixel holds one intensity. A colour image may hold three values per location, such as red, green and blue. An unsigned eight-bit channel represents 256 levels, from 0 to 255. Sampling chooses the locations where an image is measured. Quantisation chooses the discrete levels available to represent those measurements. Reducing the spatial resolution and reducing the number of intensity levels can remove different detail.

## Compute one filter output

A linear filter forms a weighted sum of the pixels near the current position. A small grid of weights is the kernel. Correlation places the weights over the neighbourhood directly. Convolution rotates the kernel by 180 degrees before applying the weighted sum. If that rotation leaves the weights unchanged, both conventions give the same result. A derivative kernel can give the opposite sign when its orientation flips.

At the image boundary some neighbouring samples lie outside the array. You can compute output only where the neighbourhood fits, pad with zeros, repeat the nearest sample or reflect samples according to a defined rule. Zero padding can create an artificial difference at a bright boundary. Always identify the padding rule when comparing numerical outputs with a library or with another student's calculation.

A blur typically gives neighbours positive weights that sum to one, so a constant patch stays constant away from boundaries. A derivative filter uses positive and negative weights with total zero, so a constant patch gives zero. The Sobel operator estimates intensity change along an image axis. It combines a difference along one dimension with smoothing along the perpendicular dimension. Use signed or floating-point intermediate values so a negative response is preserved.

## Worked example

Use the one-dimensional row `[10, 10, 70]` as the neighbourhood of the middle pixel. A uniform three-sample averaging filter gives `(10+10+70)/3 = 30`. A centred difference using correlation with `[-1, 0, 1]` gives `-10 + 70 = 60`. The average changes the estimated intensity at the centre. The difference measures a local increase from left to right. If you flip the difference kernel for convolution, its response is `-60`.

For a constant row `[70, 70, 70]`, the same average gives 70 and the difference gives zero. Testing constant inputs is a quick way to catch a missing normalisation or weights with the wrong sum.

## Check yourself

Apply the same rules to `[60, 20, 20]`. The average is `100/3` and the correlation response is `-40`. If a filter reports zero on that decreasing edge, check whether the signed result was clipped before its magnitude was computed.

Further reading [digital image representation](https://en.wikipedia.org/wiki/Digital_image), [image kernels](https://en.wikipedia.org/wiki/Kernel_(image_processing)) and [the Sobel operator](https://en.wikipedia.org/wiki/Sobel_operator).
