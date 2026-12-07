# gate_numeric2 report

Seed 0 produces 125 items: 112 numeric and 13 MCQ. Every skill has at least two items in each band.

| Skill | Easy | Medium | Hard |
| --- | ---: | ---: | ---: |
| bubble_sort | 2 | 6 | 2 |
| c_operator_precedence | 2 | 2 | 2 |
| c_pointer_arithmetic | 2 | 2 | 2 |
| c_switch | 2 | 2 | 2 |
| cache_mapping | 2 | 5 | 2 |
| cache_replacement | 2 | 4 | 2 |
| cayley_hamilton | 2 | 2 | 4 |
| central_tendency_variability | 2 | 6 | 2 |
| circular_queue | 2 | 2 | 2 |
| contiguous_allocation | 2 | 2 | 2 |
| data_hazards_forwarding | 2 | 2 | 4 |
| delay_throughput | 2 | 2 | 4 |
| demand_paging | 2 | 2 | 4 |
| dfa_minimization | 2 | 2 | 2 |
| disk_scheduling | 2 | 2 | 2 |
| disk_structure | 2 | 2 | 4 |
| distance_vector_routing | 2 | 2 | 2 |

The generator assigns difficulty parts (1,1,1,1), (2,2,2,2), or (3,3,3,3) by template level. These are provisional template-based ratings, not calibrated student difficulty; the hard band includes some short exercises. Review and recalibration against learner results remain necessary.

Cache placement uses block = address // block size, set = block mod sets, and tag = block // sets. Replacement and page faults use a frame trace. Disk movement sums absolute differences of adjacent head positions. Disk access adds seek, average half-rotation and transfer time; capacity multiplies the geometry. Effective access time weights fault and no-fault times. Hole selection uses the stated fit rule. Pipeline time is instructions + 4 + stalls, including load-use stalls. Bubble sort and queue positions are traced; C outputs follow the snippets. DFA states are compared by their accepting behavior. Cayley-Hamilton uses A^2 - tr(A)A + det(A)I = 0. Population variance divides squared deviations by n. Network delay uses size/rate and distance/speed; stop-and-wait divides payload by a transmission plus round-trip propagation, and distance vectors take the minimum neighbor path.

The tests independently re-solve every generated key from the stem, check the schema and per-skill spread, and rerun the writer against the checked-in bytes. The examples use a bounded set of templates and small clean inputs; they do not cover every possible topology, C expression, DFA or replacement trace.
