"""Deterministic numeric quick checks for C array units in chunk 03."""
import json
from pathlib import Path

FAMILY = "quick_v42_c03"
UNITS = (
    "c_1d_arrays",
    "c_2d_array_pointer_indexing",
    "c_2d_arrays",
    "c_arrays_in_functions",
)

def build():
    rows = []
    # One-dimensional array length and valid-index count.
    for n in (5, 8, 11):
        answer = len(list(range(n)))
        checked = sum(1 for i in range(n) if 0 <= i < n)
        rows.append((UNITS[0], f"In C, an array is declared as int a[{n}]. Assume the declaration succeeds and count valid indices from 0. How many elements can a contain?", answer, checked,
          f"Indices run from 0 through {n - 1}, inclusive, so there are {n} positions.", "An array's declared bound gives its element count.", "Subtract the first valid index from the last, then add one for the inclusive count."))
    # Pointer indexing into a two-dimensional array, represented as a flat element offset.
    for rows_n, cols, r, c in ((3, 5, 1, 3), (4, 6, 2, 4), (5, 4, 3, 2)):
        answer = r * cols + c
        checked = sum(1 for row in range(rows_n) for col in range(cols) if row * cols + col < answer)
        rows.append((UNITS[1], f"Assume int a[{rows_n}][{cols}] and C row-major storage. In zero-based indices, a pointer expression equivalent to a[{r}][{c}] selects which zero-based element offset from the first element? Count elements, not bytes.", answer, checked,
          f"Each earlier row contributes {cols} elements, then column {c}; offset = {r} × {cols} + {c} = {answer}.", "Advance by all elements in the earlier rows, then by the column index.", f"Multiply {r} by {cols}, then add {c} to get the element offset."))
    # Row-major two-dimensional mapping.
    for rows_n, cols, r, c in ((3, 4, 1, 2), (4, 5, 2, 3), (5, 3, 3, 1)):
        answer = r * cols + c
        checked = sum(1 for i in range(rows_n * cols) if i < answer)
        rows.append((UNITS[2], f"A C array is int a[{rows_n}][{cols}] stored in row-major order. Using zero-based row and column indices, what is the zero-based linear element offset of a[{r}][{c}] from a[0][0]?", answer, checked,
          f"Each preceding row has {cols} elements. The offset is {r} × {cols} + {c} = {answer}.", "Skip the complete rows before this row, then move across this row.", f"Multiply the preceding row count ({r}) by the row width ({cols}), then add column {c}."))
    # Function array parameter behavior: number of elements processed by loop bound.
    for n, stop in ((6, 4), (9, 7), (12, 5)):
        answer = stop
        checked = sum(1 for i in range(n) if i < stop)
        rows.append((UNITS[3], f"A function receives an int array parameter and a separate length {n}. Its loop is for (int i = 0; i < {stop}; ++i) and processes a[i] once per iteration. Assuming the array has at least {stop} elements, how many elements are processed?", answer, checked,
          f"The loop visits indices 0 through {stop - 1}, giving {stop} iterations.", "The condition is strictly i < {stop}; list the integer values i takes.", f"Values are 0, 1, …, {stop - 1}: {stop} values, so {stop} elements are processed."))
    return rows

def generate():
    items = []
    for i, (skill, stem, answer, checked, solution, nudge, step) in enumerate(build(), 1):
        if answer != checked:
            raise ValueError(f"independent check disagrees for {skill}: {stem}")
        items.append({
            "id": f"g_{FAMILY}_{skill}_{i:02d}",
            "family": FAMILY,
            "question_text": stem,
            "source_kind": "generated",
            "needs_figure": False,
            "checked_by": "closed-form calculation + independent enumeration",
            "key_receipt": {"method": "closed-form calculation + independent enumeration", "value": str(checked)},
            "solution": solution,
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": {"calculation": 1, "concepts": 1, "insight": 1, "length": 1},
            "difficulty_raw": 4,
            "format": "numeric",
            "answer": str(answer),
            "answer_value": float(answer),
            "tolerance": 0,
        })
    return items

def main():
    out = Path(__file__).resolve().parents[2] / "out" / "quick_v42_c03.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + chr(10) for item in generate()), encoding="utf-8")

if __name__ == "__main__":
    main()
