---
id: note_gate_aptitude_analytical_and_spatial
title: Analytical and Spatial Reasoning
graph: cs
covers:
  - skill: x_analytical_reasoning
    w: 0.4
  - skill: x_spatial_reasoning
    w: 0.4
  - skill: x_number_sequence_patterns
    w: 0.2
sources:
  - title: GATE General Aptitude — Analytical and Spatial Aptitude Reference
    url: https://gate2025.iitr.ac.in/
    licence: "Official syllabus: cited, not quoted"
  - title: OpenStax Precalculus — Sequences and Coordinate Geometry
    url: https://openstax.org/details/books/precalculus-2e
    licence: CC BY 4.0
---

Analytical and spatial problems ask you to track constraints in order, detect rules in sequences, and picture shapes after folds, cuts, or rotations. Trying to hold all pieces in your head leads to careless slips; writing a compact coordinate or slot sketch eliminates them.

## 1. Analytical arrangements: lock fixed slots first

Whether items sit in a row, around a circle, or in a schedule, follow a fixed order:

- **Draw numbered slots** (`1, 2, 3, 4, 5`) or a clock face for circles (`top = 12`, moving clockwise). Remember that in a circle facing the centre, *left* moves clockwise and *right* moves anti-clockwise.
- **Place the tightest constraint first.** Start with absolute positions (*C sits at an end*) or adjacent pairs (*A sits immediately right of B*), then branch only when needed.
- **Check negative clues at the end.** Re-read every *"not adjacent"* or *"never before"* rule against your candidate layout before selecting an option.

## 2. Number and symbol sequences: check differences and alternating chains

When given a sequence `a1, a2, a3, a4, ...`, test patterns in order from simplest to composite:

1. **First and second differences:** Compute `a(n+1) - a(n)`. If first differences grow steadily (e.g., `+3, +5, +7, +9`), the second difference is constant (`+2`).
2. **Ratios and near-multiples:** Check `a(n+1) / a(n)`, or patterns like `× 2 + 1` or `× 3 - 2`.
3. **Interleaved sequences:** If terms jump up and down, split odd positions (`a1, a3, a5`) and even positions (`a2, a4, a6`) into two separate sequences.

## 3. Spatial folding, cuts, and rotations in words

When a problem describes paper folding or block rotation without a figure, track **coordinates** and **mirrors**:

- **Paper folding and punching:** Represent a square sheet by `[0, 1] × [0, 1]`. Folding the right half over the left half across `x = 0.5` maps any point `(x, y)` on the left half to `(1 - x, y)` on the right half when unfolded. Folding top over bottom across `y = 0.5` mirrors `(x, y)` to `(x, 1 - y)`. One punch through `k` folded layers creates `k` symmetric holes (unless it lands directly on a fold crease, where two mirrored halves fuse into one larger notch).
- **Cube nets and opposite faces:** In a cross-shaped net of six squares, faces separated by one square along a straight line become **opposite** faces when folded (`top` ↔ `bottom`, `left` ↔ `right`, `front` ↔ `back`). Opposite faces can never share an edge in any rotated view of the cube.
- **2D rotations vs. reflections:** Rotating a flat `L`-shape by `90°`, `180°`, or `270°` preserves its handedness (clockwise order of vertices stays clockwise). A mirror reflection flips handedness and cannot be matched by any rotation in the plane.

## Worked example

**Problem:** Five modules—P, Q, R, S, and T—are scheduled in slots 1 to 5.
(1) P runs immediately before Q.
(2) R runs in slot 5.
(3) T does not run in slot 1 or slot 5.
(4) S runs somewhere before P.

Which module **must** run in slot 1? And separately, if a square sheet is folded once left-over-right along its vertical centreline and then once top-over-bottom along its horizontal centreline, and a single hole is punched near the folded **bottom-left** corner `(0.2, 0.2)`, how many holes appear when completely unfolded?

**Solution:**
1. **Arrangement:** Slot 5 is fixed as `R`. The adjacent pair `(P, Q)` needs two consecutive slots among `1–4`, and `S` must precede `P`, so `(P, Q)` sits in `(2, 3)` or `(3, 4)`:
   - If `(P, Q)` is `(2, 3)`, `S` takes slot `1` and `T` takes slot `4` (`S P Q T R`).
   - If `(P, Q)` is `(3, 4)`, `S` and `T` occupy `1` and `2`; since `T` cannot sit in slot `1`, `T` takes `2` and `S` takes `1` (`S T P Q R`).
   - In **both** valid schedules, **S must run in slot 1**.
2. **Paper fold:** Two perpendicular midline folds create `4` layers (`2 × 2`). The punch at `(0.2, 0.2)` is away from both fold lines (`x = 0.5` and `y = 0.5`), so unfolding produces **4 symmetric holes**: `(0.2, 0.2)`, `(0.8, 0.2)`, `(0.2, 0.8)`, and `(0.8, 0.8)`.

## Check yourself

1. Find the next term in `3, 7, 15, 31, 63, ___`.
2. In a standard cross net of a cube, face `A` is in the centre, `B` is above `A`, `C` is below `A`, `D` is left of `A`, `E` is right of `A`, and `F` is below `C`. Which face is opposite `A`?
3. Around a circular table facing inward, `M` sits directly opposite `N`, and `P` sits immediately to the clockwise side (left) of `M`. Who sits immediately to the clockwise side of `N`?

### Answers

1. **127** — each step doubles and adds `1` (`63 × 2 + 1 = 127`), or first differences double (`+4, +8, +16, +32, +64`).
2. **F** — moving two steps down from `A` (`A → C → F`) places `F` opposite `A`.
3. **Cannot be determined from those two clues alone** — `N` is opposite `M`, so clockwise from `N` is the seat opposite `P`, which depends on who sits opposite `P` (not given).
