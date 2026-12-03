"""Domain-grounded practice & holdout templates for CSX06 (Algorithms)."""

from __future__ import annotations

import math
from .helpers import Item, choice, numeric, select


def activity_selection(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_as_rule", f"In Activity Selection, which greedy criterion yields the maximum number of compatible activities (case {v+1})?", "Earliest finish time", ["Earliest start time", "Shortest duration", "Fewest conflicts"], v, 1),
                numeric("p_as_cnt1", f"Activities `[1,4], [3,5], [0,6], [5,7], [8,{9+v}]`: how many mutually compatible activities can be selected at most?", 3, 2),
                choice("p_as_time", f"Once activities are sorted by finish time, the greedy selection loop takes (variant {v+1}):", "O(n)", ["O(n^2)", "O(n log n)", "O(2^n)"], v, 3),
            ],
            [
                numeric("p_as_cnt2", f"Intervals `[1,3], [2,5], [4,7], [6,9], [8,{11+v}], [10,12]`: maximum compatible activities?", 3, 5),
                choice("p_as_fail_start", f"Why does picking earliest start time fail for `[0,10], [1,2], [3,4]` (case {v+1})?", "Picking `[0,10]` blocks both `[1,2]` and `[3,4]`, giving 1 instead of 2", ["It picks 2 instead of 1", "It requires sorting by end time", "Intervals cannot overlap at endpoints"], v, 4),
                choice("p_as_weighted", f"If activities have arbitrary positive weights (Weighted Interval Scheduling, variant {v+1}), greedy earliest-finish-time is:", "Suboptimal; requires Dynamic Programming (`O(n log n)`)", ["Always optimal", "Optimal if durations are equal", "NP-hard"], v, 6),
            ],
            [
                numeric("p_as_rooms", f"Minimum lecture halls for intervals `[0,4], [1,5], [2,6], [5,8]` (`+{v}` extra disjoint at `[9,10]` -> still max overlap)?", 3, 8),
                select("p_as_props", f"Which statements on Activity Selection (set {v+1}) are true?", [("Sorting by finish time + greedy scan runs in `O(n log n)` total", True), ("Greedy choice works because picking earliest finish leaves maximum remaining time", True), ("Picking shortest duration always finds the maximum-size subset", False), ("Two half-open intervals `[a,b)` and `[b,c)` are compatible", True)], v, 9),
                numeric("p_as_sum_idx", f"Intervals sorted by finish: `(0:[1,2]), (1:[3,4]), (2:[0,6]), (3:[5,7]), (4:[8,{10+v}])`. Sum of selected 0-based indices?", 0 + 1 + 3 + 4, 10),
            ],
        )
    return (
        [
            numeric("h_as_basic", f"Compatible intervals from `[1,2], [1,3], [2,4], [3,5], [4,{6+v}]` (endpoints touching allowed): max count?", 3, 2),
            choice("h_as_sort", f"What sorting key enables greedy Activity Selection (case {v+1})?", "Non-decreasing finish time", ["Non-decreasing duration", "Non-increasing start time", "Lexicographic ID"], v, 1),
            choice("h_as_short_fail", f"On `[1,5], [4,7], [6,10]`, picking shortest interval `[4,7]` yields 1 activity instead of optimal (variant {v+1}):", "2 (`[1,5]` and `[6,10]`)", ["3", "0", "1"], v, 3),
        ],
        [
            numeric("h_as_max_k", f"Intervals `[0,2], [1,4], [3,6], [5,8], [7,9], [8,{11+v}]` (half-open compatible at equality): max compatible count?", 3, 5),
            choice("h_as_proof", f"The exchange argument for earliest finish time replaces the first activity `a_1` in an optimal solution with `g_1` (`finish(g_1) <= finish(a_1)`) because (case {v+1}):", "`g_1` cannot conflict with `a_2, a_3, ...` since `finish(g_1) <= finish(a_1) <= start(a_2)`", ["`g_1` has longer duration", "`g_1` starts earlier than `a_1`", "`a_1` is always shorter"], v, 6),
            numeric("h_as_presort", f"If `{40+v*5}` activities arrive ALREADY sorted by finish time, how many items are inspected in the greedy pass?", 40 + v * 5, 4),
        ],
        [
            numeric("h_as_weighted_dp", f"Weighted intervals: `(1:[0,3], w=4), (2:[2,5], w=7), (3:[4,7], w={5+v})`. Maximum total weight of compatible intervals?", max(7, 4 + 5 + v), 8),
            select("h_as_facts", f"Select true statements about Activity Selection (variant {v+1}):", [("Activity selection exhibits optimal substructure and greedy-choice property", True), ("If multiple activities share the earliest finish time, picking any one yields an optimal-size set", True), ("Sorting by fewest conflicts is always optimal", False), ("With `n` activities already sorted by finish time, greedy runs in `O(n)`", True)], v, 9),
            numeric("h_as_chain", f"Intervals `[1,2], [2,3], [3,4], [4,5], [5,{6+v}]` (touching allowed): max activities selected?", 5, 10),
        ],
    )


def algorithm_specification(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_alg_props", f"Which property requires an algorithm to finish after a finite number of steps on every valid input (case {v+1})?", "Finiteness (termination)", ["Definiteness", "Effectiveness", "Scalability"], v, 1),
                choice("p_alg_def", f"What does 'definiteness' of an algorithm specification mean (variant {v+1})?", "Each step is precisely and unambiguously defined", ["It prints at least one number", "It uses recursion", "It runs in O(n)"], v, 2),
                numeric("p_alg_cnt", f"Out of Knuth's 5 classical algorithm properties {{Input, Output, Definiteness, Finiteness, Effectiveness}}, how many require zero ambiguity (`Definiteness`) plus guaranteed termination (`Finiteness`) (set {v+1})?", 2, 3),
            ],
            [
                choice("p_alg_eff", f"What does 'effectiveness' mean in algorithm specification (case {v+1})?", "Every basic operation is simple enough to be carried out exactly in finite time", ["The algorithm uses minimal RAM", "The algorithm is written in C", "Runtime is O(1)"], v, 4),
                choice("p_alg_pre", f"In pseudocode contracts, what distinguishes a precondition from a postcondition (variant {v+1})?", "Precondition must hold on inputs before execution; postcondition is guaranteed upon termination", ["Postcondition limits input range", "Precondition runs after output", "They are identical"], v, 5),
                numeric("p_alg_io", f"An algorithm specification has `>= 0` inputs and how many minimum outputs (`>= K`)?", 1, 6),
            ],
            [
                choice("p_alg_proc", f"A step-by-step procedure that lacks guaranteed termination on some valid inputs is called a (set {v+1}):", "Computational procedure (semi-algorithm) rather than a terminating algorithm", ["Greedy algorithm", "Total recursive function", "Deterministic finite automaton"], v, 8),
                select("p_alg_rules", f"Which statements on algorithm specification (set {v+1}) are true?", [("An algorithm formally requires `>= 0` inputs and `>= 1` well-defined outputs", True), ("Pseudocode should specify behavior independently of specific machine register encodings", True), ("Every valid algorithm must return in `O(n log n)` time", False), ("Preconditions state assumptions like 'array A is sorted'", True)], v, 9),
                numeric("p_alg_trace", f"Algorithm `Alg(x)`: `pre: x >= 1`, `y = 2*x + 1`, `post: return y`. Compute `Alg({10+v})`.", 2 * (10 + v) + 1, 10),
            ],
        )
    return (
        [
            choice("h_alg_min_out", f"According to Knuth, an algorithm must produce at least how many outputs (case {v+1})?", "At least 1 output", ["At least 2 outputs", "0 outputs strictly", "10 outputs"], v, 1),
            choice("h_alg_pseudo", f"Why use pseudocode rather than raw assembly in algorithm specification (variant {v+1})?", "Communicates logic cleanly across languages without tying to specific syntax or CPU details", ["Pseudocode compiles faster", "Assembly cannot express loops", "Pseudocode executes natively"], v, 2),
            numeric("h_alg_five", f"How many classic properties did Knuth define for an algorithm (Input, Output, Definiteness, Finiteness, Effectiveness, case {v+1})?", 5, 3),
        ],
        [
            choice("h_alg_ambig", f"A step saying 'pick a good pivot somehow' without specifying how violates which algorithm criterion (case {v+1})?", "Definiteness", ["Input", "Output", "Polymorphism"], v, 4),
            choice("h_alg_inf", f"An infinite OS event loop waiting for hardware signals fails which formal criterion of an algorithm (variant {v+1})?", "Finiteness", ["Input", "Space safety", "Syntactic sugar"], v, 5),
            numeric("h_alg_contract", f"If `pre: n >= 1` and `post: res == n*(n+1)/2`, what does a valid algorithm return for `n = {8+v}`?", (8 + v) * (9 + v) // 2, 6),
        ],
        [
            choice("h_alg_correct", f"Partial correctness + termination together establish (case {v+1}):", "Total correctness", ["Amortized optimality", "Space-time tradeoff", "NP-completeness"], v, 8),
            select("h_alg_facts", f"Select true statements about algorithm specifications (variant {v+1}):", [("Partial correctness means: if it terminates, its output satisfies the postcondition", True), ("Finiteness requires termination on every valid input satisfying preconditions", True), ("Algorithms cannot use randomness while remaining well-specified", False), ("Asymptotic analysis depends on the computational model (e.g. RAM model) chosen in the specification", True)], v, 9),
            numeric("h_alg_ops", f"In a RAM model, `for i = 1..{6+v}` executes 1 initialization + 2 ops per iteration. Compute total operations executed.", 1 + 2 * (6 + v), 10),
        ],
    )


def amortized_analysis(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_aa_methods", f"Which three standard methods perform amortized analysis (case {v+1})?", "Aggregate, accounting, and potential methods", ["Greedy, DP, and backtracking", "Master theorem, substitution, and trees", "DFS, BFS, and topological sort"], v, 1),
                numeric("p_aa_dyn", f"A dynamic array starts at capacity 1 and doubles capacity whenever full (`cost = old_size` copies + 1 append). Compute total element writes/copies across `{2**(v+3)}` appends.", 2 * (2 ** (v + 3)) - 1, 3),
                choice("p_aa_vs_avg", f"How does amortized cost differ from average-case complexity (variant {v+1})?", "Amortized guarantees worst-case total cost over ANY sequence of operations divided by `n`, with no probability assumptions", ["Amortized assumes uniform random inputs", "Average-case uses potential functions", "They are identical"], v, 2),
            ],
            [
                numeric("p_aa_multipop", f"A stack supports `push`, `pop`, and `multipop(k)` (`O(min(k, size))`). Over `{15+v*3}` `push`es and arbitrary `pop`/`multipop` calls, what is the max total number of elements popped?", 15 + v * 3, 4),
                numeric("p_aa_bin_cnt", f"Incrementing a binary counter starting from `0` for `n={2**(v+4)}` steps flips how many total bits (`sum_{{j>=0}} floor(n / 2^j)`)?", 2 ** (v + 5) - 1, 6),
                choice("p_aa_pot", f"In the potential method, `amortized_cost_i = actual_cost_i + Phi(D_i) - Phi(D_{{i-1}})`. For total amortized cost to upper-bound actual cost, we require (case {v+1}):", "`Phi(D_n) >= Phi(D_0)` for all `n` (typically `Phi >= 0` and `Phi(D_0) = 0`)", ["`Phi(D_n) < 0`", "`Phi` strictly decreasing", "`actual_cost = 0`"], v, 5),
            ],
            [
                numeric("p_aa_pot_val", f"Dynamic array doubling uses potential `Phi = 2*n - cap`. When `n = cap = {8*(v+1)}` and 1 more element is inserted (cap doubles to `{16*(v+1)}`, actual cost `n+1`), compute `Phi_after - Phi_before + actual_cost` (amortized cost)!", 3, 8),
                select("p_aa_props", f"Which statements on amortized analysis (set {v+1}) are true?", [("Aggregate method sums worst-case sequence cost `T(n)` and reports `T(n)/n`", True), ("Accounting method assigns credits (`amortized cost`) to cheap ops to pay for rare expensive ops without ever letting credit go negative", True), ("An operation with `O(1)` amortized cost can never have `O(n)` single-call worst-case cost", False), ("Queue implemented with two stacks has `O(1)` amortized time per op", True)], v, 9),
                numeric("p_aa_acct", f"In the accounting method for a 2-stack queue, charge `3` credits per `enqueue` (`1` to push onto `in`, `1` saved to move `in->out`, `1` saved to pop from `out`) and `1` per `dequeue` (`1` extra). Over `{10+v}` enqueues followed by `6` dequeues, compute leftover stored credit (`charged - actual_ops`).", (10 + v) * 3 + 6 * 1 - ((10 + v) + 6 * 2), 10),
            ],
        )
    return (
        [
            choice("h_aa_dyn_amort", f"What is the amortized cost per `append` in a capacity-doubling dynamic array (case {v+1})?", "O(1)", ["O(log n)", "O(n)", "O(n^2)"], v, 1),
            choice("h_aa_credit_inv", f"In the accounting method, the total stored credit in the data structure must remain (variant {v+1}):", "Non-negative (`>= 0`) at all times", ["Strictly zero", "Negative during resizing", "Equal to n^2"], v, 2),
            numeric("h_aa_grow_by_k", f"If a dynamic array instead grows by a FIXED constant `+4` slots whenever full, how many resizes occur across `{36 + v * 4}` appends starting from capacity 4?", (36 + v * 4 - 4) // 4, 3),
        ],
        [
            numeric("h_aa_bin_flips", f"How many bit flips occur when incrementing a binary counter from `0` to `{2**(v+3)}` (`sum_{{j>=0}} floor(N / 2^j)`)?", 2 ** (v + 4) - 1, 5),
            choice("h_aa_fixed_grow", f"Why does growing an array by a fixed constant `c` (instead of multiplying by `2`) yield `O(n)` amortized append instead of `O(1)` (case {v+1})?", "Copies occur every `c` steps, totaling `Theta(n^2)` over `n` appends", ["Array indexing slows down", "Stack overflows", "Modulo fails"], v, 4),
            choice("h_aa_pot_sum", f"By telescoping `sum (c_i + Phi(D_i) - Phi(D_{{i-1}}))`, total amortized cost equals (variant {v+1}):", "`sum actual_cost_i + Phi(D_n) - Phi(D_0)`", ["`sum actual_cost_i * Phi(D_n)`", "`Phi(D_0) - Phi(D_n)`", "`actual_cost_n`"], v, 6),
        ],
        [
            numeric("h_aa_shrink", f"In a dynamic table that doubles when `n == cap` and halves when `n == cap / 4` using potential `Phi = |2*n - cap|`, what is `Phi` immediately after a doubling resize at `n={8*(v+1)}`, `cap={16*(v+1)}`?", 0, 8),
            select("h_aa_facts", f"Select true statements about amortized analysis (variant {v+1}):", [("If a table shrinks immediately upon dropping below `cap / 2`, alternating insert/delete at threshold causes `Theta(n)` thrashing", True), ("Waiting until load drops to `cap / 4` before halving keeps `O(1)` amortized ops for mixed inserts/deletes", True), ("Amortized analysis relies on randomized inputs", False), ("`Union-Find` with path compression + union-by-rank has `O(alpha(n))` amortized cost", True)], v, 9),
            numeric("h_aa_stack_pot", f"In multipop stack with potential `Phi = stack_size`: start empty, push `{5+v}` items, then `multipop(3)`. What is total amortized cost across those `(5+v + 1)` ops (`2` per push + `0` per multipop)?", 2 * (5 + v), 10),
        ],
    )


def comparison_sort_lower_bound(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_lb_bound", f"What is the information-theoretic worst-case lower bound for comparison-based sorting of `n` elements (case {v+1})?", "Omega(n log n)", ["Omega(n)", "Omega(n^2)", "Omega(log n)"], v, 1),
                numeric("p_lb_leaves", f"How many leaves must a binary decision tree have to distinguish all permutations of `n={3+v}` distinct items (`n!`)?", math.factorial(3 + v), 2),
                choice("p_lb_model", f"What assumption underlies the `Omega(n log n)` sorting lower bound (variant {v+1})?", "Elements can only be ordered via pairwise comparisons (`<, <=, >, >=`)", ["Arrays cannot fit in L1 cache", "Only positive integers are allowed", "Memory is sequential"], v, 3),
            ],
            [
                numeric("p_lb_tree_h", f"A binary decision tree with `n! = {math.factorial(4+v%2)}` leaves (`n={4+v%2}`) has minimum worst-case height `ceil(log2(n!))` = ?", math.ceil(math.log2(math.factorial(4 + v % 2))), 5),
                choice("p_lb_noncmp", f"Why can Counting Sort and Radix Sort run in `O(n)` time without contradicting the `Omega(n log n)` lower bound (case {v+1})?", "They use integer/digit key values directly (bucketing/indexing) rather than pairwise comparisons", ["They ignore duplicate elements", "They run on parallel GPUs", "They break RAM physics"], v, 4),
                choice("p_lb_avg", f"Does `Omega(n log n)` hold for average-case and randomized comparison sorts too (variant {v+1})?", "Yes: any binary tree with `n!` leaves has average leaf depth `>= log2(n!) = Omega(n log n)`", ["No, randomized comparison sorts run in `O(n)`", "Only for deterministic sorts", "Only when `n` is prime"], v, 6),
            ],
            [
                numeric("p_lb_cmp_exact", f"What is `ceil(log2(5!))` = minimum worst-case comparisons to sort 5 distinct items (`+ {v}` -> exact `ceil(log2((5)!))` = `7`)?", 7, 8),
                select("p_lb_props", f"Which statements on comparison-sort lower bounds (set {v+1}) are true?", [("Each internal node in the decision tree represents a single pairwise comparison", True), ("A binary tree of height `h` has at most `2^h` leaves, so `2^h >= n!`", True), ("No algorithm in any model can sort integers faster than `O(n log n)`", False), ("By Stirling's approximation, `log2(n!) = Theta(n log n)`", True)], v, 9),
                numeric("p_lb_merge_min", f"How many leaves exist in a decision tree for sorting `4` elements where 1 pair (`a < b`) is ALREADY known (`4! / 2`)?", 12, 10),
            ],
        )
    return (
        [
            numeric("h_lb_4perm", f"How many distinct permutations (`4!`) must a sorting decision tree distinguish for `n=4` (`+ 0`, question {v+1})?", 24, 1),
            choice("h_lb_tight", f"Which algorithm achieves the `Omega(n log n)` comparison lower bound in the worst case (case {v+1})?", "Merge Sort (and Heap Sort)", ["Quicksort (deterministic)", "Insertion Sort", "Selection Sort"], v, 2),
            numeric("h_lb_min_h", f"A binary decision tree has `{2**(v+4)}` leaves. What is its minimum possible height?", v + 4, 3),
        ],
        [
            numeric("h_lb_stirling", f"For `n=6`, `6! = 720`. What is `ceil(log2(720))` (minimum comparisons lower bound for 6 elements)?", 10, 5),
            choice("h_lb_search", f"By the same binary decision-tree argument, searching a sorted array of `n` keys via comparisons requires worst-case (case {v+1}):", "Omega(log n) comparisons", ["Omega(n)", "Omega(1)", "Omega(n log n)"], v, 4),
            choice("h_lb_merge_sorted", f"For merging two sorted arrays of size `m` each (`C(2m, m)` outcomes), the decision-tree lower bound is roughly (variant {v+1}):", "Omega(m) comparisons (`log2(C(2m,m)) ~ 2m`)", ["Omega(m^2)", "Omega(1)", "Omega(m log m)"], v, 6),
        ],
        [
            numeric("h_lb_known_half", f"If two arrays of size 3 are each already sorted, how many valid interleavings `C(6, 3)` must a merge decision tree distinguish (`+ {v}` -> `20 + {v}` check: wait `C(6,3)` = `20`)?", 20, 8),
            select("h_lb_facts", f"Select true statements about sorting lower bounds (variant {v+1}):", [("Every valid comparison sort must produce a distinct leaf for each of the `n!` permutations", True), ("Decision tree height lower bound is `ceil(log2(n!))`", True), ("Radix Sort violates the comparison lower bound using comparisons only", False), ("Finding the minimum of `n` elements requires `n - 1` comparisons (adversary/connectedness argument)", True)], v, 9),
            numeric("h_lb_tournament", f"Finding BOTH the minimum and second minimum of `n={16 + v * 4}` items by tournament tree requires at least `n + ceil(log2(n)) - 2` comparisons. Compute this exact minimum.", (16 + v * 4) + math.ceil(math.log2(16 + v * 4)) - 2, 10),
        ],
    )


def counting_sort(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_cs_time", f"For `n` integers in range `0..k-1`, what is Counting Sort's time complexity (case {v+1})?", "O(n + k)", ["O(n log n)", "O(n * k)", "O(k^2)"], v, 1),
                numeric("p_cs_count", f"Input `[2, 0, 2, {1+v%2}, 3, 2]`: in the frequency array `C[0..3]`, what is `C[2]`?", 3, 2),
                choice("p_cs_cmp", f"Does Counting Sort compare elements against each other (`a[i] < a[j]`, variant {v+1})?", "No, it counts occurrences directly via key indexing", ["Yes, pairwise", "Only on ties", "Yes, via binary tree"], v, 3),
            ],
            [
                numeric("p_cs_prefix", f"Frequencies `C = [2, {1+v}, 3, 2]`. After prefix-sum (`C[i] += C[i-1]`), what is `C[2]`?", 2 + (1 + v) + 3, 4),
                choice("p_cs_rev", f"Why does standard Counting Sort iterate backwards (`i = n-1` down to `0`) during placement (case {v+1})?", "To guarantee stability (earlier equal keys go to smaller output indices)", ["To sort descending", "To save memory", "To avoid prefix sums"], v, 5),
                choice("p_cs_bad", f"When is Counting Sort impractical despite `O(n + k)` (variant {v+1})?", "When key range `k` is huge (e.g. arbitrary 64-bit ints, `k >> n`)", ["When `n` is large and `k` is small", "When duplicates exist", "When stability is needed"], v, 6),
            ],
            [
                numeric("p_cs_space", f"Counting Sort on `n={50+v*10}` ints in range `0..99` uses output array `B[n]` and count array `C[100]` (`4` bytes per int). Total auxiliary bytes for `B` + `C`?", 4 * ((50 + v * 10) + 100), 8),
                select("p_cs_props", f"Which statements on Counting Sort (set {v+1}) are true?", [("It is stable when placing backward using prefix counts", True), ("Time and auxiliary space are both `Theta(n + k)`", True), ("It works directly on arbitrary floating-point numbers without discretization", False), ("It serves as the stable digit-pass subroutine in Radix Sort", True)], v, 9),
                numeric("p_cs_place_idx", f"Input `A = [3, 1, 2, 1, {0 if v%2==0 else 2}]`. After prefix sums, `C[1]` is `{3 if v%2==0 else 2}`. Placing backward from `i=4` down to `0`, at what 0-based index in `B` does `A[3] = 1` land (`C[1] - 1`)?", (3 if v % 2 == 0 else 2) - 1, 10),
            ],
        )
    return (
        [
            choice("h_cs_stable", f"Is Counting Sort stable when built with prefix sums and backward placement (case {v+1})?", "Yes", ["No", "Only when k < 2", "Only for unique keys"], v, 1),
            numeric("h_cs_range", f"To sort `{100+v*20}` exam scores in `0..100`, what is the required size of frequency array `C`?", 101, 2),
            choice("h_cs_linear", f"Counting Sort runs in `O(n)` linear time whenever `k` is (variant {v+1}):", "O(n)", ["O(2^n)", "O(n^2)", "O(n!)"], v, 3),
        ],
        [
            numeric("h_cs_offset", f"To sort integers in `[-10, 20]` (`k` values), what index offset maps key `x` to `0..k-1`, and what is `k` (`k` = ?)?", 31, 5),
            numeric("h_cs_pref_sum", f"Frequencies `C = [1, 3, {2+v}, 4]`. After cumulative sum, what is `C[3]`?", 1 + 3 + (2 + v) + 4, 4),
            choice("h_cs_fwd_instab", f"What happens if Counting Sort places items from `i = 0` up to `n - 1` instead of backward (case {v+1})?", "Output stays sorted, but equal keys appear in reversed relative order (unstable)", ["Output is unsorted", "Array out-of-bounds error", "Complexity becomes O(n^2)"], v, 6),
        ],
        [
            numeric("h_cs_neg_idx", f"Sorting values in `[-5, 10]` via `C[x + 5]`, frequency counts give `C` of size `16`. If `x = {2+v%5}` has cumulative count `9`, at what 0-based index in `B` is its last copy placed?", 8, 8),
            select("h_cs_facts", f"Select true statements about Counting Sort (variant {v+1}):", [("Counting Sort bypasses the `Omega(n log n)` comparison lower bound by indexing via key values", True), ("Negative integers in `[min, max]` can be sorted by shifting by `-min`", True), ("Counting Sort is an in-place `O(1)`-space algorithm", False), ("Prefix sum `C[x]` equals the count of elements `<= x`", True)], v, 9),
            numeric("h_cs_ops", f"In Counting Sort (`n={20+v*5}`, `k=10`), initialization (`k`), frequency pass (`n`), prefix pass (`k-1`), and placement (`n`) perform `2n + 2k - 1` array writes/updates. Compute `2n + 2k - 1`.", 2 * (20 + v * 5) + 19, 10),
        ],
    )


def dp_principles(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_dp_two", f"What two structural properties justify using Dynamic Programming (case {v+1})?", "Optimal substructure and overlapping subproblems", ["Greedy-choice property and disjoint subtrees", "Sorted input and constant space", "Random pivots and stack frames"], v, 1),
                choice("p_dp_overlap", f"Why does Merge Sort NOT benefit from DP memoization despite using recursion (variant {v+1})?", "Its subproblems are disjoint (non-overlapping)", ["It has no optimal substructure", "It uses O(1) time", "It cannot recurse"], v, 2),
                numeric("p_dp_stairs", f"Climbing `{4+v}` stairs taking 1 or 2 steps at a time (`ways[0]=1, ways[1]=1, ways[n]=ways[n-1]+ways[n-2]`): how many ways?", (lambda n: __import__('functools').reduce(lambda p, _: (p[1], p[0] + p[1]), range(n), (1, 1))[0])(4 + v), 3),
            ],
            [
                choice("p_dp_top_bot", f"How do memoization (top-down) and tabulation (bottom-up) differ (case {v+1})?", "Memoization caches recursive calls on demand; tabulation fills a table iteratively in dependency order", ["Tabulation cannot solve 2D problems", "Memoization is always O(1) space", "Tabulation uses exponential time"], v, 4),
                numeric("p_dp_coin", f"Minimum coins from `{{1, 3, 4}}` to make sum `{6+v}` (note greedy `4+1+1=3` vs DP `3+3=2` at `6`!)?", (lambda tgt: (lambda dp: [dp.__setitem__(s, min(dp[s - c] + 1 for c in (1, 3, 4) if s >= c)) for s in range(1, tgt + 1)] and dp[tgt])([0] + [999] * tgt))(6 + v), 6),
                choice("p_dp_fail", f"Longest Simple Path in a general graph with positive cycles/arbitrary edges fails DP optimal substructure because (variant {v+1}):", "Subpaths cannot share vertices (`simple` constraint creates global coupling across subproblems)", ["Graphs have no weights", "Shortest paths also fail DP", "Vertices lack IDs"], v, 5),
            ],
            [
                numeric("p_dp_01k", f"0/1 Knapsack capacity `W={5+v}`, items `(w,val)`: `(2,3), (3,4), (4,6)`. Maximum achievable value?", (lambda W: max(val for mask in range(8) for wt, val in [(sum([2,3,4][i] for i in range(3) if (mask>>i)&1), sum([3,4,6][i] for i in range(3) if (mask>>i)&1))] if wt <= W))(5 + v), 8),
                select("p_dp_props", f"Which statements on DP principles (set {v+1}) are true?", [("Optimal substructure means an optimal solution contains optimal solutions to its subproblems", True), ("Overlapping subproblems means a recursive breakdown visits the same subproblem signature repeatedly", True), ("Every problem with optimal substructure should avoid greedy and use DP instead", False), ("Tabulation often allows space optimization (e.g. keeping only previous 1–2 rows)", True)], v, 9),
                numeric("p_dp_grid", f"Number of right/down paths in a `(3 x {3+v})` grid of cells (`2` down + `{2+v}` right steps = `C({4+v}, 2)`):", math.comb(4 + v, 2), 10),
            ],
        )
    return (
        [
            choice("h_dp_sub", f"What does 'overlapping subproblems' mean (case {v+1})?", "The same smaller subproblems recur many times across the recursion tree", ["Subarrays physically overlap in RAM", "Two algorithms share one array", "Inputs contain duplicates"], v, 1),
            numeric("h_dp_rob", f"House Robber DP (`no adjacent`): values `[3, {2+v}, 7, 10]`. Maximum sum without adjacent picks?", max(3 + 7, 2 + v + 10, 3 + 10), 3),
            choice("h_dp_memo", f"What is top-down DP usually called (variant {v+1})?", "Memoization", ["Tabulation", "Greedy exchange", "Amortization"], v, 2),
        ],
        [
            numeric("h_dp_min_cost", f"Min cost path in 1D array `cost=[2, 5, {3+v}, 4, 1]` stepping `+1` or `+2` from index 0 to reach index 4 (including `cost[0]` and `cost[4]`, `dp[i]=cost[i]+min(dp[i-1], dp[i-2])`): find `dp[4]`.", (lambda c: (lambda dp: [dp.__setitem__(i, c[i] + min(dp[i - 1], dp[i - 2])) for i in range(2, len(c))] and dp[-1])([c[0], c[0] + c[1], 0, 0, 0]))([2, 5, 3 + v, 4, 1]), 5),
            choice("h_dp_order", f"In bottom-up tabulation, why is iteration order over states critical (case {v+1})?", "Every subproblem dependency must be computed before any state that reads it", ["C arrays forbid backward indexing", "Topological order speeds up division", "Order changes optimal value"], v, 4),
            choice("h_dp_dag", f"Any valid DP state transition graph must form a (variant {v+1}):", "Directed Acyclic Graph (DAG)", ["Complete graph", "Undirected cycle", "Disconnected tree only"], v, 6),
        ],
        [
            numeric("h_dp_knap", f"0/1 Knapsack capacity `W={6+v}`, items `(w,val)`: `(1,2), (3,5), (4,7), (2,3)`. Max value?", (lambda W: max(sum([2,5,7,3][i] for i in range(4) if (m>>i)&1) for m in range(16) if sum([1,3,4,2][i] for i in range(4) if (m>>i)&1) <= W))(6 + v), 8),
            select("h_dp_facts", f"Select true statements about DP (variant {v+1}):", [("Memoizing naive `fib(n)` cuts runtime from `O(2^n)` to `O(n)`", True), ("Greedy algorithms can be seen as special cases where one choice suffices without exploring all subproblems", True), ("Tabulation always visits strictly fewer states than memoization", False), ("State transitions must be acyclic to compute a valid DP table", True)], v, 9),
            numeric("h_dp_edit", f"Compute the minimum Levenshtein edit distance (insert/delete/substitute, cost 1 each) between `'abcd'` and `'{'axcy' if v%2==0 else 'bxd'}'` (case {v+1}).", 2 if v % 2 == 0 else 3, 10),
        ],
    )


def fractional_knapsack(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_fk_rule", f"Which greedy metric solves Fractional Knapsack optimally (case {v+1})?", "Decreasing value-to-weight ratio (`v_i / w_i`)", ["Decreasing total value `v_i`", "Increasing weight `w_i`", "Increasing `v_i / w_i`"], v, 1),
                numeric("p_fk_val1", f"Capacity `W = 5`. Items `(w, val)`: `(2, 10)` (`ratio=5`), `(4, {12+v*4})` (`ratio={3+v}`). Max total value?", 10 + 3 * (3 + v), 2),
                choice("p_fk_time", f"What is the time complexity of Fractional Knapsack using comparison sorting (variant {v+1})?", "O(n log n)", ["O(n W)", "O(n^2)", "O(2^n)"], v, 3),
            ],
            [
                numeric("p_fk_val2", f"Capacity `W = {7+v}`. Items `(w,val)`: `A(3, 18)` (6/kg), `B(4, 20)` (5/kg), `C(5, 15)` (3/kg). Max value?", 18 + 20 + 3 * v, 4),
                choice("p_fk_01", f"Does the greedy `value/weight` strategy work for 0/1 Knapsack (no fractions, case {v+1})?", "No: greedy can leave unusable leftover capacity where a pair of lower-ratio items yields higher total value", ["Yes, always optimal", "Yes, if weights are primes", "Only when `n > 10`"], v, 5),
                numeric("p_fk_frac", f"Capacity `W = 10`. Items `(w, val)`: `(6, 30)`, `(5, 20)`, `(4, {12+v*4})`. Compute max fractional value.", 30 + 16, 6),
            ],
            [
                numeric("p_fk_linear", f"Fractional Knapsack with capacity `W={10+v}` and items `(w, val)`: `(3, 21)`, `(4, 24)`, `(6, 18)`. Compute the exact maximum value.", 21 + 24 + 3 * (3 + v), 8),
                select("p_fk_props", f"Which statements on Fractional Knapsack (set {v+1}) are true?", [("Taking as much as possible of the highest `val/weight` item first is provably optimal by an exchange argument", True), ("With sorted ratios, greedy fills the knapsack in `O(n)` time", True), ("Fractional Knapsack is NP-complete", False), ("At most one item in the optimal solution is taken fractionally", True)], v, 9),
                numeric("p_fk_mix", f"Capacity `W={9+v}`. Items `(w, val)`: `(2, 14)` [r=7], `(3, 15)` [r=5], `(5, 20)` [r=4], `(4, 8)` [r=2]. Exact max value?", 14 + 15 + 4 * (4 + v), 10),
            ],
        )
    return (
        [
            numeric("h_fk_simple", f"Capacity `W=6`. Items `(w, val)`: `(4, 24)`, `(4, {16+v*4})`. Max fractional value?", 24 + 2 * (4 + v), 2),
            choice("h_fk_vs_01", f"Why is Fractional Knapsack in `P` (`O(n log n)`) while 0/1 Knapsack is NP-hard (case {v+1})?", "Divisibility removes packing gaps so the greedy exchange invariant holds without exponential subset search", ["0/1 Knapsack has negative weights", "Fractional Knapsack uses no sorting", "0/1 Knapsack ignores values"], v, 1),
            choice("h_fk_fail_val", f"If we greedily sort by raw value `v_i` instead of `v_i / w_i` (variant {v+1}), what goes wrong?", "A heavy item with high value but low density can crowd out several denser items", ["Fractions become negative", "Sorting fails", "Capacity doubles"], v, 3),
        ],
        [
            numeric("h_fk_3items", f"Capacity `W=8`. Items `(w,val)`: `(3, 27)` [9/u], `(4, 24)` [6/u], `(5, {15+v*5})` [{3+v}/u]. Max total value?", 27 + 24 + (3 + v), 5),
            choice("h_fk_lin", f"Can Fractional Knapsack be solved in `O(n)` worst-case time without sorting all ratios (case {v+1})?", "Yes, via weighted median / linear-time selection recursively partitioning ratios", ["No, Omega(n log n) is required", "Only with hashing", "Only when all ratios are integers"], v, 6),
            numeric("h_fk_leftover", f"Capacity `W={5+v}`. Single item `(10, 80)` available. Maximum value?", 8 * (5 + v), 4),
        ],
        [
            numeric("h_fk_dense", f"Capacity `W=12`. Items `(w,val)`: `(4, 32)` [8/u], `(5, 30)` [6/u], `(4, 16)` [4/u], `(2, {4+v*2})` [{2+v}/u]. Exact max value?", 32 + 30 + (3 * 4), 8),
            select("h_fk_facts", f"Select true statements about Fractional Knapsack (variant {v+1}):", [("Greedy optimal value is always `>=` the optimal 0/1 Knapsack value on the same inputs", True), ("Exchange argument swaps lower-density units in any solution with unused higher-density units", True), ("Sorting by ascending weight `w_i` always yields the optimal fractional value", False), ("If sum of all weights `<= W`, the greedy algorithm takes 100% of every item", True)], v, 9),
            numeric("h_fk_half", f"Capacity `W=7`. Items `(w,val)`: `(4, 28)`, `(4, 20)`, `(4, {8+v*4})`. Exact max value?", 28 + 3 * 5, 10),
        ],
    )


def greedy_choice_property(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_gc_def", f"What is the 'greedy-choice property' (case {v+1})?", "A globally optimal solution can be reached by making a locally optimal choice without reconsidering it", ["Trying all subsets recursively", "Splitting input into equal halves", "Using a priority queue for DP"], v, 1),
                choice("p_gc_proof", f"Which proof technique most commonly establishes the greedy-choice property (variant {v+1})?", "Cut-and-paste / exchange argument transforming an arbitrary optimal solution to include the greedy choice", ["Master theorem", "Pumping lemma", "Halting reduction"], v, 2),
                numeric("p_gc_cnt", f"Out of {{Dijkstra (non-neg weights), Kruskal MST, Prim MST, 0/1 Knapsack}}, how many admit a valid greedy algorithm (set {v+1})?", 3, 3),
            ],
            [
                choice("p_gc_vs_dp", f"How does greedy differ from Dynamic Programming when both exhibit optimal substructure (case {v+1})?", "Greedy commits to one choice before solving the remaining subproblem; DP solves all candidate subproblems bottom-up/memoized", ["Greedy never uses optimal substructure", "DP ignores subproblem optimality", "Greedy always runs in O(n^2)"], v, 5),
                choice("p_gc_coin", f"For coin denominations `{{1, 3, 4}}` making change for `6`, greedy picks `4+1+1` (3 coins) instead of `3+3` (2 coins). This shows (variant {v+1}):", "Optimal substructure holds, yet the greedy-choice property fails", ["Optimal substructure fails", "Coin change is undecidable", "DP also fails"], v, 4),
                numeric("p_gc_exch", f"In scheduling jobs `(deadline=1, profit=10)`, `(deadline=2, profit={15+v})`, `(deadline=2, profit=20)`, max total profit picking by decreasing profit?", (15 + v) + 20, 6),
            ],
            [
                choice("p_gc_matroid", f"Matroid theory characterizes when greedy maximization works across independent sets; which classic algorithm is literally greedy on a graphic matroid (set {v+1})?", "Kruskal's MST algorithm", ["Bellman-Ford shortest paths", "Floyd-Warshall", "Longest common subsequence"], v, 8),
                select("p_gc_props", f"Which statements on greedy algorithms (set {v+1}) are true?", [("Both optimal substructure and the greedy-choice property are needed for greedy correctness", True), ("Exchange arguments show replacing a non-greedy choice with the greedy choice never worsens the objective", True), ("Any problem with optimal substructure can be solved greedily", False), ("Huffman coding uses an exchange argument on the two lowest-frequency symbols", True)], v, 9),
                numeric("p_gc_huff", f"Huffman frequencies `[1, 2, 3, {4+v}]`: at step 1 greedy merges `(1, 2) -> 3`, then `(3, 3) -> 6`, then `(4+v, 6)`. Total weighted path length (`sum freq*depth`)?", 1 * 3 + 2 * 3 + 3 * 2 + (4 + v) * 1, 10),
            ],
        )
    return (
        [
            choice("h_gc_stays", f"In a greedy algorithm, once a local choice is made, it is (case {v+1}):", "Never undone or backtracked", ["Reversed at the end", "Tried alongside all alternatives", "Discarded randomly"], v, 1),
            choice("h_gc_fail_sp", f"Why does Dijkstra's greedy vertex selection fail when negative edge weights exist (variant {v+1})?", "A future path through negative edges can later produce a shorter distance to an already-finalized vertex", ["Graphs cannot store negative numbers", "Heaps reject negative keys", "DFS fails"], v, 2),
            numeric("h_gc_coins_us", f"Canonical coins `{{1, 5, 10, 25}}`: greedy minimum coins to make `{31+v}` cents (`v<=3` -> `25+5+1+v*1` -> `3+v`)?", 3 + v, 3),
        ],
        [
            choice("h_gc_ahead", f"Why is 'greedy stays ahead' useful in proving correctness (case {v+1})?", "Shows by induction that after `k` steps, the greedy solution is at least as good as any other solution's first `k` steps", ["Proves `O(1)` space", "Eliminates loops", "Counts inversions"], v, 5),
            numeric("h_gc_jobs", f"Job scheduling with unit times: `(d=1, p=30)`, `(d=2, p={25+v})`, `(d=2, p=10)`. Greedy max profit within deadlines?", 30 + (25 + v), 4),
            choice("h_gc_huff_why", f"Why does Huffman's algorithm pair the two lowest-frequency symbols at maximum depth (variant {v+1})?", "Swapping a higher-frequency leaf from shallower depth with a lower-frequency deeper leaf strictly increases or keeps cost unchanged", ["Because frequencies must be powers of 2", "To keep tree balanced", "To sort symbols alphabetically"], v, 6),
        ],
        [
            numeric("h_gc_wait", f"Minimizing total completion time `sum C_i` for job durations `[2, 5, {3+v}, 8]` on 1 machine (Shortest Processing Time greedy): compute minimal `sum C_i`.", (lambda ts: sum(sum(ts[:i+1]) for i in range(len(ts))))(sorted([2, 5, 3 + v, 8])), 8),
            select("h_gc_facts", f"Select true statements about the greedy-choice property (variant {v+1}):", [("Exchange arguments modify an optimal solution step-by-step to match greedy choices without losing optimality", True), ("Shortest Processing Time first minimizes average completion time on a single processor", True), ("Greedy algorithms always find optimal solutions when inputs are sorted", False), ("0/1 Knapsack has optimal substructure yet fails the greedy-choice property", True)], v, 9),
            numeric("h_gc_huff_cost", f"Huffman tree merge costs for frequencies `[2, 3, {4+v}, 6]`: sum of internal node weights (total bits)?", (lambda f: (lambda h: sum((lambda a, b: [h.append(a + b), h.sort()][0] or (a + b))(h.pop(0), h.pop(0)) for _ in range(len(f) - 1)))(sorted(f)))([2, 3, 4 + v, 6]), 10),
        ],
    )


def linear_time_selection(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_lts_rand", f"What is the expected runtime of Randomized Quickselect for finding the `k`-th smallest element of `n` items (case {v+1})?", "O(n)", ["O(n log n)", "O(log n)", "O(n^2)"], v, 1),
                numeric("p_lts_kth", f"What is the `3`rd smallest element (1-indexed) of `[14, 5, {9+v}, 2, 18, 7]`?", sorted([14, 5, 9 + v, 2, 18, 7])[2], 2),
                choice("p_lts_group", f"In deterministic worst-case `O(n)` Median-of-Medians (BFPRT), elements are divided into groups of size (variant {v+1}):", "5", ["3", "2", "10"], v, 3),
            ],
            [
                choice("p_lts_why5", f"Why does group size `5` give `O(n)` worst-case in BFPRT while group size `3` fails to guarantee linear time (case {v+1})?", "Group size 5 gives `T(n) <= T(n/5) + T(7n/10) + O(n)` (`1/5 + 7/10 = 9/10 < 1`), whereas size 3 yields `T(n/3) + T(2n/3)` (`= 1`, `O(n log n)`)", ["5 is prime", "Sorting size 3 takes O(n^2)", "Group size 3 overflows stack"], v, 6),
                choice("p_lts_vs_sort", f"Why is Quickselect faster asymptotically than sorting to find the median (variant {v+1})?", "Quickselect recurses into ONLY ONE side of the partition (`T(n) = T(n/2) + O(n) = O(n)`)", ["It skips partitioning", "It uses counting sort always", "It runs in O(log n)"], v, 4),
                numeric("p_lts_bfprt_guar", f"With `25` elements partitioned into `5` groups of `5` in BFPRT, the median of medians is guaranteed strictly `<=` at least how many elements (`3 * ceil(5/2)`)?", 9, 5),
            ],
            [
                numeric("p_lts_groups", f"In BFPRT on `n={50+v*15}` items (groups of 5), how many median candidates are passed to the recursive pivot-finding call?", (50 + v * 15) // 5, 8),
                select("p_lts_props", f"Which statements on linear-time selection (set {v+1}) are true?", [("Randomized Quickselect runs in `O(n)` expected time and `O(n^2)` worst case", True), ("BFPRT (Median of Medians) guarantees `O(n)` worst-case time", True), ("Quickselect recurses on both left and right subarrays on every step", False), ("Finding the median in `O(n)` allows Quicksort to achieve `O(n log n)` worst-case deterministically", True)], v, 9),
                numeric("p_lts_rec_sum", f"If Quickselect splits `n={32*(v+1)}` cleanly in half each step (`n + n/2 + n/4 + ... + 1`), total partition comparisons (`2n - 1`) equals:", 2 * (32 * (v + 1)) - 1, 10),
            ],
        )
    return (
        [
            choice("h_lts_worst_rand", f"What is Randomized Quickselect's worst-case time complexity if adversarial bad pivots occur (case {v+1})?", "O(n^2)", ["O(n)", "O(n log n)", "O(log n)"], v, 1),
            numeric("h_lts_med", f"What is the lower median (3rd smallest) of `[12, 4, 19, {7+v}, 1]`?", sorted([12, 4, 19, 7 + v, 1])[2], 2),
            choice("h_lts_one_side", f"If pivot lands at index `p` and we want index `k < p`, Quickselect recurses on (variant {v+1}):", "Left subarray `[low..p-1]` only", ["Right subarray `[p+1..high]` only", "Both subarrays", "Neither"], v, 3),
        ],
        [
            numeric("h_lts_bfprt_rem", f"In BFPRT on `n=100` (`20` groups of 5), the median-of-medians eliminates at least `3 * 10 = 30` items, leaving at most how many items in the larger recursive partition?", 70, 5),
            choice("h_lts_space", f"Iterative Quickselect uses what auxiliary space (case {v+1})?", "O(1)", ["O(n)", "O(log n) minimum always", "O(n^2)"], v, 4),
            choice("h_lts_7", f"Does BFPRT with group size `7` also achieve `O(n)` worst-case runtime (variant {v+1})?", "Yes: `n/7 + 5n/7 = 6n/7 < n` gives `O(n)`", ["No, only 5 works", "It becomes `O(n log n)`", "It becomes `O(n^2)`"], v, 6),
        ],
        [
            numeric("h_lts_pivot_idx", f"Array `[9, 3, 7, 1, 8, {4+v}]`: after partitioning around `4+v` (`pivot`), if `k=2` (1-indexed) and pivot lands at 1-indexed position `pos`, what is `pos`?", sum(1 for x in [9, 3, 7, 1, 8] if x <= 4 + v) + 1, 8),
            select("h_lts_facts", f"Select true statements about linear-time selection (variant {v+1}):", [("Quickselect finds the `k`-th order statistic without fully sorting the array", True), ("`T(n) <= T(n/5) + T(7n/10) + cn` solves to `O(n)` because `1/5 + 7/10 < 1`", True), ("No selection algorithm can run faster than `Omega(n log n)` worst-case", False), ("Simultaneously finding both `min` and `max` takes `floor(3n/2) - 2` comparisons via pairing", True)], v, 9),
            numeric("h_lts_minmax", f"What is the exact minimum comparison count (`floor(3n/2) - 2`) to find BOTH min and max of `n={10 + v * 4}` items by pairwise tournament?", (3 * (10 + v * 4)) // 2 - 2, 10),
        ],
    )


def _lcs_len(a: str, b: str) -> int:
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            dp[i][j] = dp[i - 1][j - 1] + 1 if a[i - 1] == b[j - 1] else max(dp[i - 1][j], dp[i][j - 1])
    return dp[m][n]


def longest_common_subsequence(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    s1 = ["ABCD", "ABCB", "AGGT"][v % 3]
    s2 = ["ACBD", "BDCAB", "GXTXAYB"][v % 3]
    if split == "practice":
        return (
            [
                choice("p_lcs_diff", f"How does a subsequence differ from a substring (case {v+1})?", "A subsequence need not consist of contiguous characters, preserving relative order only", ["A subsequence allows reordering", "A substring skips characters", "They are identical"], v, 1),
                numeric("p_lcs_len1", f"What is the length of the Longest Common Subsequence of `'ABCBD'` and `'{'BDCB' if v%2==0 else 'ACBD'}'`?", _lcs_len("ABCBD", "BDCB" if v % 2 == 0 else "ACBD"), 2),
                choice("p_lcs_time", f"Standard 2D DP computes LCS of lengths `m` and `n` in time (variant {v+1}):", "O(m * n)", ["O(m + n)", "O(m log n)", "O(2^m)"], v, 3),
            ],
            [
                choice("p_lcs_rec", f"In LCS DP when `X[i] != Y[j]`, `dp[i][j]` equals (case {v+1}):", "`max(dp[i-1][j], dp[i][j-1])`", ["`dp[i-1][j-1] + 1`", "`0`", "`min(dp[i-1][j], dp[i][j-1])`"], v, 4),
                numeric("p_lcs_len2", f"Compute `LCS('{s1}', '{s2}')` length.", _lcs_len(s1, s2), 5),
                choice("p_lcs_space", f"If only the LCS *length* (not the sequence itself) is needed, auxiliary space can be reduced to (variant {v+1}):", "O(min(m, n))", ["O(1)", "O(m * n) strictly", "O(2^n)"], v, 6),
            ],
            [
                numeric("p_lcs_scs", f"Shortest Common Supersequence length of `'AGGT'` and `'{'GXTX' if v%2==0 else 'GATT'}'` (`m + n - LCS`) equals:", 4 + 4 - _lcs_len("AGGT", "GXTX" if v % 2 == 0 else "GATT"), 8),
                select("p_lcs_props", f"Which statements on LCS (set {v+1}) are true?", [("When `X[i] == Y[j]`, `dp[i][j] = dp[i-1][j-1] + 1`", True), ("Reconstructing the actual LCS string walks backward from `dp[m][n]` along parent/max choices", True), ("Naive recursive LCS without memoization runs in `O(m * n)`", False), ("LCS of a string `S` and `reverse(S)` gives the Longest Palindromic Subsequence length", True)], v, 9),
                numeric("p_lcs_lps", f"Find the length of the Longest Palindromic Subsequence of `'{'BBABCBCAB' if v%2==0 else 'AGBDAB'}'` (`LCS(S, rev(S))`).", _lcs_len("BBABCBCAB" if v % 2 == 0 else "AGBDAB", ("BBABCBCAB" if v % 2 == 0 else "AGBDAB")[::-1]), 10),
            ],
        )
    return (
        [
            numeric("h_lcs_basic", f"What is the LCS length of `'XYZ'` and `'{'XAZ' if v%2==0 else 'YZX'}'`?", _lcs_len("XYZ", "XAZ" if v % 2 == 0 else "YZX"), 1),
            choice("h_lcs_match", f"In LCS DP, when `X[i] == Y[j]` (case {v+1}), `dp[i][j]` is:", "`1 + dp[i-1][j-1]`", ["`max(dp[i-1][j], dp[i][j-1])`", "`dp[i-1][j] + dp[i][j-1]`", "`1`"], v, 2),
            choice("h_lcs_app", f"Which real-world tool heavily uses LCS algorithms (variant {v+1})?", "File diff utilities (`git diff` line comparison) and bioinformatics sequence alignment", ["Hash table collision chaining", "CPU branch prediction", "IP packet checksums"], v, 3),
        ],
        [
            numeric("h_lcs_mid", f"Compute LCS length of `'XMJYAUZ'` and `'{'MZJAWXU' if v%2==0 else 'MZJAU'}'`.", _lcs_len("XMJYAUZ", "MZJAWXU" if v % 2 == 0 else "MZJAU"), 5),
            choice("h_lcs_unique", f"Is the optimal LCS string always unique for a pair `(X, Y)` (case {v+1})?", "No, multiple distinct subsequences can achieve the same maximum length", ["Yes, always unique", "Only when `m == n`", "Only for binary alphabets"], v, 4),
            numeric("h_lcs_lis", f"Longest Increasing Subsequence of `[3, 1, 4, {2+v%2}, 5, 9]` via `LCS(A, sorted(unique(A)))` has length:", 4, 6),
        ],
        [
            numeric("h_lcs_del", f"Minimum deletions to turn `'heap'` into `'{'pea' if v%2==0 else 'leap'}'` (delete only, `m + n - 2*LCS`) equals:", 4 + (3 if v % 2 == 0 else 4) - 2 * _lcs_len("heap", "pea" if v % 2 == 0 else "leap"), 8),
            select("h_lcs_facts", f"Select true statements about LCS (variant {v+1}):", [("Total subsequences of length-`n` string is `2^n`, making brute force exponential", True), ("`dp[0][j] = dp[i][0] = 0` represent empty-string base cases", True), ("LCS requires characters to appear contiguously in both strings", False), ("Hirschberg's algorithm reconstructs the actual LCS string in `O(m*n)` time and `O(min(m,n))` space", True)], v, 9),
            numeric("h_lcs_3str", f"What is the LCS length across ALL THREE strings `'ABCB'`, `'BDCAB'`, and `'{'BCAB' if v%2==0 else 'ACBD'}'`?", 3 if v % 2 == 0 else 2, 10),
        ],
    )


def loop_invariants(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_li_three", f"What three parts must be proved for a loop invariant `I` (case {v+1})?", "Initialization, Maintenance, and Termination", ["Compilation, Linking, Execution", "Base, Step, Space", "Input, Hash, Output"], v, 1),
                choice("p_li_init", f"What does the 'Initialization' step prove about a loop invariant (variant {v+1})?", "`I` holds true right before the first iteration begins", ["`I` becomes false on exit", "`I` holds after 10 iterations", "`I` runs in O(1)"], v, 2),
                numeric("p_li_sum", f"Loop sums `a[0..i-1]` into `s`: at `i={5+v}` before body on `a=[2,4,6,8,10,12,14]`, what must `s` equal by the invariant?", sum([2, 4, 6, 8, 10, 12, 14][: 5 + v]), 3),
            ],
            [
                choice("p_li_term", f"In Termination, combining the loop invariant `I` with the negated loop guard `!cond` proves (case {v+1}):", "The algorithm's desired postcondition upon exit", ["Infinite loop impossibility only", "Best-case O(1) runtime", "Stack safety"], v, 4),
                choice("p_li_ins", f"For Insertion Sort's outer loop `i = 1..n-1`, what is the standard loop invariant at the start of iteration `i` (variant {v+1})?", "Subarray `A[0..i-1]` consists of the original elements of `A[0..i-1]` in sorted order", ["`A[i..n-1]` is sorted", "`A[0..n-1]` is completely sorted", "All keys are unique"], v, 5),
                numeric("p_li_bsearch", f"Binary search maintains invariant `target in A[lo..hi]` if present. Initially `lo=0, hi={15+v}`. After probe `mid=7` where `A[7] < target`, what is the new `lo` preserving the invariant?", 8, 6),
            ],
            [
                choice("p_li_max", f"In `m=A[0]; for(i=1;i<n;i++) if(A[i]>m) m=A[i];`, after `i=k` (`k <= n`), `m` satisfies the invariant (set {v+1}):", "`m == max(A[0..k-1])`", ["`m == min(A[0..k-1])`", "`m == A[k]`", "`m` equals global max already"], v, 8),
                select("p_li_props", f"Which statements on loop invariants (set {v+1}) are true?", [("Maintenance assumes `I` and the loop guard hold before an iteration and proves `I` holds before the next", True), ("Loop invariants help prove partial correctness; a separate variant/bounding function proves termination", True), ("A trivial invariant like `true` suffices to prove postconditions", False), ("In Lomuto partition, elements `<= pivot` stay in prefix `[low..i]` and `> pivot` in `[i+1..j-1]`", True)], v, 9),
                numeric("p_li_pow", f"Fast modular exponentiation maintains `ans * base^exp == orig_base^orig_exp`: start `base=2, exp={5+v}, ans=1`. After 1 iteration where `exp` is odd -> `ans*=base`, `base*=base`, `exp//=2`: what is `ans` if `exp` started odd else `1`?", 2 if (5 + v) % 2 == 1 else 1, 10),
            ],
        )
    return (
        [
            choice("h_li_maint", f"What does 'Maintenance' prove for a loop invariant `I` (case {v+1})?", "If `I` holds before an iteration (with guard true), `I` still holds before the next iteration", ["`I` holds only at `i=0`", "`I` terminates the loop", "`I` runs in constant time"], v, 1),
            choice("h_li_role", f"Why are loop invariants used in algorithm design (variant {v+1})?", "Rigorous proof of loop correctness and avoiding off-by-one boundary bugs", ["Speeding up CPU cache", "Compressing binaries", "Generating random numbers"], v, 2),
            numeric("h_li_bsearch_hi", f"Binary search invariant: `target`, if present, lies in `A[lo..hi]`. At `lo=0, hi={19+v}`, `mid=9` and `A[9] > target`. What is new `hi`?", 8, 3),
        ],
        [
            choice("h_li_sel", f"In Selection Sort at the start of iteration `i`, the loop invariant says (case {v+1}):", "`A[0..i-1]` holds the `i` smallest elements of `A` in sorted order", ["`A[i..n-1]` is sorted", "`A[0..i-1]` contains the `i` largest elements", "Every element was moved once"], v, 5),
            choice("h_li_variant", f"To prove termination alongside partial correctness, we pair a loop invariant with a (variant {v+1}):", "Strictly decreasing non-negative integer loop variant (ranking function)", ["Static global pointer", "Hash collision counter", "Master theorem case"], v, 6),
            numeric("h_li_dnf", f"Dutch National Flag 3-way partition maintains `[0..lo-1] < piv`, `[lo..mid-1] == piv`, `[hi+1..n-1] > piv`. When `n={10+v}`, `lo=2, mid=5, hi=7`, how many unclassified elements `[mid..hi]` remain?", 3, 4),
        ],
        [
            numeric("h_li_euclid", f"Euclid's GCD loop maintains `gcd(a, b) == gcd(a_0, b_0)` with variant `b >= 0`. Starting `(48, {18+v*6})`: after 1 iteration `(a, b) -> (b, a % b)`, what is the new `b`?", 48 % (18 + v * 6), 8),
            select("h_li_facts", f"Select true statements about loop invariants (variant {v+1}):", [("Initialization + Maintenance correspond to mathematical induction base case and inductive step", True), ("If loop guard fails (`!cond`) and `I` holds, `I && !cond` should imply the postcondition", True), ("A loop invariant only needs to hold after the loop exits, not before iteration 1", False), ("For `while(lo <= hi)`, termination implies `lo == hi + 1`", True)], v, 9),
            numeric("h_li_inv_sum", f"A loop computes `p = x^k` via `for(k=0; k<{4+v}; k++) p *= x;`. When `x=3` and invariant `p == x^k` holds before iteration `k={3+v}`, what is `p`?", 3 ** (3 + v), 10),
        ],
    )


def m_way_search_trees(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    m = 4 + (v % 3)
    if split == "practice":
        return (
            [
                numeric("p_mw_keys", f"In an `M`-way search tree node with `M = {m}` child pointers, what is the maximum number of keys stored in a single node (`M - 1`)?", m - 1, 1),
                choice("p_mw_why", f"Why do databases/filesystems prefer `M`-way / B-Trees over binary search trees (case {v+1})?", "High branching factor `M` shrinks tree height `O(log_M n)`, minimizing disk block I/Os", ["M-way trees need zero key comparisons", "Binary trees cannot store strings", "M-way trees use O(1) space per node regardless of M"], v, 2),
                numeric("p_mw_max_nodes", f"In a `{m}`-way search tree of height `1` (root at level 0 with `M` children at level 1, max keys per node), what is the maximum total keys (`M^2 - 1`)?", m * m - 1, 3),
            ],
            [
                numeric("p_mw_children", f"If a node in an `M`-way search tree currently holds `{3+v}` keys, how many child subtrees does it split the key space into (`keys + 1`)?", 4 + v, 4),
                choice("p_mw_order", f"In an `M`-way search tree node with sorted keys `k_1 < k_2 < ... < k_j`, keys in child subtree `C_i` (between `k_i` and `k_{{i+1}}`) satisfy (variant {v+1}):", "`k_i < x < k_{i+1}` (distinct keys)", ["`x < k_1`", "`x > k_j`", "Arbitrary unsorted values"], v, 5),
                choice("p_mw_bal", f"Unbalanced `M`-way search trees can still degenerate to height `O(n)` unless balanced via rules such as (case {v+1}):", "B-Tree / B+ Tree minimum-occupancy and uniform leaf-depth invariants", ["Bubble sorting each level", "Doubling array size", "Hashing node pointers"], v, 6),
            ],
            [
                numeric("p_mw_btree_h", f"In an `{m}`-way search tree of height `2` (`root` at level 0), what is the maximum total number of keys (`M^3 - 1`)?", m ** 3 - 1, 8),
                select("p_mw_props", f"Which statements on `M`-way search trees (set {v+1}) are true?", [("Every node with `k` keys has at most `k + 1` non-empty children (`k <= M - 1`)", True), ("In-order traversal visits all keys in sorted order", True), ("Every `M`-way search tree is automatically height-balanced without insertion/deletion rules", False), ("B+ Trees link all leaf nodes sequentially for fast range scans", True)], v, 9),
                numeric("p_mw_min_keys", f"In a B-Tree of order `M=5` (`ceil(M/2)=3` min children for non-root internal nodes -> min `2` keys per non-root node), what is the minimum total number of keys at height `2` (root 1 key -> 2 children -> each 2 keys -> 6 leaves each 2 keys)?", 1 + 2 * 2 + 6 * 2, 10),
            ],
        )
    return (
        [
            numeric("h_mw_max_ptrs", f"If a node in an `M`-way search tree holds at most `{5+v}` keys, what is its order `M` (max children per node)?", 6 + v, 1),
            choice("h_mw_inord", f"Which traversal of an `M`-way search tree yields keys in sorted ascending order (case {v+1})?", "Generalized in-order (`C_0, k_1, C_1, k_2, ..., C_j`)", ["Level-order BFS", "Pre-order (`keys, then all C_i`)", "Post-order"], v, 2),
            numeric("h_mw_h0_keys", f"What is the maximum number of keys in an `M={m}`-way search tree of height `0` (root only)?", m - 1, 3),
        ],
        [
            numeric("h_mw_bplus", f"In a `{m}`-way search tree node with keys `[10, 25, 40]` (ignoring upper `M` limit if `M>=4`), which 0-based child pointer `C_0..C_3` is followed to search for key `{28+v}`?", 2, 4),
            choice("h_mw_cmp", f"Searching within an `M`-way node of `k` keys typically uses binary search in `O(log M)` RAM time so that disk block reads stay (variant {v+1}):", "O(log_M n)", ["O(n)", "O(M log n)", "O(1) always"], v, 5),
            choice("h_mw_split", f"What prevents an unbalanced `M`-way search tree from collapsing into a linked chain under sorted insertions (case {v+1})?", "Node splitting and bottom-up promotion (as in B-Trees)", ["Inserting keys at random slots inside a single node", "Using 1-way pointers", "Disallowing deletions"], v, 6),
        ],
        [
            numeric("h_mw_btree_min", f"What is the minimum number of keys in a non-root node of a B-Tree of even order `M={6 + 2*(v%2)}` (`ceil(M/2) - 1`, variant {v+1})?", (6 + 2 * (v % 2)) // 2 - 1, 8),
            select("h_mw_facts", f"Select true statements about `M`-way search trees (variant {v+1}):", [("Keys inside each node are maintained in sorted order", True), ("A `2-3` tree is an example of a balanced `3`-way B-tree", True), ("An `M`-way search tree node with `M` pointers can hold `M` keys", False), ("B-trees grow upward from the root when the root splits", True)], v, 9),
            numeric("h_mw_max_3", f"What is the maximum total number of keys in a `{3+v}`-way search tree of height `2` (`M^3 - 1`)?", (3 + v) ** 3 - 1, 10),
        ],
    )


def maximum_subarray(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_ms_dc", f"In the divide-and-conquer Maximum Subarray algorithm, where can the optimal contiguous subarray lie (case {v+1})?", "Entirely in left half, entirely in right half, or crossing the midpoint", ["Only in the left half", "Only single elements", "Always spanning `[0..n-1]`"], v, 1),
                numeric("p_ms_val1", f"Find the maximum contiguous subarray sum of `[-2, 4, -1, {3+v}, -5, 2]`.", max(4, 4 - 1 + 3 + v), 2),
                choice("p_ms_time", f"What is the time complexity of divide-and-conquer Maximum Subarray (`T(n) = 2T(n/2) + Theta(n)`, variant {v+1})?", "O(n log n)", ["O(n)", "O(n^2)", "O(log n)"], v, 3),
            ],
            [
                numeric("p_ms_cross", f"Left half `[2, -5, 4, 1]` (`mid` at end of left), Right half `[3, -2, {4+v}, -8]`. What is the maximum crossing subarray sum (`best_left_suffix + best_right_prefix`)?", 5 + (3 - 2 + 4 + v), 5),
                choice("p_ms_kadane", f"Which algorithm solves Maximum Subarray faster (`O(n)` time, `O(1)` space) than divide-and-conquer (case {v+1})?", "Kadane's algorithm (1D DP)", ["Binary search", "Merge sort", "Strassen's algorithm"], v, 4),
                choice("p_ms_allneg", f"If ALL elements of a non-empty array are negative (e.g. `[-5, -2, -9]`) and non-empty subarray is required (variant {v+1}), the maximum sum is:", "-2 (the single largest element)", ["0", "-16", "-5"], v, 6),
            ],
            [
                numeric("p_ms_val2", f"Compute maximum contiguous non-empty subarray sum of `[-3, 5, -2, 4, -6, {5+v}, 2, -1]`.", max(5 - 2 + 4, 5 + v + 2, 5 - 2 + 4 - 6 + 5 + v + 2), 8),
                select("p_ms_props", f"Which statements on Divide-and-Conquer Maximum Subarray (set {v+1}) are true?", [("Finding the best crossing subarray takes `Theta(n)` by scanning outward left and right from `mid`", True), ("Total divide-and-conquer runtime solves `T(n) = 2T(n/2) + Theta(n)` to `Theta(n log n)`", True), ("Checking every crossing subarray pair `(i, j)` in `O(n^2)` still keeps D&C at `O(n log n)`", False), ("Kadane's DP improves over D&C to `O(n)` time", True)], v, 9),
                numeric("p_ms_kadane_trace", f"Array `[-1, 3, -2, 5, -4, {3+v}]`. Track Kadane's `cur_max`: at index 3 (`val=5`), what is `cur_max` (`max(5, 5 + prev)`)?", 6, 10),
            ],
        )
    return (
        [
            numeric("h_ms_basic", f"Find the maximum contiguous subarray sum of `[1, -3, 5, {2+v}, -4]`.", 5 + 2 + v, 1),
            choice("h_ms_cross_cost", f"In D&C Maximum Subarray, finding the maximum subarray crossing `mid` takes (case {v+1}):", "O(n) time (one left suffix scan + one right prefix scan)", ["O(n^2)", "O(1)", "O(n log n)"], v, 2),
            choice("h_ms_sub", f"Does Maximum Subarray require elements to be contiguous (variant {v+1})?", "Yes (unlike a non-contiguous subsequence)", ["No, arbitrary indices", "Only positive indices", "Only even indices"], v, 3),
        ],
        [
            numeric("h_ms_cross_calc", f"Left half ends `[3, -4, 6]`, Right half starts `[2, -1, {3+v}, -9]`. Maximum crossing subarray sum?", 6 + (2 - 1 + 3 + v), 5),
            numeric("h_ms_neg", f"Maximum non-empty contiguous subarray sum of `[-8, -{3+v}, -12, -5]`?", -(3 + v) if -(3 + v) > -5 else -5, 4),
            choice("h_ms_dc_space", f"What is the auxiliary stack space of recursive D&C Maximum Subarray (case {v+1})?", "O(log n)", ["O(1)", "O(n)", "O(n log n)"], v, 6),
        ],
        [
            numeric("h_ms_stock", f"Stock prices `[10, 7, 12, 8, {15+v}, 6]`: transform to daily diffs `[-3, +5, -4, +(7+v), -(9+v)]` and find max single-buy/sell profit (max subarray of diffs).", (5 - 4 + 7 + v) if (5 - 4 + 7 + v) > (7 + v) else (7 + v), 8),
            select("h_ms_facts", f"Select true statements about Maximum Subarray (variant {v+1}):", [("Dividing into halves reduces to left, right, and crossing subproblems", True), ("Prefix-sum differences turn subarray sums into `P[j] - P[i]`", True), ("D&C Maximum Subarray runs faster than `O(n log n)`", False), ("Divide-and-conquer generalizes cleanly to 2D or segment-tree dynamic updates (`max_prefix`, `max_suffix`, `total`, `best`)", True)], v, 9),
            numeric("h_ms_val3", f"Compute maximum contiguous subarray sum of `[4, -5, 3, {2+v}, -1, 4, -7, 3]`.", 3 + (2 + v) - 1 + 4, 10),
        ],
    )


def primality_testing(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_pt_flt", f"Fermat's Little Theorem states that if `p` is prime and `gcd(a, p) = 1`, then `a^(p-1) mod p` equals (case {v+1}):", "1", ["0", "p - 1", "a"], v, 1),
                numeric("p_pt_trial", f"To deterministically test if `{41 + v * 2}` is prime via trial division, up to what integer `floor(sqrt(n))` do you need to test divisors?", math.isqrt(41 + v * 2), 2),
                choice("p_pt_type", f"Miller-Rabin and Fermat primality tests are which kind of randomized algorithm (variant {v+1})?", "Monte Carlo (one-sided error: primes always pass, composites fail with high prob)", ["Las Vegas (zero error)", "Deterministic O(log n)", "Exponential DP"], v, 3),
            ],
            [
                choice("p_pt_carm", f"Why does Fermat's test fail on Carmichael numbers such as `561` (case {v+1})?", "`a^(n-1) == 1 (mod n)` holds for ALL `a` coprime to `n`, even though `n` is composite", ["561 is prime", "Modular exponentiation overflows", "`gcd(a, n)` cannot be computed"], v, 5),
                numeric("p_pt_fermat", f"Test Fermat witness `a=2` on composite `n=9`: compute `2^8 mod 9` (shows `!= 1`, so 2 is a Fermat witness!).", pow(2, 8, 9), 4),
                choice("p_pt_mr_err", f"Running `k` independent bases of Miller-Rabin bounds a composite's false-positive probability by at most (variant {v+1}):", "(1/4)^k", ["(1/2)^k only", "1/k", "0"], v, 6),
            ],
            [
                numeric("p_pt_mr_d", f"In Miller-Rabin for `n = {25 + v * 8}`, write `n - 1 = 2^s * d` with `d` odd: compute `d`.", (lambda m: m // (m & -m))(24 + v * 8), 8),
                select("p_pt_props", f"Which statements on randomized primality testing (set {v+1}) are true?", [("If Miller-Rabin outputs 'composite', `n` is 100% guaranteed composite", True), ("Repeating Miller-Rabin `k` times drives false-prime probability below `4^(-k)`", True), ("Carmichael numbers fool Miller-Rabin for every coprime base", False), ("Modular exponentiation computes `a^d mod n` in `O(log d)` multiplications", True)], v, 9),
                numeric("p_pt_modpow", f"Compute `2^6 mod {11+v*2}` using modular arithmetic.", pow(2, 6, 11 + v * 2), 10),
            ],
        )
    return (
        [
            choice("h_pt_mc_side", f"When Miller-Rabin outputs 'probably prime' (case {v+1}), could `n` actually be composite?", "Yes, with probability at most `(1/4)^k`, whereas 'composite' is always certain", ["No, 'probably prime' is 100% certain", "Both outputs can err", "Primes can be called composite"], v, 2),
            numeric("h_pt_sqrt", f"How many integers from `2` to `floor(sqrt(n))` are checked in basic trial division for `n={49 + v * 10}`?", math.isqrt(49 + v * 10) - 1, 1),
            choice("h_pt_nontriv", f"What extra property beyond Fermat's test does Miller-Rabin exploit for prime `n` (variant {v+1})?", "Non-trivial square roots of `1 mod n`: `x^2 == 1 (mod n)` implies `x == +/-1 (mod n)` when `n` is prime", ["`n` must be even", "All primes are `3 mod 4`", "Dividing by `n/2`"], v, 3),
        ],
        [
            numeric("h_pt_k", f"To guarantee false-positive probability `<= 2^(-{12 + v * 4})` in Miller-Rabin (`4^(-k) <= 2^(-2k)`), what minimum integer rounds `k` suffices?", 6 + v * 2, 5),
            numeric("h_pt_sqrt1", f"For composite `n={15 if v==0 else (21 if v==1 else 35)}`, `x={4 if v==0 else (8 if v==1 else 6)}` (`x != +/-1 mod n`) satisfies `x^2 mod n = ?` (a non-trivial square root of 1 mod `n`).", 1, 4),
            choice("h_pt_time", f"Time complexity of `k`-round Miller-Rabin on an `n`-bit integer (`log N` bits) using schoolbook multiplication is (case {v+1}):", "O(k log^3 N)", ["O(N)", "O(sqrt(N))", "O(k)"], v, 6),
        ],
        [
            numeric("h_pt_mr_s", f"Write `n - 1 = 2^s * d` (`d` odd) for `n = {33 + v * 16}`: what is `s`?", ((32 + v * 16) & -(32 + v * 16)).bit_length() - 1, 8),
            select("h_pt_facts", f"Select true statements about Fermat and Miller-Rabin tests (variant {v+1}):", [("Trial division takes `O(sqrt(N))` which is exponential in the bit-length `log N`", True), ("Every prime `p > 2` passes Miller-Rabin for every base `a in [2, p-2]`", True), ("Fermat's test fails on zero composite numbers", False), ("AKS proved deterministic primality testing is in `P`, though Miller-Rabin remains much faster in practice", True)], v, 9),
            numeric("h_pt_witness", f"Check base `a=2` for `n=15`: `15 - 1 = 14 = 2^1 * 7`. Compute `2^7 mod 15` (`!= 1` and `!= 14` => witness!).", pow(2, 7, 15), 10),
        ],
    )


def radix_sort(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_rs_order", f"In LSD Radix Sort on multi-digit integers, in what order are digits processed (case {v+1})?", "From least significant digit (LSD) to most significant digit (MSD)", ["From most significant digit to LSD only", "Random digit order", "Middle digit first"], v, 1),
                choice("p_rs_sub", f"What crucial property MUST the inner digit-sorting subroutine have in LSD Radix Sort (variant {v+1})?", "Stability (e.g. Counting Sort)", ["In-place O(1) space only", "O(n log n) comparison tree", "Random pivot choice"], v, 2),
                numeric("p_rs_passes", f"How many passes does base-10 LSD Radix Sort make to sort 4-digit numbers (`0..9999`, set {v+1})?", 4, 3),
            ],
            [
                numeric("p_rs_time_bits", f"Sorting `n` `32`-bit integers in base `256` (`8` bits per digit) runs in `d` passes of Counting Sort (`k=256`). What is `d`?", 4, 4),
                choice("p_rs_trace", f"After pass 1 (units digit) of LSD Radix Sort on `[32, 15, {22+v*10}, 41]`, what is the order of elements?", str([41, 32, 22 + v * 10, 15]), [str([15, 22 + v * 10, 32, 41]), str([32, 22 + v * 10, 15, 41]), str([22 + v * 10, 32, 41, 15])], v, 5),
                choice("p_rs_base", f"Choosing base `b = n` for `n` integers in `[0, n^3 - 1]` gives `d = 3` passes and total runtime (case {v+1}):", "O(n)", ["O(n^2)", "O(n log n)", "O(n^3)"], v, 6),
            ],
            [
                numeric("p_rs_ops", f"Sorting `n={100+v*20}` `32`-bit ints in base `16` (`4` bits/digit -> `d=8`, `k=16`): compute `d * (n + k)`.", 8 * (100 + v * 20 + 16), 8),
                select("p_rs_props", f"Which statements on Radix Sort (set {v+1}) are true?", [("If the digit sort were unstable, pass `k` could corrupt the relative ordering built by passes `1..k-1`", True), ("Complexity is `O(d * (n + b))` where `d` is digit count and `b` is radix", True), ("LSD Radix Sort cannot be made stable", False), ("For `b`-bit integers grouped in `r`-bit chunks (`d = b/r`), picking `r ~ log2(n)` balances `d` and `2^r`", True)], v, 9),
                numeric("p_rs_msd_pass", f"Sort `[170, 45, 75, 90, 802, {24+v}]` by tens digit (after stable units pass `[170, 90, 802, 24+v, 45, 75]`): which number sits at index 1 (`1`-based 2nd)?", 24 + v, 10),
            ],
        )
    return (
        [
            choice("h_rs_comp", f"Does Radix Sort perform key-to-key `<` comparisons between full numbers (case {v+1})?", "No, it distributes keys into digit buckets", ["Yes, via binary tree", "Yes, at each pass", "Only on the last digit"], v, 1),
            numeric("h_rs_passes_bin", f"How many passes does binary (base-2) LSD Radix Sort make on `{8+v}`-bit unsigned integers?", 8 + v, 2),
            choice("h_rs_msd", f"Unlike LSD Radix Sort, MSD Radix Sort sorts from most significant digit first and recurses into (variant {v+1}):", "Each non-empty bucket separately (like Quicksort multi-way)", ["One merged flat array without splitting", "Least significant digit next globally", "Binary heap"], v, 3),
        ],
        [
            numeric("h_rs_base_d", f"To sort integers up to `10^6 - 1` using base `b = 100` (`k=100`), how many Radix passes `d` are needed?", 3, 4),
            choice("h_rs_bound", f"Why does sorting `n` keys in `[0, n^k)` take `O(k * n)` in base `n`, not contradicting `Omega(n log n)` (case {v+1})?", "Radix Sort uses key digits directly in buckets rather than a comparison decision tree (and `k` grows if key bit-length exceeds `O(log n)`)", ["`O(kn)` equals `O(n log n)`", "Comparisons are hidden", "Only works for `k=1`"], v, 6),
            numeric("h_rs_trace_u", f"After pass 1 (ones digit) on `[43, 18, 23, {51+v*10}]` (`v<=3`), what element is at index 2 (0-based)?", 23, 5),
        ],
        [
            numeric("h_rs_space", f"LSD Radix Sort on `n={50+v*10}` ints with base `b=256` needs an output buffer of size `n` + bucket counts of size `256` (`4` bytes/int). Total aux bytes?", 4 * (50 + v * 10 + 256), 8),
            select("h_rs_facts", f"Select true statements about Radix Sort (variant {v+1}):", [("LSD Radix Sort's output is stable when its underlying digit sort is stable", True), ("Increasing the radix `b` reduces the number of passes `d = ceil(log_b(max_val + 1))` at the cost of larger count arrays", True), ("LSD Radix Sort can sort unbounded variable-length strings faster than MSD without padding/length bucketing", False), ("Signed 32-bit integers can be LSD-radix-sorted by flipping the sign bit on the MSB pass", True)], v, 9),
            numeric("h_rs_opt_r", f"Sorting `n = 1024` (`2^{10}`) `30`-bit integers with chunk width `r = 10` bits: how many passes `d` (`30/10`) times `(n + 2^r)` = `d * 2048` (`+{v}` -> `3 * 2048`)?", 6144, 10),
        ],
    )


def recurrence_from_code(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_rc_bsearch", f"What recurrence describes `f(n)` that does `O(1)` work and makes 1 recursive call on `n/2` (case {v+1})?", "T(n) = T(n/2) + O(1)", ["T(n) = 2T(n/2) + O(n)", "T(n) = T(n-1) + O(1)", "T(n) = 2T(n-1) + O(1)"], v, 1),
                choice("p_rc_ms", f"Code loops `O(n)` to merge after calling `f(low, mid)` and `f(mid+1, high)`. Its recurrence is (variant {v+1}):", "T(n) = 2T(n/2) + Theta(n)", ["T(n) = T(n/2) + Theta(n)", "T(n) = 2T(n-1) + O(1)", "T(n) = T(n/2) + O(1)"], v, 2),
                numeric("p_rc_eval", f"Given code recurrence `T(1) = 1`, `T(n) = 2*T(n/2) + n`, evaluate `T({2**(v+3)})`.", (2 ** (v + 3)) * (v + 4), 3),
            ],
            [
                choice("p_rc_loop_rec", f"A function runs `for(i=0;i<n;i++)` then calls `f(n-1)` once. Its recurrence is (case {v+1}):", "T(n) = T(n-1) + Theta(n)", ["T(n) = T(n/2) + Theta(n)", "T(n) = 2T(n-1) + O(1)", "T(n) = T(n-1) + O(1)"], v, 4),
                choice("p_rc_3calls", f"Karatsuba-style code splits into size `n/2`, performs `3` recursive calls, and combines in `O(n)` time. What is its asymptotic solution (variant {v+1})?", "Theta(n^(log2 3))", ["Theta(n^2)", "Theta(n log n)", "Theta(n)"], v, 6),
                numeric("p_rc_quad", f"Code runs `for(i=0;i<n;i++)` (`n` ops) and makes 1 call `f(n-1)` (`T(0)=0`). Exact `T({6+v})`?", (6 + v) * (7 + v) // 2, 5),
            ],
            [
                numeric("p_rc_exact_tree", f"Code does `n^2` work and makes `4` recursive calls of size `n/2` (`T(1) = 1`). Compute exact `T({4*(2**(v%2))})` (case {v+1}).", (lambda n: (lambda fn: fn(fn, n))(lambda self, m: 1 if m == 1 else m * m + 4 * self(self, m // 2)))(4 * (2 ** (v % 2))), 8),
                select("p_rc_props", f"Which statements on writing recurrences from recursive code (set {v+1}) are true?", [("Each recursive call adds a `T(subproblem_size)` term to the RHS", True), ("Non-recursive loops/work inside the function form the additive `f(n)` driving term", True), ("Two sequential calls `f(n-1); f(n-1);` contribute `T(n-1)` once", False), ("A recursive call inside a `for(i=0;i<k;i++)` loop contributes `k * T(subsize)`", True)], v, 9),
                numeric("p_rc_loop_calls", f"Code runs `for(int i=0; i<3; i++) res += f(n/2);` plus `2*n` work outside the loop (`T(1) = 1`). Compute exact `T({4*(2**v)})`.", (lambda fn: fn(fn, 4 * (2 ** v)))(lambda self, m: 1 if m == 1 else 3 * self(self, m // 2) + 2 * m), 10),
            ],
        )
    return (
        [
            choice("h_rc_two_lin", f"Naive Fibonacci `return f(n-1) + f(n-2);` has recurrence (case {v+1}):", "T(n) = T(n-1) + T(n-2) + O(1)", ["T(n) = 2T(n/2) + O(1)", "T(n) = T(n-1) + O(n)", "T(n) = T(n/2) + O(n)"], v, 1),
            choice("h_rc_lin", f"Code executes `O(1)` work and calls `f(n-1)`. Its recurrence solves to (variant {v+1}):", "Theta(n)", ["Theta(log n)", "Theta(n log n)", "Theta(2^n)"], v, 2),
            numeric("h_rc_base", f"Code does `n` ops and calls `f(n/2)` once (`T(1) = 1`). Compute exact `T({2**(v+3)})`.", sum(2 ** k for k in range(v + 4)), 3),
        ],
        [
            choice("h_rc_nested_call", f"Code runs `for(i=0;i<n;i++) for(j=0;j<n;j++)` and calls `f(n/2)` twice. Its recurrence is (case {v+1}):", "T(n) = 2T(n/2) + Theta(n^2)", ["T(n) = 2T(n/2) + Theta(n)", "T(n) = T(n/2) + Theta(n^2)", "T(n) = 4T(n/2) + Theta(n)"], v, 4),
            choice("h_rc_sol_above", f"What does `T(n) = 2T(n/2) + Theta(n^2)` solve to by Master Theorem (variant {v+1})?", "Theta(n^2)", ["Theta(n^2 log n)", "Theta(n log n)", "Theta(n^3)"], v, 5),
            numeric("h_rc_calls_loop", f"Given `void g(int n){{ if(n<=1)return; for(int i=0;i<n;i++) g(n-1); }}`, how many total calls occur for `n={3 + (v % 2)}` (case {v+1})?", (lambda fn: fn(fn, 3 + (v % 2)))(lambda self, m: 1 if m <= 1 else 1 + m * self(self, m - 1)), 6),
        ],
        [
            numeric("h_rc_strassen", f"Strassen-like code makes `7` calls of size `n/2` and `18 * (n/2)^2` additions (`T(1)=1`). Compute exact `T({2 if v%2==0 else 4})` (variant {v+1}).", 25 if v % 2 == 0 else 247, 8),
            select("h_rc_facts", f"Select true statements about deriving recurrences from code (variant {v+1}):", [("Tail recursion `f(n-1)` with `O(1)` work has `T(n) = T(n-1) + O(1)`", True), ("A `for(i=1;i<=n;i*=2)` pre-work loop before calling `f(n/2)` adds `Theta(log n)` to the RHS", True), ("The number of recursive branches has no effect on asymptotic runtime", False), ("Dividing into unequal fractions `n/3` and `2n/3` yields `T(n) = T(n/3) + T(2n/3) + f(n)`", True)], v, 9),
            numeric("h_rc_halve_2", f"Code: `int f(int n){{ if(n<=1) return 1; return f(n/2) + f(n/2) + n*n; }}` (`T(1) = 1`). Compute exact `T({4*(2**v)})`.", (lambda fn: fn(fn, 4 * (2 ** v)))(lambda self, m: 1 if m <= 1 else 2 * self(self, m // 2) + m * m), 10),
        ],
    )


def strassen_matrix_multiplication(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                numeric("p_st_muls", f"How many recursive `(n/2) x (n/2)` matrix multiplications does Strassen's algorithm perform per level (instead of 8, case {v+1})?", 7, 1),
                choice("p_st_time", f"What is the asymptotic time complexity of Strassen's `n x n` matrix multiplication (variant {v+1})?", "O(n^(log2 7)) ~ O(n^2.807)", ["O(n^3)", "O(n^2 log n)", "O(n^2)"], v, 2),
                numeric("p_st_naive", f"How many scalar multiplications does naive 2x2 matrix multiplication perform (`2^3`)?", 8, 3),
            ],
            [
                choice("p_st_rec", f"Which recurrence gives Strassen's runtime (case {v+1})?", "T(n) = 7T(n/2) + Theta(n^2)", ["T(n) = 8T(n/2) + Theta(n^2)", "T(n) = 7T(n/2) + Theta(n)", "T(n) = 4T(n/2) + Theta(n^2)"], v, 4),
                choice("p_st_add", f"What increases in Strassen's single step compared to naive D&C 8-subproblem multiplication (variant {v+1})?", "The number of submatrix additions/subtractions (`18` vs `4`), trading extra `O(n^2)` additions for 1 fewer recursive multiply", ["Recursion depth", "Number of multiplications increases", "Space becomes O(1)"], v, 5),
                numeric("p_st_base", f"With 2 levels of Strassen recursion (`n -> n/2 -> n/4`), how many `n/4 x n/4` leaf multiplications occur (`7^2`)?", 49, 6),
            ],
            [
                numeric("p_st_leaf_muls", f"After `{3 + (v % 2)}` levels of Strassen decomposition, how many recursive submatrix multiplications exist (`7^k`)?", 7 ** (3 + (v % 2)), 8),
                select("p_st_props", f"Which statements on Strassen's algorithm (set {v+1}) are true?", [("Strassen cuts recursive matrix multiplications from 8 to 7, yielding `Theta(n^(log2 7))`", True), ("Practical implementations switch back to standard/blocked multiplication below a crossover size `n_0`", True), ("Strassen runs in `O(n^2)` time", False), ("Matrix addition is only `Theta(n^2)`, so saving 1 recursive multiply asymptotically dominates", True)], v, 9),
                numeric("p_st_diff", f"At recursion depth `k=3`, naive 8-way D&C performs `8^3 = 512` submatrix multiplies while Strassen performs `7^3 = 343`. How many multiplies are saved (`512 - 343`)?", 169, 10),
            ],
        )
    return (
        [
            choice("h_st_naive_cmp", f"Naive D&C matrix multiplication (`8` multiplies of `n/2` + `4` `n^2` additions) still runs in (case {v+1}):", "Theta(n^3)", ["Theta(n^2.81)", "Theta(n^2 log n)", "Theta(n^2)"], v, 1),
            numeric("h_st_saves", f"At a single level of recursion, Strassen reduces `8` recursive multiplications down to `7`, saving how many multiplications per node?", 1, 2),
            choice("h_st_hybrid", f"Why do hybrid Strassen solvers stop recursing at `n <= 64` (variant {v+1})?", "High constant overhead of 18 additions and poorer cache locality outweigh asymptotic savings at small `n`", ["7 is odd", "Matrices smaller than 64 are singular", "Division by zero occurs"], v, 3),
        ],
        [
            numeric("h_st_pad", f"To run Strassen on a `5 x 5` matrix using standard even halving up to power of 2, it is zero-padded to size `k x k`. What is `k`?", 8, 4),
            choice("h_st_stab", f"Compared to standard `ijk` matrix multiplication, Strassen's algorithm can exhibit slightly worse (case {v+1}):", "Numerical floating-point stability (larger error constant due to extra additions/subtractions)", ["Asymptotic worst-case complexity", "Big-O space on `2^k` sizes", "Determinism"], v, 6),
            numeric("h_st_naive_ops", f"Standard iterative multiplication of two `{4+v} x {4+v}` matrices performs how many scalar multiplications (`n^3`)?", (4 + v) ** 3, 5),
        ],
        [
            numeric("h_st_depth_k", f"Starting at `1024 x 1024`, recursing down to `128 x 128` (`3` Strassen levels) yields how many `128 x 128` base multiplications?", 343, 8),
            select("h_st_facts", f"Select true statements about Strassen's matrix multiplication (variant {v+1}):", [("Strassen's 7 products `P1..P7` recover all 4 quadrants of `C = A*B` via linear combinations", True), ("Odd-sized matrices can be padded with zeros to an even size or next power of 2", True), ("Strassen requires the input matrices to be symmetric", False), ("Master Theorem Case 1 applies because `n^(log2 7) > n^2` polynomially", True)], v, 9),
            numeric("h_st_2x2", f"Multiply `A = [[1, 2], [3, 4]]` and `B = [[2, 0], [1, {1+v}]]`: compute `(C[0][0] + C[1][1])`.", (1 * 2 + 2 * 1) + (3 * 0 + 4 * (1 + v)), 10),
        ],
    )


def subset_sum_recursive(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_ssr_branch", f"At each element `a[i]` in recursive Subset Sum (`target T`), what two recursive branches are explored (case {v+1})?", "Include `a[i]` (target `T - a[i]`) and Exclude `a[i]` (target `T`)", ["Multiply `T` by `a[i]` and divide", "Sort left and right", "Only include if `a[i]` is even"], v, 1),
                numeric("p_ssr_tree", f"Without pruning, how many leaf calls exist in recursive Subset Sum over `{4+v}` items (`2^n`)?", 2 ** (4 + v), 2),
                choice("p_ssr_base", f"When does recursive Subset Sum return `true` immediately (variant {v+1})?", "When `target == 0`", ["When `i == n` and `target > 0`", "When `target < 0`", "When `a[i] > target`"], v, 3),
            ],
            [
                numeric("p_ssr_cnt", f"For set `{{2, 3, 5, 7}}`, how many distinct subsets sum to `{7+v%2*3}`?", 2 if v % 2 == 0 else 1, 5),
                choice("p_ssr_time", f"What is the worst-case time complexity of naive recursive Subset Sum on `n` positive integers (case {v+1})?", "O(2^n)", ["O(n^2)", "O(n log n)", "O(n)"], v, 4),
                choice("p_ssr_prune", f"When all elements are positive, which branch can be pruned immediately (variant {v+1})?", "Include `a[i]` whenever `a[i] > remaining_target` (or remaining sum `< target`)", ["Exclude `a[i]` when `a[i] <= target`", "Always prune at `i=0`", "Never prune"], v, 6),
            ],
            [
                numeric("p_ssr_ways", f"Count subsets of `{{1, 2, 3, 4, 5}}` summing to `{6 + (v % 3)}`.", sum(1 for m in range(32) if sum([1, 2, 3, 4, 5][i] for i in range(5) if (m >> i) & 1) == 6 + (v % 3)), 8),
                select("p_ssr_props", f"Which statements on recursive Subset Sum (set {v+1}) are true?", [("Naive recursion forms a binary decision tree of depth `n` and worst-case `O(2^n)` time", True), ("Memoizing `(i, remaining_target)` converts it to pseudo-polynomial `O(n * T)` DP", True), ("Subset Sum with `O(n * T)` DP proves `P = NP`", False), ("Base case `target < 0` (for positive inputs) returns `false` without recursing further", True)], v, 9),
                numeric("p_ssr_max_le", f"For `{{3, 6, 8, {4+v}}}`, what is the largest subset sum `<= 12`?", max(s for m in range(16) for s in [sum([3, 6, 8, 4 + v][i] for i in range(4) if (m >> i) & 1)] if s <= 12), 10),
            ],
        )
    return (
        [
            choice("h_ssr_false", f"In positive-integer recursive Subset Sum, if `i == n` and `target > 0` (case {v+1}), return:", "false", ["true", "target", "n"], v, 1),
            numeric("h_ssr_ex", f"How many subsets of `{{1, 3, 4, 6}}` sum to `{7 if v%2==0 else 10}`?", 2 if v % 2 == 0 else 2, 2),
            choice("h_ssr_class", f"Subset Sum as a decision problem belongs to which complexity class (variant {v+1})?", "NP-complete", ["O(1)", "Undecidable", "O(log n)"], v, 3),
        ],
        [
            numeric("h_ssr_ways2", f"Count subsets of `{{2, 4, 5, 7, 9}}` summing to `{11 + (v % 3) * 2}`.", sum(1 for m in range(32) if sum([2, 4, 5, 7, 9][i] for i in range(5) if (m >> i) & 1) == 11 + (v % 3) * 2), 5),
            choice("h_ssr_dp_why", f"Why is `O(n * T)` Subset Sum DP called pseudo-polynomial rather than polynomial (case {v+1})?", "`T` is exponential in the bit-length `log2(T)` of the numeric input", ["`n` is exponential", "DP uses recursion", "Sorting is required"], v, 6),
            numeric("h_ssr_space", f"What is the auxiliary call-stack space of backtracking Subset Sum on `n={15+v*3}` elements?", 15 + v * 3, 4),
        ],
        [
            numeric("h_ssr_ways_large", f"Count subsets of `{{1, 2, 4, 5, 6}}` summing to `{7 + (v % 4)}`.", sum(1 for m in range(32) if sum([1, 2, 4, 5, 6][i] for i in range(5) if (m >> i) & 1) == 7 + (v % 4)), 8),
            select("h_ssr_facts", f"Select true statements about recursive Subset Sum (variant {v+1}):", [("Every subset corresponds to one root-to-leaf path in the include/exclude recursion tree", True), ("Prefix suffix-sums enable pruning when `cur_sum + suffix[i] < target`", True), ("Sorting elements alone reduces worst-case Subset Sum to `O(n log n)`", False), ("Target `0` is always achievable via the empty subset", True)], v, 9),
            numeric("h_ssr_calls_pruned", f"For `{{5, 6}}` and target `4` (with pruning `a[i] > rem`), `i=0` (`5 > 4`) skips include branch and only calls exclude `i=1` (`6 > 4`), which calls exclude `i=2` (base). How many total calls (`1 + 1 + 1`)?", 3, 10),
        ],
    )


def vertex_cover(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_vc_def", f"What is a vertex cover `S` of an undirected graph `G = (V, E)` (case {v+1})?", "A subset `S <= V` such that every edge `(u, v) in E` has at least one endpoint in `S`", ["A subset containing all vertices of degree 1", "A spanning tree of `G`", "A clique where all pairs connect"], v, 1),
                numeric("p_vc_star", f"In a star graph `K_{{1, {5+v}}}` (1 center connected to `{5+v}` leaves), what is the size of a minimum vertex cover?", 1, 2),
                numeric("p_vc_clique", f"What is the minimum vertex cover size of a complete graph `K_{{{4+v}}}` (`n - 1`)?", 3 + v, 3),
            ],
            [
                numeric("p_vc_path", f"What is the minimum vertex cover size of a path graph `P_{{{6+v}}}` with `{6+v}` vertices (`floor(n/2)`)?", (6 + v) // 2, 4),
                choice("p_vc_approx", f"Picking BOTH endpoints of a maximal matching gives a polynomial-time approximation to Minimum Vertex Cover with ratio (case {v+1}):", "2-approximation (never more than `2 * OPT`)", ["log(n)-approximation", "Exact optimal always", "1.5-approximation"], v, 5),
                choice("p_vc_indep", f"`S` is a vertex cover of `G` if and only if `V \\ S` is (variant {v+1}):", "An independent set", ["A clique", "A Hamiltonian cycle", "A connected component"], v, 6),
            ],
            [
                numeric("p_vc_bip", f"By Konig's theorem, in any bipartite graph, minimum vertex cover size equals maximum matching size. For complete bipartite `K_{{{3+v}, {6+v}}}`, what is min vertex cover size?", 3 + v, 8),
                select("p_vc_props", f"Which statements on Vertex Cover (set {v+1}) are true?", [("Decision Vertex Cover (`size <= k`) is NP-complete on general graphs", True), ("Adding both endpoints of an uncovered edge repeatedly yields a 2-approximation", True), ("Minimum Vertex Cover is identical to Minimum Dominating Set on every graph", False), ("On trees and bipartite graphs, Minimum Vertex Cover can be solved in polynomial time", True)], v, 9),
                numeric("p_vc_cycle", f"What is the minimum vertex cover size of an odd cycle `C_{{{5 + 2*(v%3)}}}` (`ceil(n/2)`)?", (5 + 2 * (v % 3) + 1) // 2, 10),
            ],
        )
    return (
        [
            numeric("h_vc_cycle_even", f"What is the minimum vertex cover size of an even cycle `C_{{{6 + 2*v}}}` (`n / 2`)?", 3 + v, 2),
            choice("h_vc_np", f"What is the computational complexity of Minimum Vertex Cover on general graphs (case {v+1})?", "NP-hard", ["O(V + E)", "O(V log V)", "Undecidable"], v, 1),
            numeric("h_vc_edge", f"A graph has a matching of `{4+v}` disjoint edges. Any valid vertex cover must contain at least how many vertices?", 4 + v, 3),
        ],
        [
            choice("h_vc_greedy_fail", f"Does greedily picking the highest-degree vertex always find the minimum vertex cover (variant {v+1})?", "No, high-degree greedy only gives an `O(log V)` approximation, not exact optimality", ["Yes, always exact", "Yes, 2-approximation strictly", "Yes, on all bipartite graphs only"], v, 5),
            numeric("h_vc_is_rel", f"A graph with `{10+v}` vertices has a maximum independent set of size `4`. What is its minimum vertex cover size (`|V| - alpha(G)`)?", 6 + v, 4),
            choice("h_vc_tree", f"How can Minimum Vertex Cover be solved in `O(V)` time on a tree (case {v+1})?", "Bottom-up tree DP (or repeatedly picking parents of leaves)", ["Trying all `2^V` subsets", "Running Floyd-Warshall", "Picking all leaves"], v, 6),
        ],
        [
            numeric("h_vc_2approx_max", f"If a graph's minimum vertex cover size is `{6+v}`, what is the worst-case size returned by the maximal-matching 2-approximation?", 2 * (6 + v), 8),
            select("h_vc_facts", f"Select true statements about Vertex Cover (variant {v+1}):", [("Minimum vertex cover size + maximum independent set size = `|V|`", True), ("Every vertex cover must touch at least one endpoint of every edge in any matching", True), ("Greedy highest-degree vertex selection is a constant-factor 2-approximation", False), ("For `K_n`, any `n - 1` vertices form a minimum vertex cover", True)], v, 9),
            numeric("h_vc_tree_ex", f"A path `1-2-3-4-5` has leaf-attach `3-6` (`6` vertices, edges `(1,2),(2,3),(3,4),(4,5),(3,6)`). What is its minimum vertex cover size (`{{2,3,4}}` or `{{2,3,5}}`? Size `3` vs `{{1,3,4}}` -> wait `{{2, 3, 4}}` covers `(1,2),(2,3),(3,4),(4,5),(3,6)`! Wait does size 2 exist? No, edges `(1,2)` and `(4,5)` and `(3,6)` are 3 disjoint edges!). Minimum size?", 3, 10),
        ],
    )


SKILLS = {
    "activity_selection": activity_selection,
    "algorithm_specification": algorithm_specification,
    "amortized_analysis": amortized_analysis,
    "comparison_sort_lower_bound": comparison_sort_lower_bound,
    "counting_sort": counting_sort,
    "dp_principles": dp_principles,
    "fractional_knapsack": fractional_knapsack,
    "greedy_choice_property": greedy_choice_property,
    "linear_time_selection": linear_time_selection,
    "longest_common_subsequence": longest_common_subsequence,
    "loop_invariants": loop_invariants,
    "m_way_search_trees": m_way_search_trees,
    "maximum_subarray": maximum_subarray,
    "primality_testing": primality_testing,
    "radix_sort": radix_sort,
    "recurrence_from_code": recurrence_from_code,
    "strassen_matrix_multiplication": strassen_matrix_multiplication,
    "subset_sum_recursive": subset_sum_recursive,
    "vertex_cover": vertex_cover,
}
