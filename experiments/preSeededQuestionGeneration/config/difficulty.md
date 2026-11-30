# Difficulty Levels (Funda 1–10 Scale)

Levels used in this seed bank: **3, 5, 7, 10**.

Funda's engine stores normalized difficulty `d = (level - 1) / 9` and maps it back via `round(1 + 9 * d)` (`prototype/api/qgen_bank.py`, `kg_row`). Each level is a prior that will be calibrated later from real student answers.

| Level | Engine `d` | `app/qgen` band | Bloom levels | Description |
| --- | --- | --- | --- | --- |
| **3** | `0.222` | `easy` | `remember`, `understand` | Recall or a single direct step using one fact, definition, or formula from the skill card. Friendly numbers, no hidden traps. |
| **5** | `0.444` | `medium` | `apply` | Two steps, a standard textbook or tutorial exercise. Straightforward application of a method or short trace. |
| **7** | `0.667` | `medium` | `analyse` | Three or more steps, a choice between two similar cases (e.g., slipping vs tipping, Lomuto vs Hoare, microtask vs macrotask), or a short non-trivial code trace. Multi-correct (`mcq_multi`) allowed here. |
| **10** | `1.000` | `hard` | `evaluate` | Edge case, invariant, worst-case construction, interleaved async/event ordering, or combined loading / composite-geometry twist. GATE 2-mark or LeetCode-hard style, still fully answerable from the skill card alone. Multi-correct (`mcq_multi`) allowed here. |

## Type Mix per Skill × Level (3 items)
1. **MCQ**: `mcq_single` by default; `mcq_multi` (`msq`) for ~1 in 4 MCQs, at levels **7** or **10** only.
2. **Numerical**: `numeric` (one numeric value, unit, tolerance, and mandatory `check_expr` so code recomputes the key). For JS/DSA: "how many times does X log", "what is the length after…", "at what index…".
3. **True/False**: `mcq_single` with `item.tf = true` and exactly 2 options (`"True"`, `"False"`), with the misconception named on the wrong option.
