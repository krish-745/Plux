---
id: note_priority_software_subsets
title: Enumerating subsets with include and skip branches
graph: cs
course_code: x_l1_dsa
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: x_recursion_and_backtracking_subsets, w: 1.0}
sources:
  - title: Python Standard Library, itertools.combinations
    url: https://docs.python.org/3/library/itertools.html#itertools.combinations
    licence: Python Software Foundation License
---

A subset selects some of the elements from a given set. The same elements in a different order still describe the same subset. For a list of distinct elements, give each element a decision, either include it or skip it. A fixed traversal order through the input prevents different recursive paths from producing the same subset. The empty subset corresponds to skipping every element.

## Define the state and base case

Track an index indicating the next input position and a collection of the elements already selected. If the index equals the input length, you have completed one choice sequence. A general enumerator can return or emit the selected collection. A counter can add one if the completed selection satisfies a condition. To advance, recurse once after keeping the collection as it was and once after adding the current element. Both calls increment the index.

One implementation passes a new immutable tuple to the include branch. Another appends and later removes the current element in a shared mutable list. With the mutable version, restore the collection before leaving a branch. If you return lists for reuse later, copy each completed selection. Otherwise further mutations can change previous answers unintentionally.

The full recursion tree has two choices per element and therefore two to the power of the input length leaves. A fixed-size query can prune a branch if the selection is already too large or if too few elements remain to complete it. For a target sum and inputs that are all positive, a branch whose sum already exceeds the target can be pruned. Negative inputs change that rule, since a later value could lower the running sum.

## Worked example

Count subsets of two, three and five whose sum is five. With two included, including three completes one qualifying selection, and the branch must skip five to keep the same sum. Including five with two produces a total above five. With two skipped, the choice to include three cannot reach five using the remaining element. When both two and three are skipped, including five gives the second qualifying selection. The two subsets are the pair two and three, and the single value five.

For an independent check, enumerate combinations by size. The only size-one match is five. The only size-two match is the pair two and three. Sizes zero and three have no matches. A count of two follows either route.

## Check yourself

How many subsets of four distinct elements contain exactly three elements? One element must be left out. Choosing which one to omit gives four possible subsets. In the recursive algorithm, each valid leaf has one skip and three includes.
