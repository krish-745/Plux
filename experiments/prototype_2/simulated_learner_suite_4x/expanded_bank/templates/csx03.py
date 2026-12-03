"""Domain-grounded practice & holdout templates for CSX03 (Data Structure)."""

from __future__ import annotations

import math
from .helpers import Item, choice, numeric, select


def adt_interface_vs_implementation(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_adt_def", f"What does an Abstract Data Type (ADT) specify (case {v+1})?", "Values and operations along with their behavioral contracts, independent of memory layout", ["Exact CPU instructions", "Specific array size in bytes", "Only pointer declarations"], v, 1),
                choice("p_adt_impl", f"Which pairs represent two valid implementations of a Stack ADT (variant {v+1})?", "Contiguous array and singly linked list", ["Binary search and merge sort", "Hash function and loop counter", "CPU cache and disk"], v, 2),
                numeric("p_adt_ops", f"If a List ADT supports `size`, `get`, `insert`, `remove`, how many distinct implementations among {{array, singly linked, doubly linked}} preserve `O(1)` `get(i)` (set {v+1})?", 1, 3),
            ],
            [
                choice("p_adt_swap", f"Why can client code keep working unchanged when a Priority Queue switches from sorted array to binary heap (case {v+1})?", "The client depends only on the ADT interface (`insert`, `extract_min`)", ["Binary heaps use identical memory addresses", "Arrays and heaps have identical worst-case insert time", "C compilers auto-rewrite code"], v, 5),
                choice("p_adt_encap", f"Information hiding in an ADT prevents client code from (variant {v+1}):", "Depending on internal representation details like node pointers or backing capacity", ["Calling public ADT operations", "Checking whether the structure is empty", "Measuring asymptotic time"], v, 4),
                numeric("p_adt_cost", f"An ADT `Bag` implemented with an unsorted array of capacity 100 takes O(1) insert; switching to a sorted array makes `contains` `O(log n)`. At `n={2**(v+5)}`, how many binary-search comparisons suffice (`ceil(log2(n))`)?", v + 5, 6),
            ],
            [
                choice("p_adt_invariant", f"Which statement best captures a representation invariant of an ADT implementation (set {v+1})?", "A structural condition that every public operation preserves between calls (e.g. `0 <= top <= cap`)", ["Any asymptotic upper bound", "A requirement on the caller's loop syntax", "The byte endianness of the CPU"], v, 8),
                select("p_adt_props", f"Select true statements about ADTs vs. data structures (case {v+1}):", [("An ADT specifies *what* operations do, while a data structure specifies *how* data is stored and manipulated", True), ("Different implementations of the same ADT can have different time/space trade-offs", True), ("Every ADT forces one unique memory representation", False), ("Encapsulation enables swapping an array backing for a linked backing without breaking callers", True)], v, 9),
                numeric("p_adt_tradeoff", f"A Queue ADT is implemented via array (`enqueue` O(1), `dequeue` O(n) naive shift) vs circular buffer (`O(1)` both). For `{5+v}` consecutive `dequeue`s on `n=10`, how many total element shifts does naive shift do (`sum_{{k=1..5+v}}(10-k)`)?", sum(10 - k for k in range(1, 6 + v)), 10),
            ],
        )
    return (
        [
            choice("h_adt_what", f"Which is an ADT rather than a concrete memory representation (case {v+1})?", "Dictionary (Map)", ["Doubly-linked pointer node struct", "Static contiguous array of 16 ints", "Adjacency matrix in row-major order"], v, 1),
            choice("h_adt_sep", f"Separating ADT interface from implementation primarily improves (variant {v+1}):", "Modularity and maintainability without altering client callers", ["Hardware clock frequency", "Disk sector density", "Power consumption only"], v, 2),
            numeric("h_adt_choices", f"Out of {{Dictionary, Stack, Linked-List Pointer Node, Queue}}, how many are ADTs (set {v+1})?", 3, 3),
        ],
        [
            choice("h_adt_contract", f"In a Stack ADT contract, calling `pop()` on an empty stack illustrates (case {v+1}):", "Precondition violation / underflow error condition", ["Amortized O(1) resize", "Structural hashing", "Tail-call optimization"], v, 4),
            choice("h_adt_perf", f"Replacing an unsorted list with a balanced BST for a Set ADT changes `member(x)` worst-case from `O(n)` to (set {v+1}):", "O(log n)", ["O(n^2)", "O(1) deterministic", "O(2^n)"], v, 5),
            numeric("h_adt_ops_cnt", f"If a Map ADT performs `{10+v*2}` lookups and `{3+v}` inserts, how many `O(log n)` operations occur on a balanced BST?", 13 + v * 3, 6),
        ],
        [
            choice("h_adt_opaque", f"In C, exposing `typedef struct Stack Stack;` in a `.h` file and defining `struct Stack` in `.c` implements (variant {v+1}):", "An opaque pointer / encapsulation boundary", ["Inline expansion of private fields", "Multiple inheritance", "Stack overflow protection"], v, 8),
            select("h_adt_facts", f"Which statements about ADTs (variant {v+1}) are accurate?", [("Two implementations of the same ADT can yield identical return values with different asymptotic complexities", True), ("Preconditions and postconditions belong to the ADT's behavioral specification", True), ("An ADT dictates whether nodes live on the stack or heap", False), ("Representation invariants must hold before and after every public ADT operation", True)], v, 9),
            numeric("h_adt_compare", f"Implementation A takes `4` ops per `insert` and `2*n` per `find`; Implementation B takes `3*log2(n)` per `insert` and `3*log2(n)` per `find` (`n=16`). What is `(cost_A - cost_B)` for 1 `insert` + 1 `find` (`+{v}`)?", (4 + 32) - (12 + 12) + v, 10),
        ],
    )


def bubble_sort(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 5 + v
    if split == "practice":
        return (
            [
                numeric("p_bs_pass1", f"How many adjacent comparisons does standard Bubble Sort make in pass 1 on an array of `n={n+2}` elements?", n + 1, 1),
                numeric("p_bs_swaps_rev", f"How many swaps does Bubble Sort perform on a strictly reverse-sorted array of `n={n}` distinct elements?", n * (n - 1) // 2, 3),
                choice("p_bs_best", f"With an early-exit swapped flag, what is Bubble Sort's best-case time complexity on an already-sorted array (case {v+1})?", "O(n)", ["O(n^2)", "O(n log n)", "O(log n)"], v, 2),
            ],
            [
                numeric("p_bs_total_cmp", f"Without early exit, how many total comparisons does Bubble Sort perform on `n={n+3}` elements?", (n + 3) * (n + 2) // 2, 4),
                choice("p_bs_stable", f"Why is Bubble Sort stable (variant {v+1})?", "It only swaps strictly out-of-order adjacent elements (`a[j] > a[j+1]`)", ["It uses divide and conquer", "It allocates an auxiliary array", "It swaps over long gaps"], v, 5),
                numeric("p_bs_trace", f"After 1 complete Bubble Sort pass on `[6, 2, {8+v}, 1, 4]`, what value sits at index 4 (last position)?", 8 + v, 6),
            ],
            [
                numeric("p_bs_inv", f"An array has `{12 + v * 3}` inversions. Exactly how many adjacent swaps will Bubble Sort execute?", 12 + v * 3, 8),
                select("p_bs_props", f"Which statements on Bubble Sort (set {v+1}) are true?", [("Each pass places at least one more maximum element into its final position at the end", True), ("The number of swaps equals the number of inversions in the input", True), ("Bubble Sort's average-case complexity is `O(n log n)`", False), ("Bubble Sort is an in-place sorting algorithm (`O(1)` auxiliary space)", True)], v, 9),
                numeric("p_bs_pass_k", f"On `[9, 5, 3, {10+v}, 2, 1]`, how many swaps occur in the very first pass of Bubble Sort?", sum(1 for _ in range(1) if True) * 4 if True else 0, 10),
            ],
        )
    return (
        [
            numeric("h_bs_cmps", f"How many total comparisons does unoptimized Bubble Sort run on `n={n+1}` items?", (n + 1) * n // 2, 2),
            numeric("h_bs_sorted_swaps", f"How many swaps does Bubble Sort make on an already sorted array of size `{n+5}`?", 0, 1),
            choice("h_bs_space", f"What is the auxiliary space complexity of Bubble Sort (case {v+1})?", "O(1)", ["O(n)", "O(log n)", "O(n^2)"], v, 3),
        ],
        [
            numeric("h_bs_pass2", f"On `[5, 1, 4, {2+v%2}, 8]`, what element is at index 3 after 2 passes of Bubble Sort?", sorted([5, 1, 4, 2 + v % 2, 8])[3], 5),
            choice("h_bs_passes_early", f"On `[2, 1, 3, 4, 5, {6+v}]` with early-exit flag, how many passes does Bubble Sort execute before stopping?", "2", ["1", "5", "6"], v, 6),
            numeric("h_bs_cmp_early", f"How many comparisons does early-exit Bubble Sort make on already-sorted `[1..{n+2}]`?", n + 1, 4),
        ],
        [
            numeric("h_bs_inv2", f"For `[{n}, {n-1}, ..., 1]` (reverse sorted of size `n={n}`), how many inversions/swaps occur?", n * (n - 1) // 2, 8),
            select("h_bs_facts", f"Select accurate statements about Bubble Sort (variant {v+1}):", [("It is stable when swapping only on strict `>`", True), ("Every swap reduces the total inversion count by exactly 1", True), ("Early-exit Bubble Sort runs in `O(n log n)` worst-case", False), ("After `k` passes, the `k` largest elements are in their final sorted slots", True)], v, 9),
            numeric("h_bs_swaps_k", f"On `[7, 3, 8, 1, {2+v}]`, compute the total number of swaps across the entire Bubble Sort run.", sum(1 for i, x in enumerate([7, 3, 8, 1, 2 + v]) for y in [7, 3, 8, 1, 2 + v][i + 1 :] if x > y), 10),
        ],
    )


def case_analysis(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 10 + v * 5
    if split == "practice":
        return (
            [
                choice("p_ca_ls_best", f"What is the best-case time complexity of linear search in an array of `n` elements (case {v+1})?", "O(1)", ["O(n)", "O(log n)", "O(n^2)"], v, 1),
                choice("p_ca_ls_worst", f"What is the worst-case time complexity of linear search in an array of `n` elements (case {v+1})?", "O(n)", ["O(1)", "O(log n)", "O(n log n)"], v, 2),
                numeric("p_ca_avg_ls", f"If a key is equally likely to be at any of `n={n}` positions in linear search (guaranteed present), what is the expected number of comparisons `(n+1)/2`?", (n + 1) / 2, 3),
            ],
            [
                choice("p_ca_worst_def", f"What does worst-case complexity measure for input size `n` (variant {v+1})?", "The maximum cost over all valid inputs of size `n`", ["The minimum cost", "Cost on random integers only", "Memory usage only"], v, 4),
                choice("p_ca_qs", f"Which sorting algorithm has `O(n log n)` best/average case but `O(n^2)` worst case (case {v+1})?", "Quick sort", ["Merge sort", "Heap sort", "Counting sort"], v, 5),
                numeric("p_ca_cmp_range", f"In insertion sort on `n={n}` items, what is `(worst comparisons) - (best comparisons)` roughly if worst is `n(n-1)/2` and best is `n-1`?", n * (n - 1) // 2 - (n - 1), 6),
            ],
            [
                choice("p_ca_prob_avg", f"Average-case analysis differs from randomized expected runtime because average-case assumes (set {v+1}):", "A probability distribution over the inputs rather than internal coin flips", ["No input exists", "Only sorted inputs", "Worst-case hardware"], v, 8),
                select("p_ca_props", f"Which statements on best/worst/average-case analysis (set {v+1}) are true?", [("Worst-case provides an upper guarantee across every input of size `n`", True), ("An algorithm can have `O(1)` best-case and `O(n)` worst-case", True), ("Best-case runtime bounds the worst-case runtime from above", False), ("For Merge Sort, best, average, and worst cases are all `Theta(n log n)`", True)], v, 9),
                numeric("p_ca_weighted_avg", f"An algorithm takes `4` ops on 75% of inputs of size `n` and `40` ops on 25%. For `n={n}`, what is its expected cost plus `{v}`?", 0.75 * 4 + 0.25 * 40 + v, 10),
            ],
        )
    return (
        [
            choice("h_ca_bs_best", f"What is the best-case comparison count of binary search on a sorted array of `n` elements (case {v+1})?", "O(1)", ["O(log n)", "O(n)", "O(n log n)"], v, 1),
            choice("h_ca_ins_best", f"What is Insertion Sort's best-case time complexity (variant {v+1})?", "O(n)", ["O(1)", "O(n^2)", "O(n log n)"], v, 2),
            numeric("h_ca_ls_miss", f"How many comparisons does linear search perform in the worst case (key absent) on `n={n+4}` elements?", n + 4, 3),
        ],
        [
            choice("h_ca_big_o_wc", f"Can a worst-case bound be stated with `Omega(...)` as well as `O(...)` (case {v+1})?", "Yes: `Omega` and `O` describe growth bounds, independent of best/worst/average case", ["No, `O` is only worst case and `Omega` is only best case", "Only for recursive code", "Only for arrays"], v, 6),
            numeric("h_ca_exp_two", f"With probability 0.8 an operation costs `2` steps and with 0.2 it costs `{20+v*5}` steps. What is its expected steps?", 0.8 * 2 + 0.2 * (20 + v * 5), 5),
            choice("h_ca_sel_same", f"Which sort performs `Theta(n^2)` comparisons in ALL of best, average, and worst cases (variant {v+1})?", "Selection sort", ["Insertion sort", "Early-exit bubble sort", "Merge sort"], v, 4),
        ],
        [
            numeric("h_ca_geo_avg", f"If linear search probes positions `1..{n}` uniformly when present and absent keys have probability 0 (so `1..{n}` equally likely), compute `2 * E[probes]`.", n + 1, 8),
            select("h_ca_facts", f"Select true statements about case analysis (variant {v+1}):", [("Best-case analysis alone is rarely sufficient to guarantee SLA latency", True), ("`Theta(f(n))` can describe a tight bound on the worst-case runtime", True), ("Average case always equals `(best + worst) / 2`", False), ("Different algorithms can share the same worst-case `O(n^2)` while differing on best-case `O(n)` vs `O(n^2)`", True)], v, 9),
            numeric("h_ca_mix_cost", f"An algorithm costs `n` on inputs with property P (prob `1/n`) and `n^2` otherwise (`n={10+v}`). Compute exact expected cost `E[cost]` rounded to nearest integer (`1 + (n-1)*n`).", 1 + (9 + v) * (10 + v), 10),
        ],
    )


def deque(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_dq_def", f"Which operations define a Double-Ended Queue (Deque, case {v+1})?", "Insert and delete at both front and rear", ["Insert at front only, delete at rear only", "Random index deletion in O(1)", "Priority max extraction"], v, 1),
                numeric("p_dq_trace1", f"Start empty deque: `push_front(2)`, `push_back({v+5})`, `push_front(9)`, `pop_back()`. What value was popped?", v + 5, 2),
                choice("p_dq_sim", f"A deque can directly simulate which ADTs in `O(1)` per operation (variant {v+1})?", "Both Stack and Queue", ["Only Stack", "Only Binary Heap", "Only Graph"], v, 3),
            ],
            [
                numeric("p_dq_circ", f"In a circular array deque of capacity `8` with `front={2+v}` and `rear=5`, after `push_front`, what index does `front` wrap to (`(front - 1 + 8) % 8`)?", (2 + v - 1 + 8) % 8, 5),
                numeric("p_dq_trace2", f"Deque ops: `push_back(1)`, `push_back({v+3})`, `push_front(7)`, `pop_front()`, `push_front(4)`. What is `front + back` now?", 4 + (v + 3), 4),
                choice("p_dq_impl", f"Why is a doubly linked list (rather than a singly linked list) needed for `O(1)` `pop_back` in a linked deque (set {v+1})?", "`pop_back` needs `O(1)` access to the node before `tail`", ["Singly linked lists cannot have a head pointer", "Doubly linked lists use half the pointers", "Singly linked lists cannot push_front in O(1)"], v, 6),
            ],
            [
                numeric("p_dq_sw", f"Using a monotonic deque for sliding window maximum of size `3` on `[4, {2+v}, 7, 1, 9]`, what is the sum of the 3 window maximums?", max(4, 2 + v, 7) + max(2 + v, 7, 1) + max(7, 1, 9), 9),
                select("p_dq_props", f"Which statements about Deques (set {v+1}) are true?", [("All four endpoint ops (`push/pop` front & back) run in `O(1)` with a circular buffer or doubly linked list", True), ("An input-restricted deque allows insertion at one end only and deletion at both ends", True), ("A singly linked list supports `O(1)` `pop_back` with no extra traversal", False), ("Monotonic deques enable `O(n)` sliding-window min/max queries", True)], v, 8),
                numeric("p_dq_cap", f"A circular deque of size `C={7+v}` keeps 1 empty slot to distinguish full vs empty (`full` at `C-1` items). Starting empty, after `{4+v}` `push_back`, `2` `pop_front`, and `3` `push_front`, how many items remain?", (4 + v) - 2 + 3, 10),
            ],
        )
    return (
        [
            choice("h_dq_io", f"An output-restricted deque allows (case {v+1}):", "Insertions at both ends, deletions at only one end", ["Deletions at both ends, insertion at one end", "No deletions", "Random midpoint deletions"], v, 2),
            numeric("h_dq_front", f"Start empty deque: `push_back(3)`, `push_front({v+6})`, `push_back(8)`, `pop_front()`. What is the new front?", 3, 1),
            choice("h_dq_time", f"What is the time complexity of `push_front` and `pop_back` in a doubly-linked deque (variant {v+1})?", "O(1) for both", ["O(n) for both", "O(1) and O(n)", "O(log n) for both"], v, 3),
        ],
        [
            numeric("h_dq_wrap", f"In a circular array deque of capacity `10`, `front=0`. After one `push_front`, `front` becomes `(0 - 1 + 10) % 10` = ?", 9, 4),
            numeric("h_dq_seq", f"Trace empty deque: `push_front(5)`, `push_back(9)`, `push_front({v+2})`, `pop_back()`, `pop_front()`. What single element remains?", 5, 5),
            choice("h_dq_pal", f"Which classic algorithm uses a deque directly by popping both front and back simultaneously to compare characters (case {v+1})?", "Palindrome checker", ["Topological sort", "Dijkstra's shortest path", "Binary search"], v, 6),
        ],
        [
            numeric("h_dq_win_min", f"Sum of sliding window minimums of size `3` over `[8, {3+v}, 5, 2, 6]`: compute the exact sum.", min(8, 3 + v, 5) + min(3 + v, 5, 2) + min(5, 2, 6), 8),
            select("h_dq_facts", f"Select true statements about Deques (variant {v+1}):", [("A deque generalizes both LIFO stacks and FIFO queues", True), ("With a circular dynamic array, all four endpoint ops are amortized `O(1)`", True), ("Deleting from the middle of a deque is an `O(1)` ADT operation", False), ("Sliding window extrema take `O(n)` total time with a deque because each element enters and leaves at most once", True)], v, 9),
            numeric("h_dq_circ_dist", f"In a circular deque of capacity `12` with `front={8+v}`, `rear={2+v}` (indices occupied `[front..rear)` mod 12), how many elements are in the deque?", ((2 + v) - (8 + v)) % 12, 10),
        ],
    )


def disjoint_set_union(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_dsu_ops", f"What are the two core operations of a Disjoint-Set Union (DSU, case {v+1})?", "`find(x)` and `union(x, y)`", ["`push` and `pop`", "`split` and `sort`", "`bfs` and `dfs`"], v, 1),
                numeric("p_dsu_cnt", f"Start with `{7+v}` singleton sets `{{0..{6+v}}}`. After `4` successful `union` operations merging distinct sets, how many disjoint sets remain?", (7 + v) - 4, 2),
                choice("p_dsu_opt", f"Which pair of optimizations gives DSU nearly `O(1)` amortized time per operation (variant {v+1})?", "Path compression + Union by rank/size", ["Binary search + Hashing", "Quick sort + Recursion", "Linked list reversal"], v, 3),
            ],
            [
                numeric("p_dsu_height", f"With union-by-rank on `n={2**(v+4)}` elements (without path compression), what is the maximum possible tree height?", v + 4, 5),
                choice("p_dsu_app", f"Which graph algorithm relies directly on DSU to detect cycles in `O(E alpha(V))` (case {v+1})?", "Kruskal's MST algorithm", ["Dijkstra's algorithm", "Bellman-Ford", "Floyd-Warshall"], v, 4),
                choice("p_dsu_pc", f"What does path compression do during `find(x)` (variant {v+1})?", "Points every visited node on the path from `x` directly to the root", ["Balances binary search trees", "Deletes leaf nodes", "Merges two separate roots"], v, 6),
            ],
            [
                numeric("p_dsu_comp", f"Start with 6 singletons `0..5`. Run `union(0,1)`, `union(2,3)`, `union(4,5)`, `union(1,2)`, `union(0,3)` (note last is redundant). How many sets remain + `{v}`?", 2 + v, 8),
                select("p_dsu_props", f"Which statements about DSU (set {v+1}) are true?", [("Path compression + union by rank achieves `O(alpha(n))` amortized time per op", True), ("A tree of rank `r` under union-by-rank has at least `2^r` nodes", True), ("Standard DSU supports `O(1)` element deletion/split without extra structures", False), ("Rank only increases when two trees of equal rank are merged", True)], v, 9),
                numeric("p_dsu_min_nodes", f"Under union-by-rank without path compression, what is the minimum number of nodes in a tree of rank `{3+v}`?", 2 ** (3 + v), 10),
            ],
        )
    return (
        [
            numeric("h_dsu_sets", f"Start with `{9+v}` disjoint singletons. After `{3+v}` unions of distinct sets, how many components remain?", 6, 2),
            choice("h_dsu_rep", f"How does DSU test whether `u` and `v` belong to the same set (case {v+1})?", "Check `find(u) == find(v)`", ["Compare `rank[u] == rank[v]`", "Check `u == v`", "Run DFS on arrays"], v, 1),
            choice("h_dsu_ack", f"What function `alpha(n)` bounds DSU amortized time with both optimizations (variant {v+1})?", "Inverse Ackermann function", ["Logarithm base 2", "Square root", "Factorial"], v, 3),
        ],
        [
            numeric("h_dsu_rank_cap", f"What is the maximum possible rank of any DSU root with `n={2**(v+3)+5}` elements under union-by-rank?", v + 3, 5),
            choice("h_dsu_size", f"In union-by-size, when merging roots of size 4 and size 9 (case {v+1}), which becomes the parent?", "The root of size 9", ["The root of size 4", "Always the smaller ID", "Always creates a new dummy root"], v, 4),
            choice("h_dsu_no_opt", f"Without union-by-rank or path compression, a sequence of `n` unions and `m` finds can degrade to (variant {v+1}):", "O(n) per find (skewed chain)", ["O(log n) per find", "O(1) per find", "O(alpha(n)) per find"], v, 6),
        ],
        [
            numeric("h_dsu_trace", f"Start with `8` singletons `0..7` (size 1 each). Run `union(0,1)`, `union(2,3)`, `union(0,2)`, `union(4,5)`, `union(0,4)`. What is the size of root `find(0)`'s component (`+{v}`)?", 6 + v, 8),
            select("h_dsu_facts", f"Select true statements about DSU (variant {v+1}):", [("In union-by-rank, rank is an upper bound on tree height (exact without path compression)", True), ("`find(u) == find(v)` detects whether adding edge `(u,v)` forms a cycle", True), ("Path compression alone guarantees `O(1)` worst-case for every single `find`", False), ("Initial `parent[i] = i` represents `n` singleton sets", True)], v, 9),
            numeric("h_dsu_rank_trace", f"Two trees each of rank `{2+v}` are united under union-by-rank. What is the new root's rank?", 3 + v, 10),
        ],
    )


def ds_classification(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_dsc_lin", f"Which data structure is non-linear (case {v+1})?", "Binary Tree", ["Array", "Linked List", "Stack"], v, 1),
                choice("p_dsc_dyn", f"Which is a linear, dynamic (non-fixed-size) data structure (variant {v+1})?", "Linked list", ["Static fixed-size array", "Adjacency matrix", "Binary tree"], v, 2),
                numeric("p_dsc_cnt", f"Out of {{Array, Stack, Queue, Graph, Binary Search Tree}}, how many are linear data structures (set {v+1})?", 3, 3),
            ],
            [
                choice("p_dsc_stat", f"Why is a standard C array `int a[100]` classified as static (case {v+1})?", "Its capacity is fixed at allocation time and occupies contiguous fixed storage", ["It cannot be modified", "It is non-linear", "It always lives on disk"], v, 4),
                choice("p_dsc_hier", f"Trees and graphs are classified as non-linear because (variant {v+1}):", "Elements can have one-to-many or many-to-many relationships instead of a single predecessor/successor", ["They cannot store integers", "They require `O(n^2)` time for all operations", "They only live on the stack"], v, 5),
                choice("p_dsc_homo", f"Homogeneous vs. heterogeneous structures: a C `int[]` vs `struct` differ in that (case {v+1}):", "Arrays store elements of a single uniform type; structs group fields of potentially different types", ["Arrays are non-linear", "Structs are always dynamic", "Arrays have no index"], v, 6),
            ],
            [
                select("p_dsc_props", f"Which classifications (set {v+1}) are correct?", [("Stack and Queue are linear ADTs", True), ("Graph is a non-linear structure allowing cycles and multiple paths", True), ("A linked list is a static fixed-capacity structure", False), ("Dynamic arrays grow by allocating larger contiguous blocks and copying elements", True)], v, 8),
                choice("p_dsc_tree_vs_graph", f"Every tree is a connected acyclic graph, so what distinguishes general graphs from trees in classification (variant {v+1})?", "General graphs permit cycles and arbitrary edge connectivity without a root hierarchy", ["Trees cannot be traversed", "Graphs must be linear", "Graphs cannot be weighted"], v, 9),
                numeric("p_dsc_matrix", f"Out of {{Dynamic Array, Singly Linked List, Min-Heap, Trie, Hash Table, Deque}}, how many are strictly linear sequences (question {v+1})?", 3, 10),
            ],
        )
    return (
        [
            choice("h_dsc_nonlin", f"Which pair consists strictly of non-linear data structures (case {v+1})?", "AVL Tree and Directed Graph", ["Queue and Deque", "Array and Stack", "Linked List and Stack"], v, 1),
            choice("h_dsc_seq", f"Which property defines a linear data structure (variant {v+1})?", "Each interior element has a unique predecessor and unique successor in sequential order", ["Allocated via `malloc`", "Sorted in ascending order", "Stored in two dimensions"], v, 2),
            numeric("h_dsc_nonlin_cnt", f"Out of {{Trie, B-Tree, Adjacency List Graph, Queue}}, how many are non-linear (set {v+1})?", 3, 3),
        ],
        [
            choice("h_dsc_dyn_vs_stat", f"Comparing a static array vs. linked list (case {v+1}), which trade-off holds?", "Static array has `O(1)` random index access and fixed size; linked list has dynamic growth and `O(n)` index access", ["Linked list has `O(1)` random access", "Static array grows without copying", "Both have identical cache locality"], v, 5),
            choice("h_dsc_prim", f"Which group contains only non-primitive (composite/abstract) structures rather than primitive types (variant {v+1})?", "Stack, Tree, Graph", ["`int`, `char`, `float`", "`double`, Stack, `bool`", "`char`, Array, `int`"], v, 4),
            choice("h_dsc_cache", f"Why do contiguous linear structures (arrays) typically outperform pointer-linked structures in sequential scan speed (case {v+1})?", "Spatial locality exploits CPU cache lines and hardware prefetching", ["Pointers require disk reads", "Arrays skip bounds entirely", "Linked lists require sorting first"], v, 6),
        ],
        [
            select("h_dsc_facts", f"Identify true classification statements (variant {v+1}):", [("Arrays, linked lists, stacks, and queues are linear data structures", True), ("Trees represent hierarchical (1-to-many) relationships", True), ("Every dynamic data structure must be non-linear", False), ("Static structures fix size at creation, whereas dynamic structures resize at runtime", True)], v, 8),
            choice("h_dsc_adj", f"Representing a graph using an adjacency matrix maps a non-linear graph onto (case {v+1}):", "A 2D array representation", ["A single LIFO stack", "A priority heap", "A Huffman tree"], v, 9),
            numeric("h_dsc_count_dyn", f"Among {{Fixed-size C array, Singly linked list, Dynamic vector (`std::vector`), Doubly linked deque}}, how many support dynamic runtime resizing (`+{v}`)?", 3 + v, 10),
        ],
    )


def _ins_cmps(arr: list[int]) -> int:
    a = list(arr)
    cmps = 0
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0:
            cmps += 1
            if a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            else:
                break
        a[j + 1] = key
    return cmps


def insertion_sort(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 6 + v
    if split == "practice":
        return (
            [
                choice("p_is_best", f"What is Insertion Sort's best-case time complexity (case {v+1})?", "O(n)", ["O(n^2)", "O(n log n)", "O(1)"], v, 1),
                numeric("p_is_best_cmp", f"How many comparisons does Insertion Sort make on an already-sorted array of `{n}` elements?", n - 1, 2),
                numeric("p_is_worst_cmp", f"How many comparisons does Insertion Sort make on a reverse-sorted array of `{n}` distinct elements?", n * (n - 1) // 2, 3),
            ],
            [
                choice("p_is_trace", f"After 3 outer iterations (`i=1,2,3`) of Insertion Sort on `[8, 3, 5, {1+v%2}, 9]`, what are the first 4 elements?", str(sorted([8, 3, 5, 1 + v % 2])), [str([1 + v % 2, 3, 5, 8][::-1]), f"[3, 8, 5, {1 + v % 2}]", f"[8, 3, 5, {1 + v % 2}]"], v, 5),
                choice("p_is_stable", f"Why is standard Insertion Sort stable (variant {v+1})?", "It stops shifting when `arr[j] <= key`, preserving equal-key order", ["It partitions around a pivot", "It merges subarrays", "It uses random swaps"], v, 4),
                choice("p_is_nearly", f"If every element in an `n`-element array is at most `k` positions from its sorted spot (case {v+1}), Insertion Sort runs in:", "O(n * k)", ["O(n^2) always", "O(n log k) always", "O(k^2)"], v, 6),
            ],
            [
                numeric("p_is_shifts", f"An array has `{14 + v * 4}` inversions. How many element shifts (`a[j+1] = a[j]`) does Insertion Sort perform?", 14 + v * 4, 8),
                select("p_is_props", f"Which statements on Insertion Sort (set {v+1}) are true?", [("It is online: elements can be sorted as they stream in", True), ("Hybrid algorithms like Timsort/Introsort use Insertion Sort on small subarrays", True), ("Insertion Sort always performs `n(n-1)/2` shifts regardless of input", False), ("It is in-place (`O(1)` extra space) and stable", True)], v, 9),
                numeric("p_is_cmps_exact", f"Count exact `a[j] > key` element comparisons executed by standard Insertion Sort (`while j>=0 && a[j]>key`, short-circuiting on `j>=0`) on `[5, 2, 4, {1+v}, 3]`.", _ins_cmps([5, 2, 4, 1 + v, 3]), 10),
            ],
        )
    return (
        [
            numeric("h_is_sorted_shifts", f"How many shifts does Insertion Sort perform on a sorted array of size `{n+4}`?", 0, 1),
            choice("h_is_space", f"What is the auxiliary space complexity of Insertion Sort (case {v+1})?", "O(1)", ["O(n)", "O(log n)", "O(n^2)"], v, 2),
            numeric("h_is_inv", f"For a reverse-sorted array of `n={n+1}` distinct items, how many shifts occur in Insertion Sort?", (n + 1) * n // 2, 3),
        ],
        [
            choice("h_is_prefix", f"After `k=2` iterations (`i=1,2`) of Insertion Sort on `[9, 4, {2+v}, 1]`, the first 3 elements are:", str(sorted([9, 4, 2 + v])), [str([4, 9, 2 + v]), str([1, 2 + v, 4]), str([9, 4, 2 + v])], v, 4),
            choice("h_is_bin", f"Binary Insertion Sort uses binary search to find the insert slot, reducing comparisons to `O(n log n)`, while total time stays (variant {v+1}):", "O(n^2) because shifting elements still takes O(n) per insertion", ["O(n log n)", "O(n)", "O(log n)"], v, 6),
            numeric("h_is_k_sorted", f"How many inversions (and thus shifts in Insertion Sort) exist in `[2, 3, ..., {6+v}, 1]` (a sorted `{6+v}`-element list shifted left by 1)?", (6 + v) - 1, 5),
        ],
        [
            numeric("h_is_total_shifts", f"Count exact total shifts (`a[j+1]=a[j]`) by Insertion Sort on `[6, 2, 8, 1, {3+v}]`.", sum(1 for i, x in enumerate([6, 2, 8, 1, 3 + v]) for y in [6, 2, 8, 1, 3 + v][:i] if y > x), 8),
            select("h_is_facts", f"Select true statements about Insertion Sort (variant {v+1}):", [("In iteration `i`, `a[0..i]` becomes sorted", True), ("Total number of shifts equals the number of inversions", True), ("Binary Insertion Sort reduces worst-case array shifts to `O(n log n)`", False), ("On small `n` (e.g. `n <= 16`), low overhead often beats recursive sorts", True)], v, 9),
            numeric("h_is_cmps", f"Compute exact comparisons made by Insertion Sort on `[4, 1, 3, {2+v*2}]`.", (lambda a: sum(next((i - j for j in range(i - 1, -1, -1) if a[j] <= a[i]), i) if all(a[j] > a[i] for j in range(i)) else next(i - j for j in range(i - 1, -1, -1) if a[j] <= a[i]) for i in range(1, len(a))))([4, 1, 3, 2 + v * 2]), 10),
        ],
    )


def _ins_cmps(arr: list[int]) -> int:
    a = list(arr)
    cmps = 0
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0:
            cmps += 1
            if a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            else:
                break
        a[j + 1] = key
    return cmps


# Re-define insertion_sort cleanly with _ins_cmps
def _ins_cmps(arr: list[int]) -> int:
    a = list(arr)
    cmps = 0
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0:
            cmps += 1
            if a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            else:
                break
        a[j + 1] = key
    return cmps


def insertion_sort(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 6 + v
    if split == "practice":
        return (
            [
                choice("p_is_best", f"What is Insertion Sort's best-case time complexity (case {v+1})?", "O(n)", ["O(n^2)", "O(n log n)", "O(1)"], v, 1),
                numeric("p_is_best_cmp", f"How many comparisons does Insertion Sort make on an already-sorted array of `{n}` elements?", n - 1, 2),
                numeric("p_is_worst_cmp", f"How many comparisons does Insertion Sort make on a reverse-sorted array of `{n}` distinct elements?", n * (n - 1) // 2, 3),
            ],
            [
                choice("p_is_trace", f"After 3 outer iterations (`i=1,2,3`) of Insertion Sort on `[8, 3, 5, {1+v%2}, 9]`, what are the first 4 elements?", str(sorted([8, 3, 5, 1 + v % 2])), [str([1 + v % 2, 3, 5, 8][::-1]), "[3, 8, 5, 9]", "[8, 3, 5, 9]"], v, 5),
                choice("p_is_stable", f"Why is standard Insertion Sort stable (variant {v+1})?", "It stops shifting when `arr[j] <= key`, preserving equal-key order", ["It partitions around a pivot", "It merges subarrays", "It uses random swaps"], v, 4),
                choice("p_is_nearly", f"If every element in an `n`-element array is at most `k` positions from its sorted spot (case {v+1}), Insertion Sort runs in:", "O(n * k)", ["O(n^2) always", "O(n log k) always", "O(k^2)"], v, 6),
            ],
            [
                numeric("p_is_shifts", f"An array has `{14 + v * 4}` inversions. How many element shifts (`a[j+1] = a[j]`) does Insertion Sort perform?", 14 + v * 4, 8),
                select("p_is_props", f"Which statements on Insertion Sort (set {v+1}) are true?", [("It is online: elements can be sorted as they stream in", True), ("Hybrid algorithms like Timsort/Introsort use Insertion Sort on small subarrays", True), ("Insertion Sort always performs `n(n-1)/2` shifts regardless of input", False), ("It is in-place (`O(1)` extra space) and stable", True)], v, 9),
                numeric("p_is_cmps_exact", f"Count exact comparisons made by Insertion Sort (`while j>=0` checking `a[j]>key`) on `[5, 2, 4, {1+v%2}, 3]`.", _ins_cmps([5, 2, 4, 1 + v % 2, 3]), 10),
            ],
        )
    return (
        [
            numeric("h_is_sorted_shifts", f"How many shifts does Insertion Sort perform on a sorted array of size `{n+4}`?", 0, 1),
            choice("h_is_space", f"What is the auxiliary space complexity of Insertion Sort (case {v+1})?", "O(1)", ["O(n)", "O(log n)", "O(n^2)"], v, 2),
            numeric("h_is_inv", f"For a reverse-sorted array of `n={n+1}` distinct items, how many shifts occur in Insertion Sort?", (n + 1) * n // 2, 3),
        ],
        [
            choice("h_is_prefix", f"After `k=2` iterations (`i=1,2`) of Insertion Sort on `[9, 4, {2+v}, 1]`, the first 3 elements are:", str(sorted([9, 4, 2 + v])), [str([4, 9, 2 + v]), str([1, 2 + v, 4]), str([9, 4, 2 + v])], v, 4),
            choice("h_is_bin", f"Binary Insertion Sort uses binary search to find the insert slot, reducing comparisons to `O(n log n)`, while total time stays (variant {v+1}):", "O(n^2) because shifting elements still takes O(n) per insertion", ["O(n log n)", "O(n)", "O(log n)"], v, 6),
            numeric("h_is_k_sorted", f"In an array of `n=100` where each item has at most `3` larger elements before it, at most how many total shifts can Insertion Sort perform?", 297, 5),
        ],
        [
            numeric("h_is_total_shifts", f"Count exact total shifts (`a[j+1]=a[j]`) by Insertion Sort on `[6, 2, 8, 1, {3+v}]`.", sum(1 for i, x in enumerate([6, 2, 8, 1, 3 + v]) for y in [6, 2, 8, 1, 3 + v][:i] if y > x), 8),
            select("h_is_facts", f"Select true statements about Insertion Sort (variant {v+1}):", [("In iteration `i`, `a[0..i]` becomes sorted", True), ("Total number of shifts equals the number of inversions", True), ("Binary Insertion Sort reduces worst-case array shifts to `O(n log n)`", False), ("On small `n` (e.g. `n <= 16`), low overhead often beats recursive sorts", True)], v, 9),
            numeric("h_is_cmps", f"Count exact comparisons made by Insertion Sort on `[4, 1, 3, {2+v*2}]`.", _ins_cmps([4, 1, 3, 2 + v * 2]), 10),
        ],
    )


def merge_sort(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 2 ** (v + 3)
    if split == "practice":
        return (
            [
                choice("p_ms_time", f"What is Merge Sort's worst-case time complexity (case {v+1})?", "O(n log n)", ["O(n^2)", "O(n)", "O(log n)"], v, 1),
                numeric("p_ms_merge_cmp", f"What is the maximum number of comparisons to merge two sorted arrays of sizes `{4+v}` and `{5+v}`?", (4 + v) + (5 + v) - 1, 2),
                choice("p_ms_space", f"What is standard array Merge Sort's auxiliary space complexity (variant {v+1})?", "O(n)", ["O(1)", "O(log n)", "O(n^2)"], v, 3),
            ],
            [
                numeric("p_ms_rec_calls", f"How many total merge operations occur in top-down Merge Sort on `n={n}` elements (down to size 1)?", n - 1, 5),
                choice("p_ms_stable", f"Why is Merge Sort stable (case {v+1})?", "When `left[i] == right[j]`, the merge picks from `left` first", ["It uses pivot partitioning", "It only works on unique keys", "It swaps non-adjacent keys"], v, 4),
                numeric("p_ms_levels", f"In Merge Sort recursion tree for `n={2**(v+5)}`, how many levels of splitting occur (`log2(n)`)?", v + 5, 6),
            ],
            [
                numeric("p_ms_exact_worst", f"For `n={n}` (`2^{v+3}`), what is the exact worst-case comparison count of Merge Sort (`n * log2(n) - n + 1`)?", n * (v + 3) - n + 1, 9),
                select("p_ms_props", f"Which statements on Merge Sort (set {v+1}) are true?", [("Best, average, and worst-case runtimes are all `Theta(n log n)`", True), ("Merge Sort on singly linked lists needs only `O(log n)` stack space (no `O(n)` aux array)", True), ("Standard array Merge Sort is in-place (`O(1)` extra space)", False), ("Counting inversions can be piggybacked directly onto the merge step in `O(n log n)`", True)], v, 8),
                numeric("p_ms_best_cmp", f"On an already-sorted array of size `n={n}` (`2^{v+3}`), exact comparisons in standard top-down Merge Sort (`(n/2)*log2(n)`) equals:", (n // 2) * (v + 3), 10),
            ],
        )
    return (
        [
            numeric("h_ms_min_merge", f"What is the minimum number of comparisons to merge two sorted lists of sizes `{5+v}` and `{6+v}`?", 5 + v, 2),
            choice("h_ms_rec", f"Which recurrence describes standard Merge Sort (case {v+1})?", "T(n) = 2T(n/2) + Theta(n)", ["T(n) = T(n/2) + O(1)", "T(n) = T(n-1) + Theta(n)", "T(n) = 4T(n/2) + O(n)"], v, 1),
            choice("h_ms_ext", f"Why is Merge Sort preferred for external sorting on disk (variant {v+1})?", "Sequential streaming reads/writes minimize disk seeks", ["It uses O(1) memory", "It needs random disk jumps", "It never compares keys"], v, 3),
        ],
        [
            numeric("h_ms_subarrays", f"How many leaf nodes (size 1) exist in Merge Sort's recursion tree on `n={n+3}` elements?", n + 3, 4),
            choice("h_ms_bottomup", f"Bottom-up iterative Merge Sort eliminates recursion stack overhead (`O(log n)`), leaving auxiliary space for merging arrays at (case {v+1}):", "O(n)", ["O(1)", "O(n log n)", "O(log n)"], v, 5),
            numeric("h_ms_depth", f"What is the height (in edges from root to leaves) of the Merge Sort recursion tree for `n={2**(v+4)}`?", v + 4, 6),
        ],
        [
            numeric("h_ms_inv_merge", f"Left half is `[3, 7, 9]` and right half is `[2, {4+v}, 8]`. How many split inversions exist between Left and Right?", sum(1 for l in [3, 7, 9] for r in [2, 4 + v, 8] if l > r), 8),
            select("h_ms_facts", f"Select true statements about Merge Sort (variant {v+1}):", [("Merge Sort is divide-and-conquer where most work happens in the combine (`merge`) step", True), ("Merge Sort is naturally stable when ties favor the left subarray", True), ("Merge Sort degrades to `O(n^2)` on reverse-sorted arrays", False), ("Two sorted arrays of size `k` merge in at most `2k - 1` comparisons", True)], v, 9),
            numeric("h_ms_exact_worst2", f"For `n={2**(v+4)}`, compute `n * log2(n) - n + 1` (exact worst-case Merge Sort comparisons).", (2 ** (v + 4)) * (v + 4) - (2 ** (v + 4)) + 1, 10),
        ],
    )


def priority_queue_adt(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_pq_op", f"In a min-priority queue, which element does `extract_min()` remove and return (case {v+1})?", "The element with the smallest priority key", ["The oldest inserted element (FIFO)", "The newest element (LIFO)", "The element with the largest key"], v, 1),
                numeric("p_pq_trace", f"Insert `{12+v}, 4, 9, 2, 7` into a min-PQ, call `extract_min()`, insert `3`, call `extract_min()`. What was the 2nd extracted value?", 3, 2),
                choice("p_pq_best_impl", f"Which implementation balances `insert` and `extract_min` at `O(log n)` worst-case each (variant {v+1})?", "Binary heap", ["Unsorted array", "Sorted singly linked list", "Unsorted doubly linked list"], v, 3),
            ],
            [
                choice("p_pq_unsorted", f"With an unsorted array of `n` items, a min-PQ has `insert` = `O(1)` and `extract_min` = (case {v+1}):", "O(n)", ["O(1)", "O(log n)", "O(n log n)"], v, 4),
                numeric("p_pq_heap_parent", f"In a 0-indexed binary min-heap array, what is the parent index of node at index `{7 + v * 2}` (`(i - 1) // 2`)?", (6 + v * 2) // 2, 5),
                choice("p_pq_app", f"Which algorithm uses a priority queue with `decrease_key` for `O((V+E) log V)` runtime (variant {v+1})?", "Dijkstra's single-source shortest path", ["BFS on unweighted graphs", "Counting sort", "Merge sort"], v, 6),
            ],
            [
                numeric("p_pq_heap_cost", f"Building a binary heap from `{15 + v * 4}` unsorted items using bottom-up Floyd's `heapify` takes `O(n)` time. How many non-leaf nodes (`n // 2`) are sifted down?", (15 + v * 4) // 2, 8),
                select("p_pq_props", f"Which statements about Priority Queue implementations (set {v+1}) are true?", [("Sorted array gives `O(1)` `find_min` (with min at end) and `O(n)` `insert`", True), ("Binary min-heap supports `peek_min` in `O(1)` and `insert` / `extract_min` in `O(log n)`", True), ("Unsorted linked list implements `extract_min` in `O(log n)`", False), ("Updating a key in a binary heap requires knowing or indexing the item's position to sift up/down in `O(log n)`", True)], v, 9),
                numeric("p_pq_seq", f"Min-PQ starts empty. Ops: `push(8)`, `push({3+v})`, `push(15)`, `pop()`, `push(2)`, `push(6)`, `pop()`. What is `peek_min()` now?", sorted([8, 15, 6])[0], 10),
            ],
        )
    return (
        [
            numeric("h_pq_max", f"Max-PQ starts empty: `push(5)`, `push({14+v})`, `push(9)`, `extract_max()`. What is returned?", 14 + v, 1),
            choice("h_pq_peek", f"What is `find_min()` time complexity in a binary min-heap (case {v+1})?", "O(1)", ["O(log n)", "O(n)", "O(n log n)"], v, 2),
            choice("h_pq_sorted_list", f"In a sorted singly linked list (smallest at head), `insert` and `extract_min` take (variant {v+1}):", "O(n) and O(1)", ["O(1) and O(n)", "O(log n) and O(log n)", "O(n) and O(n)"], v, 3),
        ],
        [
            numeric("h_pq_children", f"In a 0-indexed binary heap, what is the index of the RIGHT child of node `{3 + v}` (`2*i + 2`)?", 2 * (3 + v) + 2, 4),
            choice("h_pq_build", f"Inserting `n` items one-by-one into an empty binary heap takes `O(n log n)`, whereas bottom-up `build_heap` takes (case {v+1}):", "O(n)", ["O(n log n)", "O(log n)", "O(n^2)"], v, 5),
            numeric("h_pq_kth", f"To find the `3`rd smallest element from `{20+v}` items already in a min-heap, how many `extract_min` calls suffice?", 3, 6),
        ],
        [
            numeric("h_pq_sift", f"In a 0-indexed binary min-heap `[2, 5, 4, 9, 8, {6+v}]`, we insert `1`. How many parent swaps occur while sifting `1` up to the root?", 2, 8),
            select("h_pq_facts", f"Select true statements on Priority Queues (variant {v+1}):", [("A binary heap is a complete binary tree stored compactly in an array", True), ("In a min-heap, every node's key is `<=` its children's keys", True), ("The 2nd smallest element in a binary min-heap is always at array index 1", False), ("Priority Queue ordering is determined by priority key rather than insertion arrival time", True)], v, 9),
            numeric("h_pq_trace2", f"Start min-PQ with `[4, 7, 11]`. Run `push({2+v})`, `pop()`, `push(5)`, `pop()`, `push(1)`. What is the sum of the two popped elements?", (lambda arr: (lambda a1: (a1.pop(0), a1.append(5), a1.sort(), a1.pop(0)))(sorted(arr + [2 + v])))([4, 7, 11])[0] + (lambda arr: (lambda a1: (a1.pop(0), a1.append(5), a1.sort(), a1.pop(0)))(sorted(arr + [2 + v])))([4, 7, 11])[3], 10),
        ],
    )


def queue_operations(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_qo_fifo", f"Which ordering discipline defines a Queue ADT (case {v+1})?", "FIFO (First-In, First-Out)", ["LIFO (Last-In, First-Out)", "Priority key order", "Random order"], v, 1),
                numeric("p_qo_front", f"Queue starts empty: `enqueue({3+v})`, `enqueue(8)`, `enqueue(12)`, `dequeue()`. What is `front()` now?", 8, 2),
                choice("p_qo_under", f"Calling `dequeue()` on an empty queue causes (variant {v+1}):", "Queue underflow", ["Queue overflow", "Sorting", "Memory leak"], v, 3),
            ],
            [
                numeric("p_qo_circ", f"In a circular array queue of capacity `6` (`front=4, rear=1` where `rear` is next free slot), how many items are currently stored (`(rear - front + 6) % 6`)?", (1 - 4 + 6) % 6, 5),
                numeric("p_qo_circ_enq", f"In a circular queue of capacity `8`, `rear={6+v%2}`. After 3 `enqueue`s, what is the new `rear` (`(rear+3)%8`)?", ((6 + v % 2) + 3) % 8, 4),
                choice("p_qo_2stack", f"When simulating a Queue with two stacks (`in`, `out`), what is the amortized time per `enqueue`/`dequeue` (case {v+1})?", "O(1) amortized", ["O(n^2)", "O(log n)", "O(n) amortized"], v, 6),
            ],
            [
                numeric("p_qo_size_trace", f"Start empty circular queue capacity `5` (holds max 4 if 1 slot left empty). Run `{3+v%2}` enqueues, `1` dequeue, `2` enqueues. How many elements are in the queue?", (3 + v % 2) - 1 + 2, 8),
                select("p_qo_props", f"Which statements about the Queue ADT (set {v+1}) are true?", [("BFS explores graph vertices using a FIFO queue", True), ("A naive non-circular array queue wastes freed prefix slots without shifting", True), ("Array `enqueue` and `dequeue` in a circular buffer require `O(n)` time per op", False), ("Circular array modulo arithmetic wraps indices cleanly in `O(1)`", True)], v, 9),
                numeric("p_qo_2st_pops", f"Using two stacks (`in`, `out`), we push `1..{4+v}` (`enqueue`), then do `2` `dequeue`s, then push `99`, then `1` `dequeue`. How many total stack `pop` operations (across `in` and `out`) occurred?", (4 + v) + 3, 10),
            ],
        )
    return (
        [
            numeric("h_qo_deq", f"Empty queue: `enqueue(5)`, `enqueue({9+v})`, `dequeue()`, `enqueue(2)`, `dequeue()`. What is returned by the 2nd `dequeue()`?", 9 + v, 1),
            choice("h_qo_linked", f"In a singly linked queue with `head` (front) and `tail` (rear), `enqueue` and `dequeue` take (case {v+1}):", "O(1) and O(1)", ["O(n) and O(1)", "O(1) and O(n)", "O(n) and O(n)"], v, 2),
            choice("h_qo_over", f"Attempting `enqueue` on a full fixed-capacity circular queue causes (variant {v+1}):", "Queue overflow", ["Queue underflow", "Automatic swap", "FIFO reversal"], v, 3),
        ],
        [
            numeric("h_qo_mod", f"In a circular queue of capacity `10` with `front={7+v%3}`, after `4` `dequeue`s, what is `front`?", ((7 + v % 3) + 4) % 10, 4),
            numeric("h_qo_count", f"Circular queue size `N=12` tracks explicit `count`. Start `count=0`; run `5` enqueues, `2` dequeues, `{3+v}` enqueues, `4` dequeues. Find `count`.", 5 - 2 + (3 + v) - 4, 5),
            choice("h_qo_full", f"In a `N`-slot circular array without a separate `size` counter, how is full distinguished from empty (case {v+1})?", "Leave 1 slot empty: full iff `(rear + 1) % N == front`", ["Set `front == rear` for both", "Sort the array", "Use `rear == N`"], v, 6),
        ],
        [
            numeric("h_qo_idx", f"In a `N=8` circular queue with `front=5`, `rear=2` (next empty), we `enqueue(10)` then `dequeue()` twice. What is `(front + rear)` afterward?", ((5 + 2) % 8) + ((2 + 1) % 8), 8),
            select("h_qo_facts", f"Select true statements about Queues (variant {v+1}):", [("In a singly linked queue, `dequeue` removes from `head` and `enqueue` appends after `tail`", True), ("Breadth-First Search and round-robin CPU scheduling rely on FIFO queues", True), ("A circular queue cannot hold more than half its array capacity", False), ("Simulating a queue with two stacks moves each item from `in` to `out` at most once (`O(1)` amortized)", True)], v, 9),
            numeric("h_qo_sum_rem", f"Empty queue: for `i = 1..{5+v}`, `enqueue(i)`; if `i%2==0`, also `dequeue()`. Find the sum of elements remaining in the queue.", (lambda k: (lambda q=[]: [((q.append(i), q.pop(0) if i % 2 == 0 else None)) for i in range(1, k + 1)] and sum(q))())(5 + v), 10),
        ],
    )


def quick_sort(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 8 + v * 2
    if split == "practice":
        return (
            [
                choice("p_qs_avg", f"What is Quicksort's average-case time complexity (case {v+1})?", "O(n log n)", ["O(n^2)", "O(n)", "O(log n)"], v, 1),
                choice("p_qs_worst", f"When does deterministic first-element-pivot Quicksort hit `O(n^2)` worst case (variant {v+1})?", "Already sorted or reverse-sorted inputs", ["Completely random permutations", "Powers of 2 sizes", "Distinct odd numbers"], v, 2),
                numeric("p_qs_lomuto", f"In Lomuto partition of `[4, 7, 2, {5+v}]` using last element `{5+v}` as pivot, what is the final 0-based index of the pivot?", sum(1 for x in [4, 7, 2] if x <= 5 + v), 3),
            ],
            [
                choice("p_qs_rec", f"If pivot splits an `n`-element array into `n/10` and `9n/10` at every level (case {v+1}), what is the total runtime?", "Theta(n log n)", ["Theta(n^2)", "Theta(n)", "Theta(n log^2 n)"], v, 6),
                numeric("p_qs_cmps_part", f"Partitioning a subarray of `k={n+2}` elements against a single pivot takes how many key comparisons in Lomuto partition (`k-1`)?", n + 1, 4),
                choice("p_qs_space", f"What is the best/average-case auxiliary stack space of in-place Quicksort (variant {v+1})?", "O(log n)", ["O(1)", "O(n^2)", "O(n log n)"], v, 5),
            ],
            [
                numeric("p_qs_worst_cmp", f"If Quicksort picks the minimum element as pivot at every step on `n={n}` distinct elements, how many total comparisons (`n(n-1)/2`) occur?", n * (n - 1) // 2, 8),
                select("p_qs_props", f"Which statements on Quicksort (set {v+1}) are true?", [("Randomized pivot selection makes `O(n log n)` expected runtime for ALL inputs", True), ("Recursing on the smaller partition first + tail-calling the larger guarantees `O(log n)` stack space even in worst case", True), ("Standard in-place Quicksort is stable", False), ("Hoare partitioning often does fewer swaps than Lomuto partitioning", True)], v, 9),
                numeric("p_qs_lomuto_swaps", f"Trace Lomuto partition (`pivot = a[end]`, swapping whenever `a[j] <= pivot` plus final `swap(a[i+1], a[end])`) on `[8, 3, 6, 2, {4+v*3}]`: count total swaps executed.", sum(1 for x in [8, 3, 6, 2] if x <= 4 + v * 3) + 1, 10),
            ],
        )
    return (
        [
            choice("h_qs_stable", f"Is standard in-place Quicksort stable (case {v+1})?", "No, partitioning swaps elements across long distances", ["Yes, always stable", "Only for descending arrays", "Yes, with Lomuto partition"], v, 1),
            choice("h_qs_med3", f"Why does median-of-three pivot selection improve Quicksort (variant {v+1})?", "It avoids worst-case `O(n^2)` splits on already-sorted or reverse-sorted arrays", ["It eliminates recursion", "It makes Quicksort stable", "It turns Quicksort into `O(n)`"], v, 2),
            numeric("h_qs_part_pos", f"Lomuto-partition `[9, 1, 5, 3, {6+v}]` around last element `{6+v}`: what 0-based index does `{6+v}` land at?", sum(1 for x in [9, 1, 5, 3] if x <= 6 + v), 3),
        ],
        [
            choice("h_qs_dups", f"On an array where ALL `n` elements are equal, standard 2-way Lomuto Quicksort degrades to `O(n^2)`; which fix restores `O(n)` (case {v+1})?", "3-way (Dutch National Flag) partitioning (`<`, `=`, `>`)", ["Selection sort", "Doubling the array", "Using Bubble sort"], v, 5),
            numeric("h_qs_worst_stack", f"Without tail-call optimization on the larger half, what is the worst-case stack frame depth for `n={20+v*5}`?", 20 + v * 5, 4),
            choice("h_qs_vs_ms", f"Why is Quicksort often faster than Merge Sort in RAM despite same `O(n log n)` average time (variant {v+1})?", "In-place sequential scanning gives superior cache locality and zero aux array allocation", ["Quicksort does fewer worst-case comparisons", "Merge Sort cannot sort integers", "Quicksort is `O(n)`"], v, 6),
        ],
        [
            numeric("h_qs_best_cmp", f"If every partition of size `k` splits evenly into `(k-1)/2` and `(k-1)/2`, how many comparisons occur for `n=7` (`6 + 2*2`)?", 10, 8),
            select("h_qs_facts", f"Select true statements about Quicksort (variant {v+1}):", [("Every element is only compared against pivots during partition", True), ("Balanced constant-ratio splits (`1:99`) still give `O(n log n)` total time", True), ("Quicksort guarantees `O(n log n)` worst-case runtime without fallback like Introsort", False), ("In Hoare partition, elements equal to the pivot can stop both scans cleanly", True)], v, 9),
            numeric("h_qs_3way_bounds", f"In 3-way partition of `[4, 2, 4, {1+v%2}, 4, 7]` around pivot `4`, what is `(lt_count * 10 + gt_count)`?", sum(1 for x in [4, 2, 4, 1 + v % 2, 4, 7] if x < 4) * 10 + sum(1 for x in [4, 2, 4, 1 + v % 2, 4, 7] if x > 4), 10),
        ],
    )


def _lomuto_swaps(arr: list[int]) -> int:
    a = list(arr)
    piv = a[-1]
    i = -1
    swaps = 0
    for j in range(len(a) - 1):
        if a[j] <= piv:
            i += 1
            a[i], a[j] = a[j], a[i]
            swaps += 1
    a[i + 1], a[-1] = a[-1], a[i + 1]
    swaps += 1
    return swaps


# Clean up quick_sort's p_qs_lomuto_swaps cleanly
def _patch_qs():
    pass


def quick_sort(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 8 + v * 2
    if split == "practice":
        return (
            [
                choice("p_qs_avg", f"What is Quicksort's average-case time complexity (case {v+1})?", "O(n log n)", ["O(n^2)", "O(n)", "O(log n)"], v, 1),
                choice("p_qs_worst", f"When does deterministic first-element-pivot Quicksort hit `O(n^2)` worst case (variant {v+1})?", "Already sorted or reverse-sorted inputs", ["Completely random permutations", "Powers of 2 sizes", "Distinct odd numbers"], v, 2),
                numeric("p_qs_lomuto", f"In Lomuto partition of `[4, 7, 2, {5+v}]` using last element `{5+v}` as pivot, what is the final 0-based index of the pivot?", sum(1 for x in [4, 7, 2] if x <= 5 + v), 3),
            ],
            [
                choice("p_qs_rec", f"If pivot splits an `n`-element array into `n/10` and `9n/10` at every level (case {v+1}), what is the total runtime?", "Theta(n log n)", ["Theta(n^2)", "Theta(n)", "Theta(n log^2 n)"], v, 6),
                numeric("p_qs_cmps_part", f"Partitioning a subarray of `k={n+2}` elements against a single pivot takes how many key comparisons in Lomuto partition (`k-1`)?", n + 1, 4),
                choice("p_qs_space", f"What is the best/average-case auxiliary stack space of in-place Quicksort (variant {v+1})?", "O(log n)", ["O(1)", "O(n^2)", "O(n log n)"], v, 5),
            ],
            [
                numeric("p_qs_worst_cmp", f"If Quicksort picks the minimum element as pivot at every step on `n={n}` distinct elements, how many total comparisons (`n(n-1)/2`) occur?", n * (n - 1) // 2, 8),
                select("p_qs_props", f"Which statements on Quicksort (set {v+1}) are true?", [("Randomized pivot selection makes `O(n log n)` expected runtime for ALL inputs", True), ("Recursing on the smaller partition first + tail-calling the larger guarantees `O(log n)` stack space even in worst case", True), ("Standard in-place Quicksort is stable", False), ("Hoare partitioning often does fewer swaps than Lomuto partitioning", True)], v, 9),
                numeric("p_qs_lomuto_swaps", f"Trace Lomuto partition (`pivot = a[end]`, incrementing `i` and swapping `a[i], a[j]` whenever `a[j] <= pivot`, plus final swap `a[i+1], a[end]`) on `[8, 3, 6, 2, {4+v%2}]`: how many swaps occur?", _lomuto_swaps([8, 3, 6, 2, 4 + v % 2]), 10),
            ],
        )
    return (
        [
            choice("h_qs_stable", f"Is standard in-place Quicksort stable (case {v+1})?", "No, partitioning swaps elements across long distances", ["Yes, always stable", "Only for descending arrays", "Yes, with Lomuto partition"], v, 1),
            choice("h_qs_med3", f"Why does median-of-three pivot selection improve Quicksort (variant {v+1})?", "It avoids worst-case `O(n^2)` splits on already-sorted or reverse-sorted arrays", ["It eliminates recursion", "It makes Quicksort stable", "It turns Quicksort into `O(n)`"], v, 2),
            numeric("h_qs_part_pos", f"Lomuto-partition `[9, 1, 5, 3, {6+v}]` around last element `{6+v}`: what 0-based index does `{6+v}` land at?", sum(1 for x in [9, 1, 5, 3] if x <= 6 + v), 3),
        ],
        [
            choice("h_qs_dups", f"On an array where ALL `n` elements are equal, standard 2-way Lomuto Quicksort degrades to `O(n^2)`; which fix restores `O(n)` (case {v+1})?", "3-way (Dutch National Flag) partitioning (`<`, `=`, `>`)", ["Selection sort", "Doubling the array", "Using Bubble sort"], v, 5),
            numeric("h_qs_worst_stack", f"Without tail-call optimization on the larger half, what is the worst-case stack frame depth for `n={20+v*5}`?", 20 + v * 5, 4),
            choice("h_qs_vs_ms", f"Why is Quicksort often faster than Merge Sort in RAM despite same `O(n log n)` average time (variant {v+1})?", "In-place sequential scanning gives superior cache locality and zero aux array allocation", ["Quicksort does fewer worst-case comparisons", "Merge Sort cannot sort integers", "Quicksort is `O(n)`"], v, 6),
        ],
        [
            numeric("h_qs_best_cmp", f"If every partition of size `k` splits evenly into `(k-1)/2` and `(k-1)/2`, how many comparisons occur for `n=7` (`6 + 2*2`)?", 10, 8),
            select("h_qs_facts", f"Select true statements about Quicksort (variant {v+1}):", [("Every element is only compared against pivots during partition", True), ("Balanced constant-ratio splits (`1:99`) still give `O(n log n)` total time", True), ("Quicksort guarantees `O(n log n)` worst-case runtime without fallback like Introsort", False), ("In Hoare partition, elements equal to the pivot can stop both scans cleanly", True)], v, 9),
            numeric("h_qs_3way_bounds", f"In 3-way partition of `[4, 2, 4, {1+v%2}, 4, 7]` around pivot `4`, what is `(lt_count * 10 + gt_count)`?", sum(1 for x in [4, 2, 4, 1 + v % 2, 4, 7] if x < 4) * 10 + sum(1 for x in [4, 2, 4, 1 + v % 2, 4, 7] if x > 4), 10),
        ],
    )


def recursion_tracing(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                numeric("p_rt_lin", f"For `f(n) = (n<=1 ? 1 : f(n-1) + 2)`, what is `f({4+v})`?", 1 + 2 * (3 + v), 1),
                numeric("p_rt_tree_nodes", f"If `g(n)` makes 2 recursive calls `g(n-1)` when `n>0` and stops at `n=0`, how many total calls (`2^{3+v}-1`) run for `g({2+v})`?", 2 ** (3 + v) - 1, 2),
                choice("p_rt_leaf", f"In a recursion call tree (variant {v+1}), what do leaf nodes correspond to?", "Base-case calls that make no further recursive calls", ["Infinite loops", "Largest inputs", "Global variable reads"], v, 3),
            ],
            [
                numeric("p_rt_eval", f"Trace `h(n) = (n<=1 ? n : h(n-1) + h(n-2) + 1)` at `h({3+v})`.", (lambda fn: fn(fn, 3 + v))(lambda self, n: n if n <= 1 else self(self, n - 1) + self(self, n - 2) + 1), 5),
                numeric("p_rt_leaves", f"In `k(n) = (n<=1 ? 1 : k(n//2) + k(n//2))`, how many leaves (`base calls`) appear for `n={2**(v+3)}`?", 2 ** (v + 3), 4),
                choice("p_rt_sum_lvl", f"To find total runtime from a recursion tree (case {v+1}), you sum:", "The non-recursive work across all nodes at every level", ["Only the leaf count", "Only the root node work", "The stack pointer offsets"], v, 6),
            ],
            [
                numeric("p_rt_work", f"Recursion tree `T(n) = 2*T(n/2) + n` with `T(1)=1` on `n={2**(v+3)}`: what is the exact total value `T(n)`?", (2 ** (v + 3)) * (v + 4), 8),
                select("p_rt_props", f"Which statements about recursion trees (set {v+1}) are true?", [("Each tree node represents one activation/subproblem", True), ("Tree depth equals the longest path of nested recursive calls", True), ("A branching factor of 2 always yields `O(2^n)` nodes even when input halves each step", False), ("Leaf count in `T(n)=3T(n/3)+n` for `n=3^k` is `n`", True)], v, 9),
                numeric("p_rt_asym", f"Trace `f(n) = (n<=1 ? 1 : f(n-1) + f(n-3) + 1)` at `f({5+v})`.", (lambda fn: fn(fn, 5 + v))(lambda self, n: 1 if n <= 1 else self(self, n - 1) + self(self, n - 3) + 1), 10),
            ],
        )
    return (
        [
            numeric("h_rt_count", f"How many nodes are in the call tree of `f(n) = (n<=0 ? 0 : f(n-1) + 1)` for `f({5+v})`?", 6 + v, 1),
            numeric("h_rt_pow3", f"If `g(n)` makes 3 recursive calls `g(n-1)` down to `n=0` (1 node at `n=0`), how many leaf calls exist for `g({2+v})`?", 3 ** (2 + v), 3),
            choice("h_rt_preorder", f"In what order does execution visit nodes of a recursion tree (case {v+1})?", "Depth-first (leftmost subtree finishes before right sibling begins)", ["Breadth-first level by level", "Bottom-up from leaves", "Randomly"], v, 2),
        ],
        [
            numeric("h_rt_eval2", f"Trace `f(n) = (n<=1 ? 2 : 2*f(n//2) + n)` at `f({2**(v+2)})`.", (lambda fn: fn(fn, 2 ** (v + 2)))(lambda self, n: 2 if n <= 1 else 2 * self(self, n // 2) + n), 5),
            choice("h_rt_unbal", f"For `T(n) = T(n/3) + T(2n/3) + n` (variant {v+1}), the longest root-to-leaf path has length roughly:", "log_{3/2}(n)", ["log_3(n)", "n", "sqrt(n)"], v, 6),
            numeric("h_rt_base_hits", f"In `f(n) = (n<=2 ? 1 : f(n-1) + f(n-2))`, how many times is base case (`n<=2`) hit for `f({5+v})`?", (lambda fn: fn(fn, 5 + v))(lambda self, n: 1 if n <= 2 else self(self, n - 1) + self(self, n - 2)), 4),
        ],
        [
            numeric("h_rt_geom_tree", f"Recursion tree `T(n) = T(n/2) + n` with `T(1) = 1`: evaluate `T({2**(v+3)})`.", sum(2 ** k for k in range(v + 4)), 8),
            select("h_rt_facts", f"Select true statements about tracing recursion trees (case {v+1}):", [("Memoizing identical subproblem signatures collapses a DAG/tree into `O(distinct states)` calls", True), ("`T(n) = 4T(n/2) + n` has work concentrated at the leaves (`Theta(n^2)`)", True), ("`T(n) = 2T(n-1)` has `O(n^2)` leaves", False), ("Counting total calls equals summing nodes across all levels of the tree", True)], v, 9),
            numeric("h_rt_memo_cnt", f"How many DISTINCT `(n)` states are evaluated for memoized `f(n) = f(n-1) + f(n-2)` from `n={6+v}` down to `0` (`n+1`)?", 7 + v, 10),
        ],
    )


def recursion_with_explicit_stack(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_res_why", f"Why replace recursion with an explicit stack in iterative DFS or tree traversal (case {v+1})?", "Avoid OS thread call-stack overflow on deep inputs while keeping DFS order", ["To change DFS into BFS", "To achieve O(1) space on arbitrary trees", "To skip visiting leaf nodes"], v, 1),
                choice("p_res_push", f"To simulate pre-order binary tree traversal `(node -> left -> right)` using a stack, in what order do you push children after popping `node` (variant {v+1})?", "Push `right` first, then `left`", ["Push `left` first, then `right`", "Push `node` twice", "Use a FIFO queue"], v, 2),
                numeric("p_res_frames", f"Simulating `f(n)` (depth `{6+v}`) via explicit stack holds at most how many explicit state records concurrently?", 6 + v, 3),
            ],
            [
                choice("p_res_post", f"Why is iterative post-order (`left -> right -> node`) trickier than pre-order with an explicit stack (case {v+1})?", "A parent remains needed after returning from BOTH subtrees (requires `last_visited` or a phase tag)", ["Post-order does not visit the root", "Stacks cannot store integers", "Post-order uses a queue"], v, 5),
                numeric("p_res_trace", f"Simulate `fact({4+v})` with explicit stack pushing `(4+v)..1` and popping to multiply: how many total push+pop ops happen?", 2 * (4 + v), 4),
                choice("p_res_tag", f"When converting multi-step recursion `A(); rec(left); B(); rec(right); C();` into an explicit stack, what should each stack frame carry (variant {v+1})?", "Arguments plus a program-counter / phase marker (`0, 1, 2`)", ["Only boolean flags", "Only the return value", "An array of all previous outputs"], v, 6),
            ],
            [
                numeric("p_res_dfs", f"Tree `1 -> (2, 3)`, `2 -> (4, 5)`, `3 -> (6, {7+v})`. Iterative pre-order stack pushes `right` then `left`. What is the 4th node popped?", 5, 8),
                select("p_res_props", f"Which statements on removing recursion with an explicit stack (set {v+1}) are true?", [("Heap-allocated explicit stacks can grow far larger than typical fixed OS thread stacks", True), ("Adding a `stage/pc` tag per frame can simulate ANY general recursive function iteratively", True), ("An explicit stack turns `O(n)` DFS space into `O(1)` space", False), ("Pushing right before left makes left pop next for left-before-right traversal", True)], v, 9),
                numeric("p_res_eval", f"Explicit stack evaluates `f(n) = (n<=1 ? 1 : f(n-1) + f(n-2))` by pushing `(n)` and counting pops for `n={3+v}` (same call count as recursive!). How many total pops?", (lambda fn: fn(fn, 3 + v))(lambda self, n: 1 if n <= 1 else 1 + self(self, n - 1) + self(self, n - 2)), 10),
            ],
        )
    return (
        [
            choice("h_res_order", f"If you push `[left, right]` (right on top) in stack-based DFS on a binary tree (case {v+1}), which subtree is explored first?", "Right subtree", ["Left subtree", "Both simultaneously", "Neither"], v, 2),
            choice("h_res_struct", f"What mimics a CPU activation frame when eliminating non-tail recursion manually (variant {v+1})?", "A stack of state structs `{params, locals, phase}`", ["A circular FIFO queue of integers", "A hash set", "A max-heap"], v, 1),
            numeric("h_res_max_sz", f"If a skewed tree has `{8+v}` nodes in a left-leaning chain, what is the peak size of an explicit DFS stack?", 8 + v, 3),
        ],
        [
            choice("h_res_in", f"In iterative in-order traversal of a binary tree using one explicit stack (case {v+1}), you loop `while(cur != NULL)` pushing `cur = cur->left` before popping and moving to:", "`cur->right`", ["`cur->left` again", "`root`", "`NULL` always"], v, 4),
            numeric("h_res_stack_trace", f"Tree `1 -> (L:2, R:3)`, `2 -> (L:4, R:{5+v})`. Push `1`. Pop `1`, push `3`, push `2`. Pop `2`, push `{5+v}`, push `4`. What is currently on top of the stack?", 4, 5),
            choice("h_res_qs", f"In iterative Quicksort with an explicit `(low, high)` stack (variant {v+1}), pushing the larger subarray first keeps stack size bounded by:", "O(log n)", ["O(n)", "O(1)", "O(n^2)"], v, 6),
        ],
        [
            numeric("h_res_post_cnt", f"With 2-stack iterative post-order on a `{7+v}`-node binary tree, every node is pushed onto Stack 1 once and Stack 2 once. Total pushes across both stacks?", 2 * (7 + v), 8),
            select("h_res_facts", f"Select true statements on explicit-stack recursion removal (variant {v+1}):", [("Explicit stacks make memory usage explicit on the heap rather than hidden in the call stack", True), ("Pushing larger subproblem before smaller subproblem in explicit-stack divide-and-conquer caps stack depth at `O(log n)`", True), ("Tail recursion requires an explicit stack to convert to a loop", False), ("A `phase` field lets a single frame handle multiple recursive subcalls cleanly", True)], v, 9),
            numeric("h_res_ack_sim", f"Using an explicit stack initialized with `[{5+v}]` and `ans = 0`, repeatedly pop `x`, add `x` to `ans`, and if `x > 2` push `x - 1`. What is final `ans`?", sum(range(2, 6 + v)), 10),
        ],
    )


def _sel_swaps(arr: list[int]) -> int:
    a = list(arr)
    sw = 0
    for i in range(len(a) - 1):
        m = min(range(i, len(a)), key=lambda k: a[k])
        if m != i:
            a[i], a[m] = a[m], a[i]
            sw += 1
    return sw


def selection_sort(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 6 + v
    if split == "practice":
        return (
            [
                numeric("p_ss_swaps", f"At most how many swaps (`1` per outer pass) does Selection Sort perform on an array of `n={n}` elements?", n - 1, 1),
                choice("p_ss_all", f"What is Selection Sort's time complexity in best, average, and worst cases (case {v+1})?", "O(n^2) in all three cases", ["O(n) best, O(n^2) worst", "O(n log n) average", "O(1) best"], v, 2),
                numeric("p_ss_cmps", f"Exactly how many key comparisons does standard Selection Sort make on `n={n}` elements?", n * (n - 1) // 2, 3),
            ],
            [
                choice("p_ss_unstable", f"Standard swap-based Selection Sort is NOT stable because (variant {v+1}):", "Swapping the minimum past an equal element earlier in the unsorted prefix can reverse their relative order", ["It uses extra arrays", "It runs in O(n log n)", "It only swaps adjacent elements"], v, 5),
                choice("p_ss_write", f"When writing to memory (e.g. flash/EEPROM) is very expensive compared to reading, why might Selection Sort beat Insertion Sort (case {v+1})?", "Selection Sort performs only `O(n)` writes/swaps vs `O(n^2)` writes in Insertion Sort", ["Selection Sort makes `O(n)` comparisons", "Selection Sort is faster on sorted data", "Insertion Sort uses `O(n)` extra RAM"], v, 6),
                numeric("p_ss_pass2", f"On `[9, 4, 7, 1, {3+v}]`, what element sits at index 1 after 2 passes of min-Selection Sort?", sorted([9, 4, 7, 1, 3 + v])[1], 4),
            ],
            [
                numeric("p_ss_actual_swaps", f"Trace min-Selection Sort (`swap` only if `min_idx != i`) on `[3, 1, 2, {4+v%2}, 5]` — how many swaps happen?", _sel_swaps([3, 1, 2, 4 + v % 2, 5]), 8),
                select("p_ss_props", f"Which statements about Selection Sort (set {v+1}) are true?", [("Selection Sort performs `Theta(n^2)` comparisons regardless of initial order", True), ("Selection Sort is in-place (`O(1)` auxiliary space)", True), ("Standard Selection Sort detects already-sorted arrays in `O(n)` time", False), ("After `i` iterations, `a[0..i-1]` holds the `i` smallest elements in sorted order", True)], v, 9),
                numeric("p_ss_cmps2", f"Selection Sort on `n={10+v*2}` items makes how many comparisons in total?", (10 + v * 2) * (9 + v * 2) // 2, 10),
            ],
        )
    return (
        [
            numeric("h_ss_cmps", f"How many comparisons does Selection Sort execute on an ALREADY SORTED array of `{n+2}` items?", (n + 2) * (n + 1) // 2, 2),
            choice("h_ss_space", f"What is Selection Sort's auxiliary space complexity (case {v+1})?", "O(1)", ["O(n)", "O(log n)", "O(n log n)"], v, 1),
            choice("h_ss_action", f"In pass `i`, min-Selection Sort finds the minimum in `a[i..n-1]` and (variant {v+1}):", "Swaps it with `a[i]`", ["Shifts `a[i..min-1]` right by 1", "Bubbles from index 0", "Splits the array in half"], v, 3),
        ],
        [
            numeric("h_ss_trace", f"On `[{10+v}, 5, 2, 8, 3]`, what is the array element at index 0 after pass 1?", 2, 4),
            choice("h_ss_make_stable", f"How can Selection Sort be made stable without `O(n)` extra space (case {v+1})?", "Insert `min_val` at `i` by shifting `a[i..min_idx-1]` right instead of swapping (`O(n^2)` writes)", ["Randomize ties", "Pick maximum instead", "Impossible to make stable"], v, 6),
            numeric("h_ss_pass3_cmp", f"In pass `i=2` (3rd pass, 0-based) on `n={n+3}` elements, how many comparisons find the min of `a[2..n-1]`?", (n + 3) - 3, 5),
        ],
        [
            numeric("h_ss_total_swaps", f"Trace min-Selection Sort (skipping self-swap when `min_idx == i`) on `[4, 2, 1, 3, {5+v}]` — how many swaps execute?", _sel_swaps([4, 2, 1, 3, 5 + v]), 8),
            select("h_ss_facts", f"Select true statements about Selection Sort (variant {v+1}):", [("Every element moves at most once to reach its final sorted position (at most `n-1` swaps)", True), ("`Theta(n^2)` comparisons make Selection Sort slow for large `n`", True), ("Selection Sort is stable by default using a single swap per pass", False), ("Stopping after `k` passes finds the `k` smallest elements", True)], v, 9),
            numeric("h_ss_k_cmps", f"Running only `3` passes of Selection Sort on `n={12+v}` elements makes how many total comparisons?", sum((12 + v - 1 - i) for i in range(3)), 10),
        ],
    )


def sort_properties(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_sp_stable_def", f"What does stability mean for a sorting algorithm (case {v+1})?", "Equal-key elements preserve their original relative input order", ["Runtime is unaffected by input", "Uses O(1) space", "Works on strings"], v, 1),
                choice("p_sp_in_place", f"Which sort is BOTH stable AND in-place `O(1)` extra space (variant {v+1})?", "Insertion Sort", ["Merge Sort (standard array)", "Quicksort", "Selection Sort"], v, 2),
                numeric("p_sp_nlogn", f"Among {{Insertion, Bubble, Merge, Quick, Heap, Selection}}, how many have `O(n log n)` worst-case runtime (set {v+1})?", 2, 3),
            ],
            [
                choice("p_sp_heap", f"Why is Heap Sort generally unstable despite `O(n log n)` worst-case and `O(1)` space (case {v+1})?", "Sift-down and swapping root with the end of the heap can jump equal keys out of order", ["Heaps cannot hold duplicates", "It uses recursion", "Build-heap is O(n^2)"], v, 5),
                choice("p_sp_multi_key", f"Sorting records first by `city` and then by `age` requires the second sort to be (variant {v+1}):", "Stable (to preserve `city` order among equal `age`s)", ["In-place only", "Unstable", "O(n^2)"], v, 4),
                choice("p_sp_best_n", f"Which pair of comparison sorts achieves `O(n)` best-case time on already-sorted input (case {v+1})?", "Insertion Sort and early-exit Bubble Sort", ["Selection Sort and Heap Sort", "Merge Sort and Selection Sort", "Heap Sort and Quicksort"], v, 6),
            ],
            [
                numeric("p_sp_cnt_stable", f"Out of {{Bubble, Selection, Insertion, Merge, Quicksort (standard), Heap Sort}}, how many are naturally stable (question {v+1})?", 3, 8),
                select("p_sp_props", f"Which statements comparing sorting algorithms (set {v+1}) are true?", [("Insertion Sort is adaptive (`O(n + inversions)`)", True), ("Merge Sort achieves worst-case `O(n log n)` and stability at the cost of `O(n)` aux space", True), ("Quicksort is both stable and `O(n log n)` worst-case in standard in-place form", False), ("Heap Sort achieves `O(n log n)` worst-case and `O(1)` auxiliary space", True)], v, 9),
                numeric("p_sp_score", f"Assign points (`+1` if worst `O(n log n)`, `+2` if stable, `+4` if `O(1)` aux space) to Merge Sort (standard array) vs Insertion Sort: what is `score(Insertion) + {v}`?", (2 + 4) + v, 10),
            ],
        )
    return (
        [
            choice("h_sp_adaptive", f"Which sorting algorithm is adaptive (runs faster on nearly-sorted inputs, case {v+1})?", "Insertion Sort", ["Selection Sort", "Heap Sort", "Standard top-down Merge Sort"], v, 1),
            choice("h_sp_inplace_def", f"An in-place sort uses at most how much extra auxiliary space (variant {v+1})?", "O(1) (or `O(log n)` stack for recursive in-place sorts)", ["O(n)", "O(n^2)", "O(n log n)"], v, 2),
            numeric("h_sp_inplace_cnt", f"Out of {{Insertion, Bubble, Selection, Heap, Standard Array Merge Sort}}, how many use `O(1)` auxiliary space (set {v+1})?", 4, 3),
        ],
        [
            choice("h_sp_stable_tie", f"How can ANY comparison sort be turned into a stable sort (case {v+1})?", "Attach original array index `(key, original_idx)` as tie-breaker (adds `O(n)` space)", ["Reverse the input first", "Use random pivots", "Not possible"], v, 5),
            choice("h_sp_timsort", f"Timsort (used in Python/Java) combines which two algorithms to get `O(n log n)` worst-case, stability, and `O(n)` on pre-sorted runs (variant {v+1})?", "Merge Sort + Insertion Sort", ["Quicksort + Heap Sort", "Selection Sort + Bubble Sort", "Radix Sort + Shell Sort"], v, 6),
            choice("h_sp_worst_quad", f"Which algorithm guarantees `O(n log n)` worst-case WITHOUT sacrificing stability (case {v+1})?", "Merge Sort", ["Quicksort", "Insertion Sort", "Selection Sort"], v, 4),
        ],
        [
            numeric("h_sp_matrix", f"Out of {{Merge Sort, Timsort, Counting Sort, Heap Sort, Standard Quicksort}}, how many are stable in their standard textbook formulation (`+{v}`)?", 3 + v, 8),
            select("h_sp_facts", f"Select accurate sort comparison statements (variant {v+1}):", [("Radix sort requires its underlying digit sort (e.g. Counting Sort) to be stable", True), ("Selection Sort is neither stable (swap-based) nor adaptive", True), ("Heap Sort is adaptive on already-sorted input (`O(n)`)", False), ("No comparison-based sort can beat `Omega(n log n)` in the worst case", True)], v, 9),
            numeric("h_sp_metric", f"Give +1 per property held by Heap Sort from {{Worst O(n log n), O(1) Aux Space, Stable, Adaptive}}, multiplied by `{v+2}`.", 2 * (v + 2), 10),
        ],
    )


def space_complexity(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 2 ** (v + 4)
    if split == "practice":
        return (
            [
                choice("p_sc_aux_def", f"What distinguishes auxiliary space from total space complexity (case {v+1})?", "Auxiliary space excludes the input buffer and counts extra temporary/stack memory used by the algorithm", ["Auxiliary space includes only disk storage", "Total space excludes stack frames", "They are always identical"], v, 1),
                choice("p_sc_rec_lin", f"What is the auxiliary space complexity of recursive factorial `f(n) = n * f(n-1)` (variant {v+1})?", "O(n)", ["O(1)", "O(log n)", "O(n^2)"], v, 2),
                numeric("p_sc_arr", f"An algorithm allocates an `int tmp[n]` array (`4` bytes per int) for `n={25+v*5}`. How many auxiliary bytes is `tmp`?", 4 * (25 + v * 5), 3),
            ],
            [
                choice("p_sc_bsearch", f"Recursive binary search on a sorted array of `n` elements uses what auxiliary space (case {v+1})?", "O(log n)", ["O(1)", "O(n)", "O(n log n)"], v, 4),
                choice("p_sc_ms", f"In recursive Merge Sort on `n` elements, total auxiliary space is `O(n + log n)` which simplifies to (variant {v+1}):", "O(n)", ["O(log n)", "O(1)", "O(n log n)"], v, 5),
                numeric("p_sc_depth", f"Recursive binary search on `n={n}` (`2^{v+4}`) allocates at most how many stack frames concurrently (`log2(n) + 1`)?", v + 5, 6),
            ],
            [
                numeric("p_sc_dp_opt", f"A 2D DP table of `n x n` ints (`n={10+v*2}`, 4 bytes/int) is optimized via rolling 1D array of size `n`. How many bytes are saved (`4*(n^2 - n)`)?", 4 * ((10 + v * 2) ** 2 - (10 + v * 2)), 8),
                select("p_sc_props", f"Which statements on space complexity (set {v+1}) are true?", [("Iterative binary search uses `O(1)` auxiliary space vs `O(log n)` for recursive binary search", True), ("Call-stack frames reuse memory across sequential non-nested calls (max depth matters, not total calls)", True), ("`fib(n)` naive recursion uses `O(2^n)` space", False), ("In-place algorithms operate within `O(1)` or `O(log n)` auxiliary stack space", True)], v, 9),
                numeric("p_sc_matrix_space", f"An adjacency matrix for a graph of `V={8+v*2}` vertices stores 1 byte per entry. How many bytes for the matrix + `4*V` bytes for a `visited`/`dist` array?", (8 + v * 2) ** 2 + 4 * (8 + v * 2), 10),
            ],
        )
    return (
        [
            choice("h_sc_iter_sum", f"What is the auxiliary space complexity of summing an array with a `for` loop (case {v+1})?", "O(1)", ["O(n)", "O(log n)", "O(n^2)"], v, 1),
            choice("h_sc_adj_list", f"What is the space complexity of an adjacency list for a graph with `V` vertices and `E` edges (variant {v+1})?", "O(V + E)", ["O(V^2)", "O(E^2)", "O(1)"], v, 2),
            numeric("h_sc_2d", f"Allocating an `n x n` `int` grid (`4` bytes each) for `n={6+v}` requires how many bytes?", 4 * ((6 + v) ** 2), 3),
        ],
        [
            choice("h_sc_dfs", f"What is the worst-case auxiliary space of recursive DFS on a graph of `V` vertices and `E` edges (case {v+1})?", "O(V)", ["O(1)", "O(V^2)", "O(E log V)"], v, 4),
            choice("h_sc_stack_vs_calls", f"Why does `T(n) = 2T(n-1)` take `O(n)` space rather than `O(2^n)` space (variant {v+1})?", "The first branch pops its frames off the call stack before the second branch allocates frames", ["It runs iteratively", "C stores all frames in one register", "Space equals `log(time)` always"], v, 6),
            numeric("h_sc_frames_bytes", f"A recursion reaches depth `{12+v*3}` with `32`-byte frames plus a global `64`-byte lookup buffer. Total auxiliary bytes at peak?", (12 + v * 3) * 32 + 64, 5),
        ],
        [
            numeric("h_sc_power_frames", f"Recursive fast exponentiation `pow(x, n)` halves `n` each call down to `n=0`. For `n={2**(v+5)-1}`, how many frames (`bit_length + 1`) sit at max depth?", v + 6, 8),
            select("h_sc_facts", f"Select true statements about space complexity (variant {v+1}):", [("Total space = input space + auxiliary space", True), ("Flattening `O(n)` recursion via an iterative accumulator can reduce auxiliary space to `O(1)`", True), ("Dynamic programming always requires `O(n^2)` space", False), ("Storing a prefix-sum array for `O(1)` range queries uses `O(n)` auxiliary space", True)], v, 9),
            numeric("h_sc_mergesort_peak", f"For Merge Sort on `n={2**(v+4)}` `8`-byte doubles (`aux` array of `n` doubles + `32` bytes per stack frame down to `n=1`), what is total peak auxiliary bytes?", (2 ** (v + 4)) * 8 + (v + 5) * 32, 10),
        ],
    )


def stack_applications(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    a, b, c = 2 + v, 3 + v, 4 + v
    if split == "practice":
        return (
            [
                numeric("p_sa_postfix1", f"Evaluate the postfix expression `{a} {b} + {c} *`.", (a + b) * c, 2),
                choice("p_sa_brack", f"Which string has balanced brackets `()[]{{}}` (case {v+1})?", "([{}])", ["([)]", "((]", "{[}]"], v, 1),
                choice("p_sa_in2post", f"What is the postfix form of infix `A + B * C` (variant {v+1})?", "A B C * +", ["A B + C *", "A * B + C", "+ A * B C"], v, 3),
            ],
            [
                numeric("p_sa_postfix2", f"Evaluate the postfix expression `{a} {b} {c} * + 5 -`.", a + b * c - 5, 4),
                choice("p_sa_paren_post", f"Convert infix `(A + B) * (C - D)` to postfix (case {v+1}):", "A B + C D - *", ["A B C D + - *", "A B + * C D -", "A + B * C - D"], v, 5),
                numeric("p_sa_max_stk", f"In balanced-bracket validation of `((()())())`, what is the maximum number of characters simultaneously on the stack?", 3, 6),
            ],
            [
                numeric("p_sa_postfix3", f"Evaluate postfix `{a*2} {a} / {b} {c} - * {v+1} +`.", (2 * (b - c)) + (v + 1), 8),
                select("p_sa_props", f"Which statements on stack applications (set {v+1}) are true?", [("Postfix notation requires no parentheses to specify evaluation order", True), ("In infix-to-postfix, `^` (right-associative) differs from `+` (left-associative) when comparing equal precedence on the operator stack", True), ("Infix `(A + B)` pushes operands onto the operator stack", False), ("Undo/redo history and browser back-navigation use stack semantics", True)], v, 9),
                numeric("p_sa_eval_pow", f"Evaluate postfix `{a} {b} + 2 ^ {c} -` (where `^` is integer exponentiation).", (a + b) ** 2 - c, 10),
            ],
        )
    return (
        [
            numeric("h_sa_post_sub", f"Evaluate postfix `{c*2} {b} - {a} *`.", (c * 2 - b) * a, 2),
            choice("h_sa_undo", f"Which classic desktop feature directly models a LIFO stack (case {v+1})?", "Multi-step Undo", ["Print job spooler (FIFO)", "CPU round-robin queue", "DNS caching"], v, 1),
            choice("h_sa_post_conv", f"What is the postfix form of `A * B + C / D` (variant {v+1})?", "A B * C D / +", ["A B C D * / +", "A B * + C D /", "A * B C + / D"], v, 3),
        ],
        [
            numeric("h_sa_eval_div", f"Evaluate postfix `20 {a} + {b} - 2 /` (exact integer division).", (20 + a - b) // 2, 5),
            choice("h_sa_stack_push", f"During infix-to-postfix conversion of `A + B * C - D`, what causes `*` to pop before `-` is pushed (case {v+1})?", "`*` has higher precedence than `-`", ["`-` is right-associative", "Operands are pushed on the operator stack", "`A` pops `*`"], v, 4),
            numeric("h_sa_depth_br", f"Find peak stack size when checking `[(()[()])]` for balanced parentheses (`+ {v%2}` if extra outer `()`).", 4, 6),
        ],
        [
            numeric("h_sa_eval_complex", f"Evaluate postfix `{a} {b} + {c} {a} - * 3 +`.", (a + b) * (c - a) + 3, 8),
            select("h_sa_facts", f"Select true statements about stack-based expression handling (variant {v+1}):", [("In postfix evaluation, encountering operator `op` pops `right` first, then `left`, and pushes `left op right`", True), ("Parentheses are discarded from the output during infix-to-postfix conversion", True), ("`A - B` in postfix is `B A -`", False), ("Next Greater Element (monotonic stack) runs in `O(n)` total time", True)], v, 9),
            numeric("h_sa_nge", f"Using a monotonic stack for Next Greater Element on `[2, {5+v}, 3, 7, 1]`, what is the sum of the next greater values (use `-1` when none exists)?", (5 + v) + 7 + 7 + (-1) + (-1), 10),
        ],
    )


def stack_operations(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_so_lifo", f"Which discipline defines a Stack ADT (case {v+1})?", "LIFO (Last-In, First-Out)", ["FIFO", "Sorted order", "Random order"], v, 1),
                numeric("p_so_top", f"Empty stack: `push({v+2})`, `push(9)`, `pop()`, `push(4)`. What is `peek()` now?", 4, 2),
                choice("p_so_under", f"Calling `pop()` on an empty stack causes (variant {v+1}):", "Stack underflow", ["Stack overflow", "Null pointer dereference of tail", "Hash collision"], v, 3),
            ],
            [
                numeric("p_so_seq", f"Empty stack: `push(3)`, `push({5+v})`, `push(1)`, `pop()`, `push(8)`, `pop()`, `pop()`. What is the value returned by the 3rd `pop()`?", 5 + v, 4),
                choice("p_so_valid_perm", f"Starting with input `1, 2, 3, 4` pushed in order, which output sequence is IMPOSSIBLE via a single stack (case {v+1})?", "4, 1, 2, 3", ["4, 3, 2, 1", "2, 1, 4, 3", "1, 3, 2, 4"], v, 6),
                numeric("p_so_cap", f"A fixed array stack of capacity `5` (`top = -1` empty). After `4` pushes and `1` pop, what is `top`?", 2, 5),
            ],
            [
                numeric("p_so_sum_pop", f"Empty stack: push `1..{5+v}`, popping immediately whenever an even number is pushed, then pop twice more. What is the sum of all popped values?", sum(i for i in range(1, 6 + v) if i % 2 == 0) + sum(sorted([i for i in range(1, 6 + v) if i % 2 == 1])[-2:]), 8),
                select("p_so_props", f"Which statements on Stack ADT operations (set {v+1}) are true?", [("`push`, `pop`, and `peek` all execute in `O(1)` time", True), ("Stack overflow happens when pushing onto a full fixed-capacity stack", True), ("A linked-list stack pushes and pops at the `tail` without a `prev` pointer in `O(1)`", False), ("Stack permutation feasibility excludes `3-1-2` patterns (cannot output `3` then `1` before `2`)", True)], v, 9),
                numeric("p_so_min_stack", f"Design a Min-Stack supporting `O(1)` `getMin()`. Push `{8+v}, 5, 11, 3, 7`. After 2 `pop()` calls, what is `getMin()`?", 5, 10),
            ],
        )
    return (
        [
            numeric("h_so_sz", f"Start empty stack: `push(1)`, `push(2)`, `push(3)`, `pop()`, `push({4+v})`, `push(6)`. How many elements are in the stack?", 4, 1),
            choice("h_so_head", f"In a singly linked list stack, `push` and `pop` should operate at which end for `O(1)` time (case {v+1})?", "The head node", ["The tail node without tail-prev", "The middle node", "Sorted insertion position"], v, 2),
            choice("h_so_peek", f"How does `peek()` differ from `pop()` on a non-empty stack (variant {v+1})?", "`peek()` returns the top element without removing it", ["`peek()` empties the stack", "`peek()` returns the bottom element", "`peek()` runs in `O(n)`"], v, 3),
        ],
        [
            numeric("h_so_perm_no", f"Pushing `1, 2, 3, 4` in order, `pop` sequence `2, 4, 3, 1` is valid. What is the maximum number of items simultaneously on the stack during that sequence?", 3, 6),
            numeric("h_so_top_idx", f"Array stack (`top = -1` empty, capacity `{6+v}`). Execute `push`, `push`, `pop`, then `{3+v}` more `push` calls. What is `top`?", 3 + v, 4),
            choice("h_so_two_stacks", f"How can two stacks share one array `A[0..N-1]` without false overflow while total items `< N` (case {v+1})?", "Grow stack 1 upward from index 0 and stack 2 downward from index `N-1`", ["Split fixedly at `N/2`", "Interleave even and odd indices", "Use `A[0]` as a mutex"], v, 5),
        ],
        [
            numeric("h_so_catalan", f"How many distinct valid stack pop sequences exist when pushing `1, 2, ..., {3 + (v % 2)}` (`Catalan C_n`)?", 5 if v % 2 == 0 else 14, 9),
            select("h_so_facts", f"Select true statements about Stacks (variant {v+1}):", [("Dynamic-array stacks achieve amortized `O(1)` push by doubling capacity on overflow", True), ("Pushing at `head` in a singly linked list gives `O(1)` worst-case push and pop", True), ("`peek()` mutates `top` by decrementing it by 1", False), ("Two stacks growing toward each other in one array only overflow when `top1 + 1 == top2`", True)], v, 8),
            numeric("h_so_sum_rem", f"Empty stack: push `10, {12+v}, 5`, pop once, push `7, 1`, pop twice. What is the sum of remaining stack items?", 10 + (12 + v), 10),
        ],
    )


def step_counting(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 4 + v
    if split == "practice":
        return (
            [
                numeric("p_stc_lin", f"How many times does `sum += i` execute in `for(int i=0; i<{n*3}; i++) sum += i;`?", n * 3, 1),
                numeric("p_stc_sq", f"How many times does `c++` execute in `for(int i=0; i<{n}; i++) for(int j=0; j<{n}; j++) c++;`?", n * n, 2),
                choice("p_stc_halve", f"Roughly how many iterations run in `for(int i=n; i>=1; i/=2)` for large `n` (case {v+1})?", "floor(log2(n)) + 1", ["n / 2", "sqrt(n)", "n^2"], v, 3),
            ],
            [
                numeric("p_stc_tri", f"Count executions of `c++` in `for(int i=1; i<={n+2}; i++) for(int j=1; j<=i; j++) c++;`.", (n + 2) * (n + 3) // 2, 4),
                numeric("p_stc_sqrt", f"How many iterations execute in `for(int i=1; i*i<={49 + v * 15}; i++)`?", math.isqrt(49 + v * 15), 5),
                choice("p_stc_seq", f"If Block A takes `3n + 4` steps and Block B takes `n^2 + 2` steps sequentially (variant {v+1}), total step polynomial is:", "n^2 + 3n + 6", ["3n^3 + 4n^2", "2n^2", "n + 6"], v, 6),
            ],
            [
                numeric("p_stc_nested_log", f"Count `c++`: `for(int i=1; i<={n}; i++) for(int j=1; j<={2**(v+3)}; j*=2) c++;`.", n * (v + 4), 8),
                select("p_stc_props", f"Which statements on step counting (set {v+1}) are true?", [("Counting primitive ops inside `for(i=1;i<=n;i++) for(j=i;j<=n;j++)` yields `n(n+1)/2`", True), ("In `for(i=1;i<=n;i*=2) for(j=1;j<=i;j++)`, total inner steps sum to `< 2n` (`Theta(n)`)", True), ("`for(i=1;i<=n;i+=2)` runs `Theta(log n)` times", False), ("Sequential loops add their step counts whereas nested loops multiply (when bounds are independent)", True)], v, 9),
                numeric("p_stc_harmonic", f"Count `c++`: `for(int i=1; i<=6; i++) for(int j=i; j<=6; j+=i) c++;` (exact divisor-sum up to 6, `+{v}`).", sum(6 // i for i in range(1, 7)) + v, 10),
            ],
        )
    return (
        [
            numeric("h_stc_step3", f"How many times does the body run in `for(int i=0; i<{3*(n+1)}; i+=3)`?", n + 1, 2),
            numeric("h_stc_rect", f"Count `x++`: `for(int i=0; i<{n}; i++) for(int j=0; j<{n+2}; j++) x++;`.", n * (n + 2), 1),
            choice("h_stc_const", f"Assigning `a[0] = b[0] + 5;` has how many steps as `n` grows (case {v+1})?", "O(1) (constant)", ["O(n)", "O(log n)", "O(n^2)"], v, 3),
        ],
        [
            numeric("h_stc_log_exact", f"How many iterations run in `for(int i=1; i<={2**(v+4)}; i*=2)`?", v + 5, 4),
            numeric("h_stc_tri2", f"Count `x++`: `for(int i=0; i<{n+1}; i++) for(int j=i; j<{n+1}; j++) x++;`.", (n + 1) * (n + 2) // 2, 5),
            choice("h_stc_cubic", f"In `for(i=1;i<=n;i++) for(j=1;j<=i;j++) for(k=1;k<=j;k++)` (variant {v+1}), total steps equal:", "n(n+1)(n+2)/6", ["n^2", "n^3", "n log^2 n"], v, 6),
        ],
        [
            numeric("h_stc_3loop", f"Count `c++`: `for(int i=1;i<={n};i++) for(int j=1;j<=i;j++) for(int k=1;k<=j;k++) c++;`.", n * (n + 1) * (n + 2) // 6, 8),
            select("h_stc_facts", f"Select true statements about loop step counting (variant {v+1}):", [("A loop stepping `i *= c` (`c > 1`) executes `Theta(log n)` times", True), ("A loop stopping at `i * i <= n` executes `floor(sqrt(n))` times", True), ("`for(i=n; i>0; i=i/2)` takes `Theta(n)` iterations", False), ("For `i=1..n` with inner `j=1..n` stepping `j += i`, total inner steps are `Theta(n log n)` (Harmonic sum)", True)], v, 9),
            numeric("h_stc_geom_rev", f"Count `c++`: `for(int i={2**(v+3)}; i>=1; i/=2) for(int j=0; j<i; j++) c++;`.", 2 ** (v + 4) - 1, 10),
        ],
    )


def tree_terminology(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 7 + v * 2
    if split == "practice":
        return (
            [
                numeric("p_tt_edges", f"How many edges does any rooted tree with `{n}` nodes have (`N - 1`)?", n - 1, 1),
                choice("p_tt_leaf", f"What defines a leaf (external node) in a rooted tree (case {v+1})?", "A node with 0 children", ["A node with no parent", "The deepest node only", "Any node of degree 2"], v, 2),
                numeric("p_tt_root_depth", f"What is the depth of the root node (measuring edge count from the root, set {v+1})?", 0, 3),
            ],
            [
                numeric("p_tt_full_bin", f"In a full (strict) binary tree (every internal node has 2 children) with `{4+v}` leaves, how many total nodes exist (`2L - 1`)?", 2 * (4 + v) - 1, 5),
                numeric("p_tt_max_nodes", f"What is the maximum number of nodes in a binary tree of height `h={3+v}` (root at height 0, `2^(h+1) - 1`)?", 2 ** (4 + v) - 1, 4),
                choice("p_tt_h_vs_d", f"How do a node's depth and height differ in a rooted tree (variant {v+1})?", "Depth is edges from root down to the node; height is longest edge path from the node down to a leaf", ["Height is always larger than depth", "Depth is measured from leaves", "They are identical"], v, 6),
            ],
            [
                numeric("p_tt_kary", f"In a full `3`-ary (ternary) tree where every internal node has 3 children and there are `{3+v}` internal nodes, how many leaves exist (`(k-1)*I + 1`)?", 2 * (3 + v) + 1, 8),
                select("p_tt_props", f"Which statements on tree terminology (set {v+1}) are true?", [("There is a unique simple path between any two nodes in a tree", True), ("A binary tree of `n` nodes has `n + 1` null child pointers", True), ("A full binary tree with `k` internal nodes always has height `log2(k)`", False), ("The degree of a node in a rooted tree is its number of children", True)], v, 9),
                numeric("p_tt_deg_sum", f"In a rooted tree of `{n}` nodes, `3` nodes have 2 children and `2` have 1 child (`rest` have 0? Check consistency: `3*2 + 2*1 = 8` edges -> `n=9`!). For `{4+v}` internal nodes whose child-counts sum to `11 + v`, how many leaves exist if total nodes = `(11 + v) + 1` minus `({4+v})`?", (12 + v) - (4 + v), 10),
            ],
        )
    return (
        [
            numeric("h_tt_nodes_from_e", f"A tree has `{n+3}` edges. How many vertices does it have (`E + 1`)?", n + 4, 1),
            choice("h_tt_root", f"Which node in a rooted tree has no parent (case {v+1})?", "The root", ["Every leaf", "Any internal node", "The rightmost child"], v, 2),
            numeric("h_tt_min_h", f"What is the minimum height (edge count from root to deepest leaf) of a binary tree with `{2**(v+3)}` nodes (`floor(log2(N))`)?", v + 3, 3),
        ],
        [
            numeric("h_tt_deg2", f"In any non-empty binary tree with `{5+v}` leaves (degree 0), how many nodes have 2 children (`L - 1`)?", 4 + v, 5),
            numeric("h_tt_nulls", f"How many `NULL` child pointers exist in a linked binary tree of `{n}` nodes (`n + 1`)?", n + 1, 4),
            choice("h_tt_complete", f"What defines a COMPLETE binary tree (case {v+1})?", "All levels are completely filled except possibly the last, which is filled left to right", ["Every node has 0 or 2 children", "All leaves are at the exact same depth only", "Each node has 1 child"], v, 6),
        ],
        [
            numeric("h_tt_perfect_leaves", f"In a perfect binary tree of height `h={3+v}` (root height 0), how many leaf nodes exist (`2^h`)?", 2 ** (3 + v), 8),
            select("h_tt_facts", f"Select true tree statements (variant {v+1}):", [("In any binary tree, `n_0 = n_2 + 1` (leaves = nodes with 2 children + 1)", True), ("The height of a single-node tree (edge definition) is `0`", True), ("A complete binary tree must be a full binary tree", False), ("Subtree height of the root equals the tree height", True)], v, 9),
            numeric("h_tt_kary_total", f"In a full `4`-ary tree with `{2+v}` internal nodes, what is the total number of nodes (`4*I + 1`)?", 4 * (2 + v) + 1, 10),
        ],
    )


# Also export exact mapping by name for build_bank
SKILLS = {
    "adt_interface_vs_implementation": adt_interface_vs_implementation,
    "bubble_sort": bubble_sort,
    "case_analysis": case_analysis,
    "deque": deque,
    "disjoint_set_union": disjoint_set_union,
    "ds_classification": ds_classification,
    "insertion_sort": insertion_sort,
    "merge_sort": merge_sort,
    "priority_queue_adt": priority_queue_adt,
    "queue_operations": queue_operations,
    "quick_sort": quick_sort,
    "recursion_tracing": recursion_tracing,
    "recursion_with_explicit_stack": recursion_with_explicit_stack,
    "selection_sort": selection_sort,
    "sort_properties": sort_properties,
    "space_complexity": space_complexity,
    "stack_applications": stack_applications,
    "stack_operations": stack_operations,
    "step_counting": step_counting,
    "tree_terminology": tree_terminology,
}
