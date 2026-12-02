# quant_units3: code-keyed questions

Items: 144 (12 skills x 12).

| Skill | Easy | Medium | Hard | Total |
|---|---:|---:|---:|---:|
| `divisibility_gcd` | 4 | 4 | 4 | 12 |
| `gradient_divergence_curl` | 4 | 4 | 4 | 12 |
| `feature_extraction_projection` | 4 | 4 | 4 | 12 |
| `modular_arithmetic_ops` | 4 | 4 | 4 | 12 |
| `modelling_with_recurrences` | 4 | 4 | 4 | 12 |
| `multiple_integrals` | 4 | 4 | 4 | 12 |
| `rank_nullity` | 4 | 4 | 4 | 12 |
| `recurrence_from_code` | 4 | 4 | 4 | 12 |
| `recursion_tree_method` | 4 | 4 | 4 | 12 |
| `special_matrices` | 4 | 4 | 4 | 12 |
| `strassen_matrix_multiplication` | 4 | 4 | 4 | 12 |
| `substitution_method` | 4 | 4 | 4 | 12 |

## Computations and question shapes

- `divisibility_gcd`: Euclidean gcd; alternate shape derives the lcm from gcd.
- `gradient_divergence_curl`: divergence from partial derivatives; alternate shape computes squared curl magnitude.
- `feature_extraction_projection`: scalar feature projection; alternate shape computes squared reconstruction error.
- `modular_arithmetic_ops`: modular exponentiation; alternate shape solves for a multiplicative inverse.
- `modelling_with_recurrences`: compute a recurrence term; alternate shape sums the terms through f5.
- `multiple_integrals`: separable integral of xy; alternate shape integrates x^2+y^2 over the same rectangle.
- `rank_nullity`: find nullity using rank-nullity; alternate shape computes the matrix rank.
- `recurrence_from_code`: derive the recurrence from recursive code as an MCQ; recursive-call count and nonrecursive work vary by band.
- `recursion_tree_method`: count leaves or sum internal work by level; branching factor and depth increase by band.
- `special_matrices`: check orthogonality through A-transpose-A; alternate shape finds the largest eigenvalue of a symmetric matrix.
- `strassen_matrix_multiplication`: evaluate a Strassen intermediate, C12, C11, or C22 from its seven products; output work increases by band.
- `substitution_method`: expand a one-call additive recurrence or a two-call linear-work recurrence; n and expansion depth increase by band.

## Difficulty by band

Integer magnitudes and recurrence expansion depths increase by band. Recursion-tree depth, branching, and node work all rise across the levels; Strassen tasks progress from one product to combining more products.

## Reviewer changes

- Rewrote `recurrence_from_code` to ask for the recurrence implied by code, always as an MCQ.
- Rewrote `recursion_tree_method` to ask for leaf count or level-by-level internal work.
- Rewrote `special_matrices` around orthogonality and symmetric-matrix eigenvalues.
- Rewrote Strassen items to compute named intermediate products or combine them using Strassen identities.
- Rewrote `substitution_method` to solve recurrences by repeated expansion.

## Skills skipped

No assigned skill was skipped. Other entries in the task list were outside this 36-skill batch; they were not classified as recall-only or opinion-only.

## Changed at tech-1 review (2026-12-01)

Dropped modelling_with_recurrences (computing a term of a given recurrence is not modelling) and
strassen_matrix_multiplication (the stem gave the formulas). Removed filler text appended to every hint. Counts above
that include the two skills are superseded.
