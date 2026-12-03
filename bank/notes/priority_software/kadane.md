---
id: note_priority_software_kadane
title: Maximum contiguous sums with Kadane's algorithm
graph: cs
course_code: x_l1_dsa
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: x_kadane_s_algorithm, w: 1.0}
sources:
  - title: CP-Algorithms, Search the subarray with the maximum or minimum sum
    url: https://cp-algorithms.com/others/maximum_average_segment.html
    licence: CC BY-SA 4.0
---

The maximum-subarray problem asks for one contiguous run of an array with the largest sum. Contiguous means all the entries between the chosen endpoints must be included. To solve it, first settle whether an empty run is allowed. When you require a nonempty run, an all-negative array has a negative answer. A definition that allows an empty run gives zero in that case. This changes the base case of the algorithm.

## Keep two quantities

At each index, keep the largest sum of a nonempty run ending exactly there. Every run ending at the current index is either a run of the single current value or an extension of a run ending at the previous index. For extensions, the best previous run gives the best current extension because they all add the same current value. Compare these two cases and keep the larger sum.

The final answer is the largest of these ending sums across all positions. Track that value as you scan so you need only constant auxiliary space for the sum. Starting and ending positions can also be recovered. Keep the current start index and reset it when starting a run gives a larger sum. Record both endpoints whenever the global best improves. If the problem has a tie rule, use it consistently for the reset and global update.

This scan takes time proportional to the array length. An independent test for small arrays can enumerate every possible pair of start and end indices, calculate each corresponding sum, and compare the maximum. Try tests with a single entry, all negative values, equal best sums, and a best run that appears before the final position.

## Worked example

Take the values negative three, four, negative one, two, and negative eight. The best sums ending at the five positions are negative three, four, three, five, and negative three. At the second position the scan starts over at four, because including the first value would leave a smaller run. At the fourth position the best run extends from the second position through four, negative one and two. It has sum five. Adding the final value reduces that run to negative three. The best sum over the full scan remains five.

A compact test compares the answer with exhaustive enumeration. Runs ending at the fourth position have sums two, five, one and two for the four possible starts. That confirms five is the best sum ending there.

## Check yourself

For negative five, negative two and negative four, compute the largest nonempty contiguous sum. The best ending sum restarts at each new value when including the previous negative sum would lower it. The largest encountered sum is negative two, from the run containing only the middle value.
