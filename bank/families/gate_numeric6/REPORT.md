# `gate_numeric6` Family Report

## Summary
- **Family:** `gate_numeric6` (CS knowledge graph)
- **Generator:** [generate.py](file:///C:/Users/rahul/Downloads/funda-41-ainum/bank/families/gate_numeric6/generate.py)
- **Output:** `bank/out/gate_numeric6.jsonl`
- **Total items:** 120 (60 `numeric`, 60 `mcq`) across 20 skills (6 items per skill: 2 `easy`, 2 `medium`, 2 `hard`).
- **Deterministic seed:** `0`

## Counts per Skill and Band

| Skill ID | Easy | Medium | Hard | Total | Formulas / Topics |
| --- | --- | --- | --- | --- | --- |
| `x_tcp_ip` | 2 | 2 | 2 | 6 | CIDR usable hosts $2^{32-p}-2$; TCP window/RTT throughput; IPv4 fragmentation count (8-byte alignment) |
| `x_pointers_and_memory` | 2 | 2 | 2 | 6 | Array byte offset; C pointer arithmetic; 2D row-major address calculation |
| `x_numerical_aptitude` | 2 | 2 | 2 | 6 | Successive percentage discounts; 2-year CI - SI = $P(r/100)^2$; pipes & cisterns net rate |
| `x_merge_lists` | 2 | 2 | 2 | 6 | Worst-case merge comparisons $m+n-1$; $k$-th merged element; optimal 2-way merge pattern cost |
| `x_memory_management` | 2 | 2 | 2 | 6 | VPN bit count; single-level page table size in KB; 2-level page table memory |
| `x_data_interpretation` | 2 | 2 | 2 | 6 | Category percentage share; year-over-year percentage growth; multi-quarter department revenue ratio |
| `x_concurrency_semaphores` | 2 | 2 | 2 | 6 | Counting semaphore value after P/V; blocked process count; bounded-buffer `empty` semaphore |
| `x_calculus_derivatives` | 2 | 2 | 2 | 6 | Cubic derivative $f'(x_0)$; quotient rule derivative; positive critical point |
| `x_bst_insert_delete` | 2 | 2 | 2 | 6 | Minimum BST height $\lfloor\log_2 n\rfloor$; Catalan number $C_n$; sum of BST leaf values after insertion |
| `x_b_tree_indexes` | 2 | 2 | 2 | 6 | Max keys $m-1$; internal node order $p = \lfloor(B+K)/(P+K)\rfloor$; max keys $m^{h+1}-1$ |
| `x_1d_2d_dp` | 2 | 2 | 2 | 6 | Climbing stairs 1D DP; 0/1 Knapsack max value; Longest Common Subsequence (LCS) length |
| `vertex_edge_connectivity` | 2 | 2 | 2 | 6 | $\lambda(K_n) = n-1$; $\lambda$ of joined cliques; exact bridge count on 6-vertex graph |
| `vertex_colouring` | 2 | 2 | 2 | 6 | Cycle $\chi(C_n)$; wheel graph chromatic number; exact $\chi(G)$ by backtracking |
| `udp` | 2 | 2 | 2 | 6 | UDP payload length $-8$; max unfragmented UDP payload over IPv4 MTU; 16-bit one's-complement checksum |
| `tree_terminology` | 2 | 2 | 2 | 6 | Full binary tree leaves $I+1$; full $k$-ary tree leaves $(k-1)I+1$; total nodes from leaf count |
| `tree_from_traversals` | 2 | 2 | 2 | 6 | Left subtree size from pre+in; leaf sum from pre+in; preorder element from post+in |
| `topological_sort` | 2 | 2 | 2 | 6 | Topo sorts of 2 chains $\binom{a+b}{a}$; exact topo sort count of 4-DAG; Kahn min-heap topo checksum |
| `tokens_lexemes_patterns` | 2 | 2 | 2 | 6 | C maximal-munch token count; greedy longest-match token count; compound-operator tokenization |
| `tlb` | 2 | 2 | 2 | 6 | 1-level TLB EAT; solving for required TLB hit ratio $h$; 2-level page table TLB EAT |
| `three_address_code` | 2 | 2 | 2 | 6 | Binary-op 3AC count; CSE-reduced 3AC count; minimum reusable temporaries |
| **Total** | **40** | **40** | **40** | **120** | — |

## Candidate Skills Left Out (20 of 40)
The following candidate skills were excluded because they are primarily conceptual/recall-oriented, diagram-based, or open-ended proof/construction topics:
- `x_spatial_reasoning`: figure/visual reasoning (bank items are text-only, no figures).
- `x_race_conditions`: qualitative interleaving/concurrency hazard analysis.
- `x_processes_and_threads`: conceptual OS state/resource sharing recall.
- `x_osi_model`: 7-layer taxonomy/recall.
- `x_normalization_1nf_bcnf`: relational schema decomposition / normal-form classification.
- `x_memoization_vs_tabulation`: conceptual DP comparison.
- `x_locks_and_mutexes`: conceptual synchronization semantics.
- `x_indexing_and_transactions_locking`: concurrency-control protocol semantics (2PL/deadlock recall).
- `x_http_https`: protocol/status-code/TLS recall.
- `x_er_modelling`: entity-relationship diagramming/cardinality design.
- `x_concurrency_multithreading`: conceptual thread lifecycle/safety.
- `x_computer_networks_dns`: DNS resolution hierarchy recall.
- `x_analytical_reasoning`: open-ended puzzle/logic-grid setups.
- `unrestricted_grammars`: formal language theory proofs/constructions.
- `universal_tm`: theoretical computability/decidability recall.
- `type_checking`: language-specific type-system rules.
- `turing_machine_basics`: TM state-transition table design.
- `translation_schemes`: syntax-directed translation / backpatching attribute grammars.
- `tm_variants`: theoretical equivalence of multi-tape/NTM models.
- `tm_enumerators`: formal language enumerator theory.
