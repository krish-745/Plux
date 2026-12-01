# GATE CS Numeric Family (`gate_numeric`)

126 deterministic items for seed `0`: 84 numeric, 42 multiple choice (keys `A`: 11, `B`: 10, `C`: 11, `D`: 10).
Output: `bank/out/gate_numeric.jsonl`, written by `python -m bank.families.gate_numeric.generate`.

## Skills (14) and counts per band

Each of the 14 skills has 3 levels (easy, medium, hard) by 3 variants (9 primary items per skill; variant 1 is multiple choice and variants 0 and 2 are numeric). Four hard items test two paired skills (`c_bitwise_operators` + `c_arithmetic_operators` and `available_expressions` + `basic_blocks_cfg`, weighted `0.6`/`0.4`), giving 10 or 11 total items for those four skills.

| Skill | Graph | Easy | Medium | Hard | Total | Formulas / Tasks |
| --- | --- | --- | --- | --- | --- | --- |
| `alu_design` | cs | 3 | 3 | 3 | 9 | 8-bit two's complement addition and subtraction (`A + ~B + 1`), flags `(S, Z, C8, V)` with `V = C7 xor C8`, signed overflow thresholds and overflow count |
| `amat` | cs | 3 | 3 | 3 | 9 | 1-level `T_h + (1-h)*T_m`, 2-level local `T1 + m1*(T2 + m2*T_mem)`, global L2 miss rate `T1 + m1*T2 + m_2g*T_mem`, split L1 I/D-cache + unified L2 |
| `available_expressions` | cs | 3 | 3 | 3 | 9 | Forward data-flow equations `OUT[ENTRY] = {}`, `IN[B] = intersect OUT[P]`, `OUT[B] = gen[B] U (IN[B] - kill[B])` on sequential, diamond, and loop CFGs |
| `b_trees` | cs | 3 | 3 | 3 | 9 | Max keys `m^(h+1) - 1`, min keys `2*ceil(m/2)^h - 1`, max/min height bounds, bottom-up split counts for odd order `m in {3, 5}` |
| `bankers_algorithm` | cs | 3 | 3 | 3 | 9 | `Need = Max - Allocation`, `Available = Total - sum(Alloc)`, unique/count of safe sequences, minimum resource threshold, 4x3 resource-request safety |
| `basic_blocks_cfg` | cs | 3 | 3 | 5 | 11 | Dragon Book 3 leader rules, basic block count, directed CFG edge count (no dummy ENTRY/EXIT nodes) |
| `bfs_unweighted_shortest_path` | cs | 3 | 3 | 3 | 9 | Shortest-path distance `d(s, t)`, distance array, sum of distances, layer counts, directed BFS, edge-removal distance sensitivity |
| `binary_heap` | cs | 3 | 3 | 3 | 9 | 1-indexed min-heap height `floor(log2(n))`, insert/extract-min array & swap counts, Floyd's bottom-up heapify vs sequential insert swaps |
| `bipartite_matching` | cs | 3 | 3 | 3 | 9 | Maximum matching size (and minimum vertex cover via Konig's theorem) on small bipartite graphs with augmenting paths |
| `bst_delete` | cs | 3 | 3 | 3 | 9 | Inorder successor key and resulting preorder traversal (or k-th key / prefix sum) after one or two two-child deletions |
| `byte_ordering_endianness` | cs | 3 | 3 | 3 | 9 | Big- and little-endian byte extraction (decimal and hex), 32-bit endian swap, cross-endian unaligned 16-bit slice read |
| `c_arithmetic_operators` | cs | 3 | 3 | 4 | 10 | Operator precedence, C99 truncation-toward-zero `/` and `%`, sequenced `++`/`--`, ternary and short-circuit `&&`/`||` side effects |
| `c_bitwise_operators` | cs | 3 | 3 | 4 | 10 | Bitwise `&`, `|`, `^`, `~`, shifts `<<`/`>>`, C precedence (`+` > `<<` > `==` > `&` > `^` > `|`), Gray code & nibble swap |
| `c_break_continue` | cs | 3 | 3 | 3 | 9 | Single and nested `for`/`while` loops with `break` and `continue` |

## Bands and difficulty

Difficulty parts are assigned from level (`0, 1, 2`) and format:
- `concepts, length, insight`: easy `(1, 1, 2)`, medium `(2, 2, 3)`, hard `(3, 3, 4)`.
- `calculation`: `1 + level + (1 if mcq else 0)` (capped at `3` for easy, `4` otherwise).

Raw difficulty counts across all 126 items: `{5: 28, 6: 14, 9: 28, 10: 14, 13: 28, 14: 14}` (42 easy, 42 medium, 42 hard).

## Keys and independent checks

Every item's key is verified by a second, independent computation before acceptance:
- `amat`: nested `AMAT` formula vs expanded outcome-weighted sum (exact `Fraction`; `tolerance = 0` for integers, `0.005` for decimals).
- `bankers_algorithm`: DFS safety backtracking vs exhaustive permutation prefix-sum inequality; minimax threshold vs iterative search.
- `b_trees`: closed-form `m^(h+1) - 1` and `2*ceil(m/2)^h - 1` vs level-by-level sums; recursive bottom-up split counter vs `final_nodes - 1 - final_height` and full B-tree structural validation.
- `bfs_unweighted_shortest_path`: FIFO queue BFS vs Bellman-Ford relaxation.
- `bst_delete`: pointer-based BST vs immutable tuple BST plus sorted `inorder` verification.
- `binary_heap`: 1-indexed heap operations vs 0-indexed heap operations plus min-heap invariant verification; `bit_length() - 1` vs `floor(log2(n))`.
- `c_bitwise_operators`, `c_arithmetic_operators`, `c_break_continue`: direct Python computation vs a standalone recursive-descent mini-C interpreter executing the emitted C code block in the stem.
- `byte_ordering_endianness`: `int.to_bytes` / `int.from_bytes` vs explicit bit-shift and mask assembly.
- `bipartite_matching`: Kuhn's augmenting-path DFS vs exact Hall's deficiency bound over all subsets of `U`.
- `basic_blocks_cfg`: Dragon Book 3-rule leader partitioning vs line-level CFG chain contraction.
- `available_expressions`: Kildall iterative fixpoint (`OUT[ENTRY] = {}`, initial `OUT[B] = U`) vs bounded Meet-Over-All-Paths (`MOP`) traversal.
- `alu_design`: 8-bit ripple-carry full-adder simulation (`V = C7 xor C8`) vs signed/unsigned Python arithmetic and exhaustive 256-case enumeration.

## Left out

- No B-tree deletions or even-order split tie-breaking (`m = 3, 5` bottom-up splits only; even orders included only for min/max key and height formulas).
- No C undefined behaviour (no unsequenced side effects on the same variable, signed overflow, or negative/over-width shifts).
- No multi-iteration global data-flow problems other than available expressions (no reaching definitions or live variables in this family).
- No ALU borrow-flag convention ambiguity: subtraction carry is explicitly defined in every stem as `C8` from `A + ~B + 1`.

## Verification

- `C:\Users\rahul\Downloads\funda-interiit\kb\.venv\Scripts\python.exe -m pytest -q bank/families/gate_numeric bank/test_common.py -p no:cacheprovider`: `10 passed`.
- Tests verify: `check_item` on all 126 items, `check_spread` empty, unique stems and IDs, 2–5 line solutions, deterministic rerun byte-identical to `bank/out/gate_numeric.jsonl`, MCQ option distinctness and key balance, and independent re-solving of 20 items across all 14 skills.
