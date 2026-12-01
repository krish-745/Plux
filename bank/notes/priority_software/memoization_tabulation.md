---
id: note_priority_software_memoization_tabulation
title: Counting states with memoization and tabulation
graph: cs
course_code: x_l1_dsa
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: x_memoization_vs_tabulation, w: 1.0}
sources:
  - title: CP-Algorithms, Introduction to Dynamic Programming
    url: https://cp-algorithms.com/dynamic_programming/intro-to-dp.html
    licence: CC BY-SA 4.0
---

Dynamic programming describes a problem using states whose answers can be assembled from smaller states. A state should include enough information for its answer to be well-defined. In a simple stair-counting problem, use the current position or the distance remaining. If the rules also depend on a prior move or a personal limit, include that information in the state. Calls with different relevant histories must receive separate cache entries.

## Two ways to evaluate states

Memoization starts from the requested answer. A recursive function visits the dependencies that its rules demand and caches each computed result. This approach can avoid work when many states are unreachable. State design determines both cache size and whether the saved results can safely be reused. Base cases can be returned before touching the cache, so a question about cache entries must specify how base cases are stored.

Tabulation builds a table in an order where each dependency has already been computed. For positive step sizes, computing positions from low to high ensures that all possible predecessors are ready. Write down a seed for the base case and fill other states according to the recurrence. This can make dependency ordering and memory use easier to inspect. When every state only needs a small constant window of previous positions, a full table might be replaceable with a bounded rolling buffer.

Both approaches can produce the same final count even when they visit different sets of intermediate states. Tracing the dependency graph is useful when comparing their work. A test that counts configurations and a test that counts evaluated states check different properties.

## Worked example

Count ordered paths from zero to position five with step sizes one and two. Position zero has one way because the empty path starts there. Position one has one. Position two has two. Continuing in increasing order yields three at position three, five at position four, and eight at position five.

For the top-down calculation, start at five and ask for four and three. Calls for three recur in more than one branch, so keep the first computed value and reuse it. A separate table built from zero yields the same eight. If position three is blocked, set its count to zero. The updated counts from positions zero through five are one, one, two, zero, two and two. The final two ordered paths both skip the blocked position.

## Check yourself

Suppose steps of two and four are allowed and the target is six. Which positive states can a backwards memoized calculation reach? It starts at six, then reaches four and two. The remaining states are base cases or unreachable from that query. A plain dense table would still visit odd positions unless its loop skips them.
