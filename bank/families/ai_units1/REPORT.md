# ai_units1

Generated 66 questions: six per skill (two easy, two medium, two hard). Keys are computed in the generator and cross-checked by a separately structured method; `checked_by` records each pair.

| Skill | Easy | Medium | Hard | Independent checks |
| --- | ---: | ---: | ---: | --- |
| `x_prefix_sum` | 2 | 2 | 2 | Direct range sum; prefix subtraction |
| `x_kadane_s_algorithm` | 2 | 2 | 2 | Kadane recurrence; enumerate all intervals |
| `x_two_pointers` | 2 | 2 | 2 | Sorted two-pointer scan; enumerate all pairs |
| `x_sliding_window_max` | 2 | 2 | 2 | Rolling sum; recompute every window |
| `x_next_greater_element` | 2 | 2 | 2 | Monotonic stack; scan rightward from index |
| `x_monotonic_stack` | 2 | 2 | 2 | Increasing stack; enumerate all histogram intervals |
| `x_top_k` | 2 | 2 | 2 | Size-k min-heap; descending sort |
| `x_merge_k_sorted` | 2 | 2 | 2 | Heap merge; flatten and sort |
| `x_binary_search_on_answer` | 2 | 2 | 2 | Binary search over monotone feasibility; linear capacity scan |
| `x_recursion_and_backtracking_subsets` | 2 | 2 | 2 | Bitmask subset sum; separate exhaustive mask count |
| `x_fast_and_slow_pointers` | 2 | 2 | 2 | Incremental pointer rounds; recompute each round from the start |

The computed quantities are inclusive range sums, maximum subarray sums, pair counts, fixed-window maxima, next-greater values, histogram rectangle areas, kth-largest values, indexed values in merged sorted lists, minimum feasible shipping capacities, target-sum subset counts, and first pointer meeting rounds.

No skill in this batch was skipped. The remaining skills from the brief are outside this first family and have not yet been assessed; this batch alone does not reach the 121-skill goal.
