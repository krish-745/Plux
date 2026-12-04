# Skill Card: Binary Search (`x_binary_search`)

Status: approved (human-verified on 2026-11-29; added exact duplicate bound trace and rotated-array decision rules)

## [c1] Definition and Scope Boundary
Binary search locates a target value or boundary position in a **sorted**, random-access sequence `A[0..n-1]` by repeatedly comparing the target against the midpoint element and discarding the half that cannot contain the answer.
- **In scope**: exact search in sorted arrays, lower bound (first index `i` with `A[i] >= target`), upper bound (first index `i` with `A[i] > target`), counting occurrences (`upper_bound - lower_bound`), loop invariants, termination, midpoint overflow avoidance, and worst-case comparison counts.
- **Out of scope**: binary search on an implicit monotonic predicate over an answer range (`x_binary_search_on_answer`), binary search trees (`x_bst_insert_delete`), and ternary search.

## [c2] Complexity and Comparison Bounds
- Because each comparison halves the remaining candidate interval, an array of `n >= 1` elements requires at most `floor(log2(n)) + 1` midpoint probes to either find the target or prove it is absent.
- Time complexity: **O(log n)** worst-case and average-case; **O(1)** best-case (when the first midpoint matches).
- Space complexity: **O(1)** for the iterative implementation; **O(log n)** call-stack space for the recursive implementation.
- Random access (`O(1)` indexing) is essential: running binary search on a singly linked list still performs `O(log n)` comparisons, but finding each midpoint takes `O(n)` pointer hops, degrading total time to **O(n)**.

## [c3] Canonical Algorithms (Exact Search, Lower Bound, Upper Bound)
Iterative exact search (closed interval `[lo, hi]`):
```python
def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
```
Lower bound (half-open interval `[lo, hi)` returning first index with `arr[i] >= target`, or `len(arr)` if all elements are smaller):
```python
def lower_bound(arr, target):
    lo, hi = 0, len(arr)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo
```
For `upper_bound` (first index with `arr[i] > target`), change `arr[mid] < target` to `arr[mid] <= target`.

## [c4] Invariants, Termination, and Edge Cases
- **Closed-interval invariant** (`while lo <= hi`): if `target` exists in `arr`, then it lies in `arr[lo..hi]`. Setting `lo = mid + 1` or `hi = mid - 1` strictly shrinks `hi - lo + 1`, guaranteeing termination.
- **Half-open invariant** (`while lo < hi`): `arr[0..lo-1]` are strictly `< target` and `arr[hi..n-1]` are `>= target`. Because `lo < hi` implies `lo <= mid < hi` under floor division `lo + (hi - lo) // 2`, both `lo = mid + 1` and `hi = mid` strictly shrink `hi - lo`.
- **Midpoint overflow**: in fixed-width signed integers (e.g., 32-bit `int`), `(lo + hi) // 2` can overflow when `lo + hi > 2^31 - 1`; `lo + (hi - lo) // 2` avoids overflow.
- **Empty array (`n = 0`)**: `lo = 0, hi = -1` (exact) or `lo = 0, hi = 0` (lower bound) exits immediately without indexing `arr`.
- **Single element (`n = 1`)**: `lo = 0, hi = 0` probes `mid = 0` once.
- **Duplicates**: exact search may return any matching index, not necessarily the first or last; use `lower_bound` and `upper_bound` for first/last occurrence.

## [c5] Worked Example
**Example A (Exact search)**: Search for `target = 14` in `arr = [2, 5, 8, 12, 14, 19, 23]` (`n = 7`):
1. `lo = 0, hi = 6` -> `mid = 3`, `arr[3] = 12 < 14` -> `lo = 4`.
2. `lo = 4, hi = 6` -> `mid = 5`, `arr[5] = 19 > 14` -> `hi = 4`.
3. `lo = 4, hi = 4` -> `mid = 4`, `arr[4] = 14 == 14` -> return `4` (3 probes).
For `target = 13` (absent): step 3 has `arr[4] = 14 > 13` -> `hi = 3`; now `lo = 4 > hi = 3`, loop terminates and returns `-1`.

**Example B (Duplicates with `lower_bound` and `upper_bound`)**: Let `arr = [2, 4, 4, 4, 7, 9]` (`n = 6`) and `target = 4`:
- `lower_bound(arr, 4)`: starts `lo = 0, hi = 6` -> `mid = 3` (`arr[3] = 4 >= 4` -> `hi = 3`) -> `mid = 1` (`arr[1] = 4 >= 4` -> `hi = 1`) -> `mid = 0` (`arr[0] = 2 < 4` -> `lo = 1`). Terminates with `lo = hi = 1` (first index of `4`).
- `upper_bound(arr, 4)`: starts `lo = 0, hi = 6` -> `mid = 3` (`arr[3] = 4 <= 4` -> `lo = 4`) -> `mid = 5` (`arr[5] = 9 > 4` -> `hi = 5`) -> `mid = 4` (`arr[4] = 7 > 4` -> `hi = 4`). Terminates with `lo = hi = 4` (first index `> 4`).
- Total occurrences of `4` = `upper_bound - lower_bound = 4 - 1 = 3`; last occurrence index = `upper_bound - 1 = 3`.

## [c6] Variants and Rotated / Boundary Cases
- **Last occurrence (`<= target`)**: using upper-mid bias `mid = lo + (hi - lo + 1) // 2` with `if arr[mid] <= target: lo = mid else: hi = mid - 1`. If floor-mid is used with `lo = mid`, the loop **never terminates** when `hi == lo + 1` because `mid == lo`.
- **Frequency of `x`**: `upper_bound(arr, x) - lower_bound(arr, x)` in `O(log n)` time.
- **Rotated sorted array (distinct elements)**: at every `mid`, at least one of `arr[lo..mid]` or `arr[mid..hi]` is strictly sorted:
  - If `arr[lo] <= arr[mid]`, the left half `arr[lo..mid]` is sorted: if `arr[lo] <= target < arr[mid]`, set `hi = mid - 1`, else set `lo = mid + 1`.
  - Otherwise (`arr[lo] > arr[mid]`), the right half `arr[mid..hi]` is sorted: if `arr[mid] < target <= arr[hi]`, set `lo = mid + 1`, else set `hi = mid - 1`.
  - With duplicates where `arr[lo] == arr[mid] == arr[hi]`, neither half can be identified as sorted; shrinking `lo += 1` and `hi -= 1` degrades worst-case time to `O(n)`.

## [c7] Common Student Misconceptions
1. **Using `while lo < hi` with closed `[0, n-1]` exact search**: skips checking the final element when `lo == hi`, causing false `-1` on valid targets.
2. **Writing `hi = mid` in a `while lo <= hi` loop**: causes an infinite loop when `lo == hi == mid` and `arr[mid] > target`.
3. **Writing `lo = mid` with floor division `mid = (lo + hi) // 2`**: infinite loop when `hi = lo + 1` and the `lo = mid` branch is taken.
4. **Assuming exact binary search returns the first index of duplicates**: it returns whichever matching midpoint is hit first.
5. **Assuming binary search is `O(log n)` on a linked list**: midpoint lookup takes `O(n)` without random access.
6. **Forgetting the `+ 1` in worst-case probes**: for `n = 8`, `log2(8) = 3`, but proving absence can take `floor(log2(8)) + 1 = 4` probes (e.g., `mid = 3, 5, 6, 7`).

## [c8] Quick Reference Table
| Operation | Initial `[lo, hi]` | Loop condition | `hi` update | Return |
| --- | --- | --- | --- | --- |
| Exact search | `[0, n - 1]` | `lo <= hi` | `hi = mid - 1` | `mid` or `-1` |
| Lower bound (`>= x`) | `[0, n]` | `lo < hi` | `hi = mid` | `lo` |
| Upper bound (`> x`) | `[0, n]` | `lo < hi` | `hi = mid` | `lo` |
| Max probes (absent) | — | — | — | `floor(log2(n)) + 1` |
