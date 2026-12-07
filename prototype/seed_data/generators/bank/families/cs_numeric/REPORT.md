# CS numeric family (`cs_numeric`)

117 deterministic items for seed 0: 78 numeric, 39 multiple choice (keys A 8, B 8, C 10, D 13).
Output: `bank/out/cs_numeric.jsonl`, written by `python -m bank.families.cs_numeric.generate`.

## Skills (13), 9 items each

Each skill has 3 levels (easy, medium, hard) by 3 variants. Variant 1 is multiple choice, variants 0 and 2 are numeric.
Every skill has 3 items per band.

| Skill | Graph | Items asked |
| --- | --- | --- |
| matrix_operations | common | one entry of AB, or of ABC for hard |
| determinants | common | 2x2 and 3x3 determinants |
| matrix_inverse | common | one entry of the inverse of a 2x2 or 3x3 matrix |
| hash_functions | cs | load factor; linear probing slot; quadratic probing slot; expected unsuccessful probes |
| base_conversion | common | binary, hex and 8-bit two's complement values to decimal |
| cache_basics | cs | tag bits; hit ratio; two-level AMAT |
| recursion_tracing | common | return value of a recursion; call count of fast power and naive Fibonacci |
| kmeans_algorithm | cs | one assignment and update step (1-D, 2-D); within-cluster SSE after one step |
| riemann_integral | common | left, midpoint and right sums with n = 4 or 6 |
| c_for_loop | common | printed value or pass count of small C loops |
| c_nested_loops | common | iteration count of nested loops (rectangular, triangular, doubling) |
| backpropagation | cs | one gradient for a tiny linear network |
| mlp_architecture | cs | trainable parameter count of a fully connected network |

## Bands and difficulty

Difficulty parts are set by the level and the variant, not by the content:
- concepts, length, insight: easy (1, 1, 2), medium (2, 2, 3), hard (3, 3, 4).
- calculation: 1 + level + (1 if the item is multiple choice, else 0), capped at 4.

Raw totals: easy 5 to 6, medium 9 to 10, hard 13 to 14. Bands: easy 39, medium 39, hard 39.

## Keys and checks

Each key comes from a first method, and a second, different method must give the same value. Otherwise the generator
tries a new salt; an item that never agrees is not produced. Methods used:
- matrix: direct row-by-column sum, checked by transposes or by (AB)C versus A(BC);
- determinants: Laplace expansion, checked by Sarrus (3x3) or transpose (2x2);
- inverse: adjugate formula, checked by Gauss-Jordan elimination on A x = e_j;
- hash: array scan, checked by a set-based probe; quadratic probing by loop, checked by the first empty slot in the probe list;
  unsuccessful linear probing by 1/2(1 + 1/(1-alpha)^2), checked by its algebraic rearrangement;
- base: int(s, base), checked by positional sums; two's complement by subtracting 256, checked by invert-and-add-one;
- cache: log2 of the sizes, checked by bit lengths; AMAT by the nested formula and its expansion;
- recursion: running the function with a counter; checked by tabulation, a bit-length formula, or 2F(n+1) - 1;
- k-means: squared-distance assignment, checked by a midpoint threshold or a perpendicular bisector; SSE by direct sums, checked by the sum-of-squares identity;
- Riemann: direct sums, checked by the exact integral minus the midpoint error a L h^2/12 (quadratic), or by the telescoping identity (right minus left = f(b) - f(a));
- C loops: simulation, checked by arithmetic-series, ceiling, bit-length, triangular-sum or power-of-two formulas;
- backpropagation: chain rule, checked by a central difference (exact for a loss quadratic in one weight);
- MLP: layer loop, checked by separate weight and bias sums.

## Multiple choice

Each wrong option is a named mistake (sign slip, forgotten term, off by one, transposed entry, wrong formula, and so on).
When the named mistakes give fewer than three distinct values, a near-miss of the key is used and says so in
`distractor_reasons`.

## Left out

- No sigmoid units in backpropagation: the derivative is irrational, so it would not give an exact key.
- No general k-means runs over several iterations, no convergence claims.
- No hash deletion or rehashing; no cache replacement policies.
- No C code that needs undefined behaviour or input.
- Numeric answers that are not exact fractions are not used.

## Tests

`bank/families/cs_numeric/test_gen.py`: every item passes `check_item`; `check_spread` is empty; question texts are unique;
20 sampled items are re-solved through `problem` and matched to the stored keys; a rerun gives byte-identical output
to `bank/out/cs_numeric.jsonl`; mcq options are distinct and distractor reasons match the key position.
