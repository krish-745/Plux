# GATE CS Numeric Family 3 (`gate_numeric3`)

126 deterministic items for seed `0`: 84 numeric, 42 multiple choice (keys `A`: 11, `B`: 10, `C`: 11, `D`: 10).
Output: `bank/out/gate_numeric3.jsonl`, written by `python -m bank.families.gate_numeric3.generate`.

## Skills (14) and counts per band

Each of the 14 skills has 3 levels (easy, medium, hard) by 3 variants (9 primary items per skill; variant 1 is multiple choice and variants 0 and 2 are numeric, with `c_string_library`, `connectives_truth_tables`, `deque`, and `diagonalization` using `force_mcq` on string/list/classification/diagonal-matrix variants). Four hard items pair two related skills weighted `0.6`/`0.4` (`c_data_types` + `c_type_conversion`, `c_type_conversion` + `c_data_types`, `c_unions` + `c_struct_basics`, and `c_while_do_while` + `c_relational_logical_operators`), giving 10 total items for those four paired skills.

| Skill | Graph | Easy | Medium | Hard | Total | Formulas / Tasks |
| --- | --- | --- | --- | --- | --- | --- |
| `c_data_types` | cs | 3 | 3 | 4 | 10 | `sizeof` arrays and promoted expressions, character constant type `int`, `unsigned char`/`unsigned short` modular wraparound, `signed char` two's complement, `sizeof` non-evaluation of `++a` |
| `c_relational_logical_operators` | cs | 3 | 3 | 4 | 10 | Left-to-right chained relational comparisons `(a > b > c)`, short-circuit `&&` and `||` side effects, `&&` precedence over `||`, `!` and `==` precedence |
| `c_string_library` | cs | 3 | 3 | 3 | 9 | `strlen` stopping at first `\0`, `sizeof(buf)` vs `strlen`, `strcat` result strings and pointer offsets, `strcmp` lexicographic ASCII sign |
| `c_struct_basics` | cs | 3 | 3 | 4 | 10 | Natural-alignment `sizeof(struct)` with internal/trailing padding, member-reordering savings, arrays inside structs, nested structs and `offsetof` |
| `c_type_conversion` | cs | 3 | 3 | 4 | 10 | Integer division vs `(double)` cast, C99 truncation toward zero, explicit cast truncation sums, `int` vs `unsigned int` usual arithmetic conversions |
| `c_unions` | cs | 3 | 3 | 3 | 9 | `sizeof(union)` padded to max member alignment, `sizeof(struct) - sizeof(union)`, nested struct in union, little-endian byte overlay, tagged union in struct |
| `c_while_do_while` | cs | 3 | 3 | 3 | 9 | `while` vs `do-while` on initially false conditions, halving and AP/GP loops, `--x` vs `x--` condition side effects, subtraction GCD loop |
| `case_analysis` | common | 3 | 3 | 3 | 9 | Linear search best (`1`), worst (`n`), uniform average `(n+1)/2`, present/absent weighted `p*(n+1)/2 + (1-p)*n`, sorted early-exit, proportional and geometric weights |
| `comparison_sort_lower_bound` | cs | 3 | 3 | 3 | 9 | Binary decision-tree bound `ceil(log2(n!))`, unused leaf slots `2^h - n!`, pre-sorted subset `ceil(log2(n!/k!))`, merging `ceil(log2(C(a+b, a)))`, multinomial runs, max `n` for height `H` |
| `connectives_truth_tables` | cs | 3 | 3 | 3 | 9 | True-row counts over 2, 3, and 4 variables (`4`, `8`, `16` rows) and tautology/contingency/contradiction classification with `\neg`, `\land`, `\lor`, `\to`, `\leftrightarrow`, `\oplus` |
| `cyclic_groups` | cs | 3 | 3 | 3 | 9 | Element order `n / gcd(a, n)` in `(Z_n, +_n)`, generator count `phi(n)`, elements of exact order `d` (`phi(d)`), subgroup generators, `lcm` order in `Z_m x Z_n`, subgroup count `tau(n)` |
| `deque` | cs | 3 | 3 | 3 | 9 | Exact contents after `push_front`, `push_back`, `pop_front`, `pop_back` sequences, 1-indexed weighted sum `sum(i * d_i)`, `front + back + sum(popped)` |
| `diagonalization` | common | 3 | 3 | 3 | 9 | Eigenvalues of unimodular-conjugated 2x2 and upper-triangular 3x3 matrices, sorted diagonal matrix `D`, `tr(D^2)` and `tr(A^k)`, `A^k` entries via `P D^k P^-1` |
| `dma` | cs | 3 | 3 | 3 | 9 | Cycle-stealing CPU time stolen `(R/W) * t_bus * 100%` and CPU-cycle ratio, burst-mode `T_burst / (T_fill + T_burst) * 100%` (with bus width and setup overhead), cycle-stealing vs burst difference |

## Bands and difficulty

Difficulty parts are set from level (`0, 1, 2`) and format:
- `concepts, length, insight`: easy `(1, 1, 2)`, medium `(2, 2, 3)`, hard `(3, 3, 4)`.
- `calculation`: `1 + level + (1 if mcq else 0)` (capped at `3` for easy, `4` otherwise).

Raw difficulty counts across all 126 items: `{5: 28, 6: 14, 9: 28, 10: 14, 13: 28, 14: 14}` (42 easy, 42 medium, 42 hard).

## Keys and independent checks

Every item's key is verified by a second, independent computation before acceptance:
- `c_data_types`, `c_type_conversion`, `c_while_do_while`, `c_relational_logical_operators`: closed-form or Python simulation vs a standalone recursive-descent `_MiniC` interpreter executing the emitted C snippet with LP64 sizes, C integer promotion, usual arithmetic conversions, and short-circuiting.
- `c_string_library`: Python string/lexicographic logic vs byte-array simulation up to the first `0` terminator.
- `c_struct_basics`, `c_unions`: alignment-offset/max formulas vs a byte-tape layout simulator (and `int.to_bytes(..., "little")` for byte overlay).
- `case_analysis`: closed-form expectation formulas vs explicit enumeration over all search keys/positions using exact `Fraction`.
- `comparison_sort_lower_bound`: `(leaves - 1).bit_length()` vs iterative power-of-two doubling.
- `connectives_truth_tables`: Python lambda evaluation over `{False, True}^k` vs a standalone recursive-descent LaTeX boolean formula parser.
- `cyclic_groups`: `n // gcd(a, n)` and prime-factorized `phi(n)` vs brute-force scanning of `0..n-1`.
- `deque`: `collections.deque` vs plain Python `list` operations.
- `dma`: rate-ratio `Fraction` arithmetic vs nanosecond/microsecond cycle simulation.
- `diagonalization`: eigendecomposition `P D^k P^-1` (and characteristic quadratic roots) vs exact `Fraction` binary matrix exponentiation.

## Left out

- No C undefined behaviour (no unsequenced side effects on the same scalar, signed overflow, or out-of-bounds string buffers).
- No C preprocessor macros, pointers-to-structs, or bitfields in `c_struct_basics` / `c_unions`.
- No non-diagonalizable (defective) matrices in `diagonalization`; all matrices have distinct integer eigenvalues.
- No non-abelian or non-cyclic groups in `cyclic_groups` (`Z_m x Z_n` is only used when `gcd(m, n) = 1`).
- No `1 MB = 2^20` ambiguity in `dma`: every stem explicitly defines `1 MB = 10^6 bytes` and `1 KB = 1000 bytes`.

## Verification

- `C:\Users\rahul\Downloads\funda-interiit\kb\.venv\Scripts\python.exe -m pytest -q bank/families/gate_numeric3 bank/test_common.py -p no:cacheprovider`: `10 passed`.
- Tests verify `check_item` on all 126 items, `check_spread` empty, unique stems and IDs, 2–5 line solutions, deterministic rerun byte-identical to `bank/out/gate_numeric3.jsonl`, MCQ option distinctness and key balance, and independent re-solving of 29 items spanning all 14 skills.
