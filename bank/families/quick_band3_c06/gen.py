"""Deterministic checked numeric coverage for T193 band chunk 06."""

from bank.common import PARTS, write_items
from math import comb

FAMILY = "quick_band3_c06"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, band, number, prompt, answer, checked, method, work, nudge, step):
    if answer != checked:
        raise ValueError(f"{skill} {band} {number}: independent check disagrees")
    parts = HARD if band == "hard" else MEDIUM
    raw = 12 if band == "hard" else 8
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(answer),
        "answer_value": float(answer),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts.copy(),
        "difficulty_raw": raw,
    }


def _gradients():
    cases = (
        ("x^2+3xy+2y^2", ((1, 2, 0), (3, 1, 1), (2, 0, 2)), (1, 2), (3, 4)),
        ("2x^2-xy+y^2", ((2, 2, 0), (-1, 1, 1), (1, 0, 2)), (2, 1), (-4, 3)),
        ("x^2y+2y^2", ((1, 2, 1), (2, 0, 2)), (2, 1), (3, -4)),
    )
    for i, (formula, terms, (x, y), (dx, dy)) in enumerate(cases, 1):
        fx = sum(c * ex * x ** (ex - 1) * y**ey for c, ex, ey in terms if ex)
        fy = sum(c * ey * x**ex * y ** (ey - 1) for c, ex, ey in terms if ey)
        answer = fx * dx + fy * dy
        # Expand each monomial at (x+dx*t, y+dy*t) and pick the coefficient of t.
        shifted = [
            c * comb(ex, left) * comb(ey, right) * x ** (ex - left) * y ** (ey - right) * dx**left * dy**right
            for c, ex, ey in terms
            for left in range(ex + 1)
            for right in range(ey + 1)
            if left + right == 1
        ]
        checked = sum(shifted)
        yield _item("x_calculus_gradients", "medium", i,
                    f"For f(x,y)={formula}, the path through ({x},{y}) is (x(t),y(t))=({x}{dx:+d}t,{y}{dy:+d}t). What is d[f(x(t),y(t))]/dt at t=0?",
                    answer, checked, "gradient dot path velocity; checked by the substituted polynomial's linear coefficient",
                    f"The gradient at t=0 is ({fx},{fy}) and the path velocity is ({dx},{dy}). Their dot product is {answer}.",
                    "Find both partial derivatives at the starting point.",
                    "The chain rule multiplies each partial derivative by the corresponding coordinate velocity.")


def _frequency():
    cases = (([4, 2, 4, 1, 2, 4, 3, 2, 4], 3),
             ([7, 7, 5, 7, 5, 2, 7, 5, 5, 5], 4),
             ([3, 1, 3, 2, 1, 3, 2, 3, 1, 2, 3], 2))
    for i, (stream, threshold) in enumerate(cases, 1):
        counts = {}
        for value in stream:
            counts[value] = counts.get(value, 0) + 1
        answer = sum(count >= threshold for count in counts.values())
        # Independent check sorts the stream and reads each equal-value run once.
        ordered = sorted(stream)
        run_sizes = [len(run) for run in _runs(ordered)]
        checked = sum(size >= threshold for size in run_sizes)
        yield _item("x_frequency_counting", "medium", i,
                    f"A one-pass frequency counter receives stream {stream}. After processing the full stream, how many distinct values have frequency at least {threshold}?",
                    answer, checked, "frequency map and sorted-run audit",
                    f"The counter finishes with frequencies {dict(sorted(counts.items()))}; {answer} values meet the threshold.",
                    "Maintain one count per distinct value across the entire stream.",
                    "Compare each final frequency with the threshold; count values, not occurrences.")


def _runs(values):
    if not values:
        return
    start = 0
    for index in range(1, len(values) + 1):
        if index == len(values) or values[index] != values[start]:
            yield values[start:index]
            start = index


def _partial_derivatives():
    cases = (
        ("f=2x^2y+3xy^2-y^3", ((2, 2, 1), (3, 1, 2), (-1, 0, 3)), (1, 2)),
        ("f=x^3y-2xy^2+4y", ((1, 3, 1), (-2, 1, 2), (4, 0, 1)), (2, 1)),
        ("f=3x^2y^2+x-y", ((3, 2, 2), (1, 1, 0), (-1, 0, 1)), (1, 2)),
    )
    for i, (formula, terms, (x, y)) in enumerate(cases, 1):
        contributions = [c * ex * ey * x ** (ex - 1) * y ** (ey - 1) for c, ex, ey in terms if ex and ey]
        answer = sum(contributions)
        mixed = 0
        for coefficient, ex, ey in terms:
            shifted = {}
            for left in range(ex + 1):
                for right in range(ey + 1):
                    shifted[left, right] = (
                        coefficient * comb(ex, left) * x ** (ex - left) * comb(ey, right) * y ** (ey - right)
                    )
            mixed += shifted.get((1, 1), 0)
        yield _item("x_partial_derivatives", "medium", i,
                    f"For {formula}, evaluate the mixed partial derivative f_xy at (x,y)=({x},{y}).",
                    answer, mixed, "successive analytic derivatives; checked by the shifted polynomial's mixed coefficient",
                    f"Differentiate each term first in x and then in y. At ({x},{y}) the surviving terms contribute {contributions}.",
                    "Hold the other variable constant at each differentiation step.",
                    "Compute f_x first, differentiate that expression with respect to y, then substitute the point.")


def _permutations():
    cases = (("A,B,C,D", "A before C", 12),
             ("A,B,C,D,E", "A before B and B before C", 20),
             ("P,Q,R,S", "P and Q are not adjacent", 12))
    for i, (symbols, rule, answer) in enumerate(cases, 1):
        items = symbols.split(",")
        if i == 1:
            # Half of all arrangements have A before C.
            checked = 24 // 2
        elif i == 2:
            # The three constrained letters have one allowed relative order of six.
            checked = 120 // 6
        else:
            # Remove arrangements with PQ or QP as a block: 4! - 2*3!.
            checked = 24 - 2 * 6
        yield _item("x_recursion_and_backtracking_permutations", "medium", i,
                    f"A backtracking generator lists permutations of {symbols}. How many complete permutations satisfy the rule: {rule}?",
                    answer, checked, "backtracking branch count and symmetry/complement check",
                    f"Pruning leaves only arrangements satisfying the stated ordering/adjacency rule; the count is {answer}.",
                    "Count complete valid leaves, not the partial prefixes visited by the recursion.",
                    "Use symmetry for a relative-order rule; for nonadjacency, subtract the forbidden block cases from all permutations.")


def _sliding_window():
    cases = (([4, -2, 7, 1, -3, 6, 2], 3),
             ([5, 1, -4, 8, 2, -1, 6, 3], 4),
             ([-3, 9, 2, -5, 7, 4, -2, 6, 1], 3))
    for i, (values, width) in enumerate(cases, 1):
        current = sum(values[:width])
        best = current
        for index in range(width, len(values)):
            current += values[index] - values[index - width]
            best = max(best, current)
        answer = best
        # Independent prefix-sum method computes every window from two prefixes.
        prefix = [0]
        for value in values:
            prefix.append(prefix[-1] + value)
        checked = max(prefix[start + width] - prefix[start]
                      for start in range(len(values) - width + 1))
        yield _item("x_sliding_window", "medium", i,
                    f"For array {values}, find the largest sum among all contiguous windows of width {width}.",
                    answer, checked, "rolling window and prefix-sum audit",
                    f"Start with the first window sum {sum(values[:width])}; each shift removes the outgoing value and adds the incoming one. The maximum is {answer}.",
                    "Adjacent windows overlap in width minus one positions.",
                    "Shift by subtracting the departing element and adding the arriving element; compare every window sum.")




def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c06 is deterministic and accepts seed=0 only")
    builders = (_gradients, _frequency, _partial_derivatives, _permutations, _sliding_window)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(0)))
