# gate_numeric4 report

48 questions; each targets two skills. Each skill has six questions, two in each band. The band scores are generator heuristics, not empirical difficulty calibration.

| Skill | Easy | Medium | Hard |
| --- | ---: | ---: | ---: |
| ast_construction | 2 | 2 | 2 |
| attribute_grammars_sdd | 2 | 2 | 2 |
| binding_lifetime | 2 | 2 | 2 |
| block_structure_scope | 2 | 2 | 2 |
| buses | 2 | 2 | 2 |
| c_array_of_pointers | 2 | 2 | 2 |
| c_enums | 2 | 2 | 2 |
| c_formatted_io | 2 | 2 | 2 |
| c_pass_by_reference | 2 | 2 | 2 |
| c_pointer_array_relation | 2 | 2 | 2 |
| c_pointer_basics | 2 | 2 | 2 |
| c_struct_arrays_nesting | 2 | 2 | 2 |
| c_struct_pointers | 2 | 2 | 2 |
| cache_write_policy | 2 | 2 | 2 |
| context_switching | 2 | 2 | 2 |
| fcfs_sjf_srtf | 2 | 2 | 2 |

## Computation

- Enumerators advance after explicit values; pointer questions trace each indexed access, assignment and nested field.
- Tree size is the number of leaves plus operators; unary nodes add one each.
- Static storage persists between calls; a block declaration shadows it.
- FCFS completion time is the sum of burst times and intervening switch times.
- Hard scope questions trace static storage, shadowing and a pointer across repeated calls.
- Hard FCFS questions account for I/O return and time spent ready during context switches.
- Hard cache questions simulate LRU misses, dirty evictions and the final flush for two write policies.
- Write-through bus traffic is the number of writes to cache hits.

Each question has a code-computed integer key. The test executes 26 emitted C programs with GCC as an independent check; the test suite requires GCC on PATH. Numeric answers use zero tolerance. The fixed seed is 0.

## Not selected

The following candidates were not selected for this family; some could support computed questions but were outside the chosen scope:

- acid_properties
- backup_recovery
- bcnf
- big_omega
- big_theta
- bnf_syntax
- c_free_and_leaks
- c_pass_by_value
- c_program_structure
- c_realloc
- c_string_char_arrays
- cfg_design
- cfl_closure_properties
- chomsky_hierarchy
- church_turing_thesis
- classic_sync_problems
- clr_lalr
- cnf_gnf
- comparators
- compiler_phases
- computer_registers
- concurrency_control_locking
- control_hazards_branch_prediction
- critical_section_problem
- deadlock_conditions
- deadlock_detection_recovery
- deadlock_prevention
- dfa
- diagonalization_halting
- directory_structure
- dns
- dpda
- elementary_row_operations
- email_protocols
- equivalence_relations
- er_entities_attributes
- er_relationships_cardinality
- er_to_relational
- er_weak_entities_specialization
- error_detection
- extendible_hashing
- file_allocation_methods
- file_operations_access
- first_follow_sets
