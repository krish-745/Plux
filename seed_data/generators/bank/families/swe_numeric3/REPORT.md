# swe_numeric3 report

54 code-keyed items across 16 skills; numeric and MCQ formats are mixed.

| Skill | Easy | Medium | Hard |
| --- | ---: | ---: | ---: |
| array_vs_linked_list | 2 | 2 | 2 |
| binary_search | 2 | 2 | 2 |
| bst_search_insert | 2 | 2 | 2 |
| critical_section_problem | 2 | 2 | 2 |
| dynamic_binding | 2 | 2 | 2 |
| http | 2 | 2 | 2 |
| interfaces | 2 | 2 | 2 |
| singly_linked_list | 2 | 2 | 2 |
| version_control_git | 2 | 2 | 2 |
| x_sessions_and_cookies | 2 | 2 | 2 |
| x_sql_joins | 4 | 4 | 4 |
| x_sql_subqueries | 2 | 2 | 2 |
| x_testing_unit | 2 | 2 | 2 |
| x_web_security_csrf | 2 | 2 | 2 |
| x_web_security_xss | 2 | 2 | 2 |
| x_window_functions | 2 | 2 | 2 |

## Computations

- SQL: count join rows matching a subquery, or partitioned row numbers after a join; SQLite executes the queries.
- Search: construct the insertion-order BST and count visits alongside a binary search.
- Sequences: count array shifts and list predecessor traversals.
- HTTP: count requests meeting cookie path, Secure and expiry conditions.
- Dispatch: apply each referenced implementation in order.
- Git: count distinct reachable commits in a branched and merged history.
- Security: count routes satisfying both stated vulnerability conditions.
- Concurrency: enumerate legal read/write interleavings and count failing assertions.

The generator independently recomputes every key before accepting a question, including by enumerating operation permutations for concurrency. The tests check all published keys again. Difficulty bands are provisional, not calibrated against student performance.

## Not selected

web_architecture, solid_principles, software_architecture_styles, osi_tcpip_layers, oop_paradigm_pl, coupling_cohesion, cap_theorem and acid_properties were left out: their candidate descriptions did not yield a concise code-keyed numerical scenario for this family.
