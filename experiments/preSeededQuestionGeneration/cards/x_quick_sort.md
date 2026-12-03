# Skill Card: Quick Sort (`x_quick_sort`)

Status: approved (human-verified on 2026-11-29; added Hoare partition step-by-step trace and 3-way Dutch National Flag partition code)

## [c1] Definition and Scope Boundary
Quicksort is a divide-and-conquer, in-place comparison sorting algorithm that selects a **pivot** element, **partitions** the array so elements `<= pivot` move to one side and elements `>= pivot` move to the other, and recursively sorts the two subarrays.
- **In scope**: Lomuto and Hoare partition schemes, pivot selection strategies (first/last, median-of-three, randomized), best/average/worst-case time and recursion-stack space, recurrence relations, stability, and 3-way (Dutch National Flag) partitioning for duplicates.
- **Out of scope**: Merge sort (`merge_sort`), counting/radix sort (`counting_sort`), and quickselect k-th order statistic (except where partitioning mechanics overlap).

## [c2] Recurrences, Time, and Space Complexity
- **Partition step** on `n` elements takes **Theta(n)** time and **O(1)** extra space.
- **Worst case**: pivot is always the minimum or maximum element (e.g., already sorted or reverse-sorted array with first/last pivot). Split sizes are `0` and `n - 1`:
  - Recurrence: `T(n) = T(n - 1) + Theta(n)` -> **Theta(n^2)** time.
  - Exact element-to-pivot comparisons in worst case: `(n - 1) + (n - 2) + ... + 1 = n(n - 1) / 2`.
- **Best case**: pivot splits the array into two equal halves:
  - Recurrence: `T(n) = 2T(n / 2) + Theta(n)` -> **Theta(n log n)** time.
- **Average case** (random permutation or randomized pivot): expected comparisons `~ 2 n ln n ≈ 1.386 n log2 n`, so **Theta(n log n)** expected time.
- **Auxiliary space (recursion stack)**: **O(log n)** best/average; **O(n)** worst-case (reducible to **O(log n)** worst-case stack by always recursing on the smaller partition first and tail-iterating on the larger).
- **Stability**: standard in-place quicksort is **NOT stable** because long-range swaps during partitioning can invert the relative order of equal keys.

## [c3] Canonical Partition Schemes
Lomuto partition (pivot = `a[hi]`; returns final index of pivot):
```python
def lomuto_partition(a, lo, hi):
    pivot = a[hi]
    i = lo - 1
    for j in range(lo, hi):
        if a[j] <= pivot:
            i += 1
            a[i], a[j] = a[j], a[i]
    a[i + 1], a[hi] = a[hi], a[i + 1]
    return i + 1
```
After Lomuto returns `p`, `a[p]` is in its final sorted position, and recursion calls `quicksort(a, lo, p - 1)` and `quicksort(a, p + 1, hi)`.

Hoare partition (pivot = `a[lo]`; returns split index `j`):
```python
def hoare_partition(a, lo, hi):
    pivot = a[lo]
    i, j = lo - 1, hi + 1
    while True:
        i += 1
        while a[i] < pivot:
            i += 1
        j -= 1
        while a[j] > pivot:
            j -= 1
        if i >= j:
            return j
        a[i], a[j] = a[j], a[i]
```
After Hoare returns `p`, `a[lo..p] <= pivot <= a[p+1..hi]`, but the pivot is **not guaranteed** to be at index `p`; recursion MUST call `quicksort(a, lo, p)` and `quicksort(a, p + 1, hi)`.

## [c4] Invariants and Edge Cases
- **Lomuto loop invariant**: before each iteration `j`, `a[lo..i] <= pivot`, `a[i+1..j-1] > pivot`, and `a[hi] == pivot`.
- **All-equal array**: Lomuto with `<=` places all elements on the left (`p = hi`), causing **Theta(n^2)** time! Hoare stops both pointers on equal elements and swaps, producing balanced `n/2` splits and **Theta(n log n)** time.
- **Constant-ratio split** (e.g., 90/10 split `T(n) = T(9n/10) + T(n/10) + Theta(n)`): still **Theta(n log n)** because the recursion tree has depth `log_{10/9}(n) = Theta(log n)` with at most `c*n` work per level.
- **Hoare pivot choice bug**: choosing `pivot = a[hi]` in Hoare without adjusting recursion bounds causes infinite recursion when `a[hi]` is the strict maximum (`j == hi`, so `quicksort(lo, hi)` repeats forever).

## [c5] Worked Example (Lomuto and Hoare)
**Lomuto trace**: Partition `a = [9, 3, 7, 1, 5]` with `lo = 0, hi = 4, pivot = 5`:
- Start: `i = -1`.
- `j = 0`: `a[0] = 9 > 5` (no swap).
- `j = 1`: `a[1] = 3 <= 5` -> `i = 0`, swap `a[0], a[1]` -> `[3, 9, 7, 1, 5]`.
- `j = 2`: `a[2] = 7 > 5` (no swap).
- `j = 3`: `a[3] = 1 <= 5` -> `i = 1`, swap `a[1], a[3]` -> `[3, 1, 7, 9, 5]`.
- Final swap `a[2]` and `a[4]` -> `[3, 1, 5, 9, 7]`. Return `p = 2`. Pivot `5` is at index 2 (total 3 swaps).

**Hoare trace**: Partition `a = [5, 3, 7, 1, 9]` with `lo = 0, hi = 4, pivot = a[0] = 5`:
- Pass 1: `i` stops at index `0` (`a[0] = 5 >= 5`); `j` stops at index `3` (`a[3] = 1 <= 5`). Since `i < j`, swap `a[0]` and `a[3]` -> `[1, 3, 7, 5, 9]`.
- Pass 2: `i` advances through `a[1] = 3 < 5` and stops at index `2` (`a[2] = 7 >= 5`); `j` stops at index `1` (`a[1] = 3 <= 5`). Now `i = 2 >= j = 1`, so return `j = 1` (only 1 swap; `a[0..1] = [1, 3] <= 5` and `a[2..4] = [7, 5, 9] >= 5`).

## [c6] 3-Way Partitioning and Randomized Pivot
- **3-way (Dutch National Flag) partition** splits `a[lo..hi]` into three regions around `pivot`: `a[lo..lt-1] < pivot`, `a[lt..gt] == pivot`, and `a[gt+1..hi] > pivot` in `O(n)` time:
```python
def partition_3way(a, lo, hi):
    pivot = a[lo]
    lt, i, gt = lo, lo + 1, hi
    while i <= gt:
        if a[i] < pivot:
            a[lt], a[i] = a[i], a[lt]
            lt += 1
            i += 1
        elif a[i] > pivot:
            a[i], a[gt] = a[gt], a[i]
            gt -= 1
        else:
            i += 1
    return lt, gt
```
  Arrays with `O(1)` distinct keys are sorted in **O(n)** total time.
- **Randomized quicksort** selects a uniformly random pivot in `[lo, hi]` and swaps it into the pivot position before partitioning. No fixed input triggers worst-case behavior; expected time is **O(n log n)** for every input, though the theoretical worst-case remains **O(n^2)** with vanishing probability.

## [c7] Common Student Misconceptions
1. **Thinking quicksort uses O(1) total space**: the recursion stack uses `O(log n)` average and `O(n)` worst-case space unless tail-call elimination on the larger side is used.
2. **Thinking a 99/1 split gives O(n^2) time**: any constant fraction split `alpha / (1 - alpha)` still yields `Theta(n log n)`.
3. **Using `p - 1` and `p + 1` with Hoare partition**: drops `a[p]` from sorting because Hoare does not place the pivot at `p`.
4. **Assuming randomized quicksort has O(n log n) worst-case time**: its **expected** time is `O(n log n)`, while worst-case remains `O(n^2)`.
5. **Assuming quicksort is stable**: in-place partitioning swaps non-adjacent elements and breaks equal-key order.
6. **Assuming all-equal inputs are fast in Lomuto**: Lomuto degrades to `Theta(n^2)` on all-equal arrays.

## [c8] Quick Reference Table
| Property | Best | Average | Worst |
| --- | --- | --- | --- |
| Time | `Theta(n log n)` | `Theta(n log n)` | `Theta(n^2)` |
| Comparisons (worst) | — | `~1.386 n log2 n` | `n(n - 1) / 2` |
| Stack space (naive) | `O(log n)` | `O(log n)` | `O(n)` |
| Stack space (smaller-first) | `O(log n)` | `O(log n)` | `O(log n)` |
| Stable (in-place) | No | No | No |
