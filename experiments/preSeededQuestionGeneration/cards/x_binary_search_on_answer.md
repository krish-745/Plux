# Skill Card: Binary Search on Answer (`x_binary_search_on_answer`)

Status: approved (human-verified on 2026-11-29; added integer ceiling formula and max-min Aggressive Cows worked trace)

## [c1] Definition and Scope Boundary
Binary search on the answer (parametric search) finds the optimal value `x*` in an ordered candidate space `[lo, hi]` by testing a **monotonic feasibility predicate** `P(x)` rather than searching for an element stored in an array.
- **In scope**: identifying monotonicity (`FFF...TTT` or `TTT...FFF`), choosing tight search bounds `[lo, hi]`, writing `O(n)` greedy/linear feasibility checks, minimizing a maximum (min-max) or maximizing a minimum (max-min), continuous-domain binary search (fixed iterations or epsilon), and total complexity `O(T(n) log R)`.
- **Out of scope**: searching a static sorted array (`x_binary_search`), non-monotonic unimodal optimization (ternary search), and dynamic programming over partitions.

## [c2] Monotonicity and Complexity
- A predicate `P(x)` is **monotone non-decreasing** if `P(x) == True` implies `P(y) == True` for all `y > x` (pattern `F, F, ..., F, T, T, ..., T`). Here we seek the **minimum** feasible `x` (first `T`).
- A predicate `P(x)` is **monotone non-increasing** if `P(x) == True` implies `P(y) == True` for all `y < x` (pattern `T, T, ..., T, F, F, ..., F`). Here we seek the **maximum** feasible `x` (last `T`).
- If `R = hi - lo + 1` is the size of the integer answer space and evaluating `P(mid)` takes `O(f(n))` time, total time is **O(f(n) * ceil(log2(R)))**.

## [c3] Canonical Templates
Minimize feasible `x` (`FFF...TTT`, first `T`):
```python
lo, hi = min_possible, max_possible
while lo < hi:
    mid = lo + (hi - lo) // 2
    if feasible(mid):
        hi = mid          # mid works; try smaller
    else:
        lo = mid + 1      # mid fails; must go larger
return lo
```
Maximize feasible `x` (`TTT...FFF`, last `T`):
```python
lo, hi = min_possible, max_possible
while lo < hi:
    mid = lo + (hi - lo + 1) // 2   # upper mid avoids infinite loop
    if feasible(mid):
        lo = mid          # mid works; try larger
    else:
        hi = mid - 1      # mid fails; must go smaller
return lo
```

## [c4] Bounds, Invariants, and Edge Cases
- **Bounds must bracket the true optimum**:
  - Ship-capacity / painter's partition (split array into `<= k` contiguous subarrays minimizing max sum): `lo = max(weights)`, `hi = sum(weights)`. Setting `lo = 0` or `lo = min(weights)` fails unless `feasible` explicitly rejects `mid < max(weights)`.
  - Aggressive cows / max-min distance (`k` items on sorted positions `pos`): `lo = 0` (or min adjacent gap), `hi = pos[-1] - pos[0]`.
  - Koko eating speed (finish piles in `<= h` hours): `lo = 1` (never `0`, avoiding division by zero), `hi = max(piles)`. The hours needed for a single pile `p` at rate `k` is `ceil(p / k) = (p + k - 1) // k` in exact integer arithmetic.
- **Upper-mid rule**: whenever the feasible branch sets `lo = mid`, `mid` MUST round up (`lo + (hi - lo + 1) // 2`); otherwise `hi == lo + 1` causes `mid == lo` and an infinite loop.
- **No feasible answer**: if `P(hi)` can be false (in `FFF...TTT`), verify `feasible(lo)` after the loop or initialize `hi = max_possible + 1`.

## [c5] Worked Example
**Example A (Minimize max, `FFF...TTT`)**: Ship packages `w = [3, 2, 2, 4, 1, 4]` in order within `D = 3` days. Find minimum capacity.
- Bounds: `lo = max(w) = 4`, `hi = sum(w) = 16`.
- `mid = 10`: `[3,2,2]=7`, `[4,1,4]=9` -> 2 days `<= 3` (feasible) -> `hi = 10`.
- `mid = 7`: `[3,2,2]=7`, `[4,1]=5`, `[4]=4` -> 3 days `<= 3` (feasible) -> `hi = 7`.
- `mid = 5`: `[3,2]=5`, `[2]=2`, `[4,1]=5`, `[4]=4` -> 4 days `> 3` (infeasible) -> `lo = 6`.
- `mid = 6`: `[3,2]=5`, `[2,4]=6`, `[1,4]=5` -> 3 days `<= 3` (feasible) -> `hi = 6`.
- Loop ends with `lo = hi = 6`. Minimum capacity is `6`.

**Example B (Maximize min, `TTT...FFF`)**: Place `k = 3` routers along sorted positions `pos = [1, 2, 4, 8, 9]` to maximize the minimum distance `d` between any two placed routers.
- Greedy check `feasible(d)`: place first router at `pos[0] = 1`, then greedily place the next router at the first `pos[i]` with `pos[i] - last >= d`; return `count >= 3`.
- Bounds: `lo = 1`, `hi = pos[-1] - pos[0] = 8`, using upper mid `mid = lo + (hi - lo + 1) // 2`.
- `mid = 1 + (8 - 1 + 1) // 2 = 5`: placed at `[1, 8]` (only 2 routers `< 3`, infeasible) -> `hi = 4`.
- `mid = 1 + (4 - 1 + 1) // 2 = 3`: placed at `[1, 4, 8]` (3 routers `>= 3`, feasible) -> `lo = 3`.
- `mid = 3 + (4 - 3 + 1) // 2 = 4`: placed at `[1, 8]` (2 routers `< 3`, infeasible) -> `hi = 3`.
- Loop ends with `lo = hi = 3`. Maximum minimum distance is `3`.

## [c6] Continuous-Domain Binary Search and Complexity Nuances
- For real-valued answers in `[lo, hi]` with tolerance `eps`: after `k` iterations, interval width is `(hi - lo) / 2^k`.
- Using a **fixed iteration count** (e.g., `k = 60` to `100` for IEEE-754 double precision) avoids infinite loops caused by floating-point ulp precision limits when `hi - lo < eps` can never become false for large magnitudes.
- Beware non-monotonic predicates: if a problem asks whether an **exact** sum `S` is achievable (subset sum), `P(x)` is NOT monotonic, so binary search on the answer does not apply.

## [c7] Common Student Misconceptions
1. **Using floor-mid with `lo = mid` in max-min problems**: loops forever when `hi = lo + 1`.
2. **Setting `lo = 0` when `feasible(mid)` divides by `mid`**: triggers ZeroDivisionError.
3. **Setting `lo = min(weights)` instead of `max(weights)` in partition problems**: lets a single element exceed capacity unless checked inside `feasible`.
4. **Confusing `O(n log n)` with `O(n log(sum))`**: the logarithm is over the **answer range** `R`, not the array length `n`.
5. **Applying binary search on answer when the predicate is non-monotonic**: gives wrong results whenever `P(x)` oscillates.
6. **Sorting input when order must be preserved**: e.g., shipping packages in order forbids sorting the array before checking feasibility.

## [c8] Quick Reference Table
| Problem pattern | Predicate shape | Mid formula | True branch | False branch |
| --- | --- | --- | --- | --- |
| Minimize max (`first T`) | `F F ... F T T` | `lo + (hi - lo) // 2` | `hi = mid` | `lo = mid + 1` |
| Maximize min (`last T`) | `T T ... T F F` | `lo + (hi - lo + 1) // 2` | `lo = mid` | `hi = mid - 1` |
| Real-valued `[lo, hi]` | Monotonic on `R` | `(lo + hi) / 2` | Fixed `k` iterations | Width `(hi - lo) / 2^k` |
