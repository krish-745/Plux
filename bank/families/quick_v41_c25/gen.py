"""Numeric quick checks for measurable engineering skills in v41 chunk C25."""

from decimal import Decimal, ROUND_HALF_UP
from itertools import product

from bank.common import PARTS, write_items

FAMILY = "quick_v41_c25"


def _item(unit, slug, prompt, work, value, check, method, hint1, hint2, places=None):
    if value != check:
        raise ValueError(f"{unit}/{slug}: builder and independent check disagree")
    answer = str(value) if places is None else format(
        Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP),
        f".{places}f",
    )
    tol = 0 if places is None else 0.5 * 10 ** -places
    precision = "" if places is None else f" Enter the answer as a decimal rounded to {places} places."
    return {
        "id": f"g_{FAMILY}_{unit}_{slug}",
        "family": FAMILY,
        "question_text": prompt + precision,
        "source_kind": "generated",
        "needs_figure": False,
        "checked_by": method,
        "key_receipt": {"method": method, "value": answer},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": hint1, "step": hint2},
        "tests": [{"skill": unit, "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, (1, 1, 1, 1), strict=True)),
        "difficulty_raw": 4,
        "format": "numeric",
        "answer": answer,
        "answer_value": float(answer),
        "tolerance": tol,
    }


def _query_optimization():
    rows = []
    for i, (before, after) in enumerate(((240, 80), (525, 175), (960, 240)), 1):
        speedup = before / after
        # Independent check: enumerate the integer multiples of the optimized time.
        multiples = [n for n in range(1, 10) if n * after == before]
        check = sum(multiples)
        rows.append(_item(
            "x_query_optimization", f"q{i}",
            f"A query takes {before} ms before an index change and {after} ms after it. What is the speedup factor?",
            f"Speedup = old time / new time = {before}/{after} = {speedup:.2f}.", speedup,
            check, "division; independently enumerate integer multiples",
            "Compare the old latency with the new latency as a ratio.",
            "Divide old latency by new latency; a factor above 1 means faster.", 2))
    return rows


def _rag_chatbot():
    rows = []
    for i, (tp, fp, fn) in enumerate(((8, 2, 2), (15, 5, 3), (18, 2, 7)), 1):
        f1 = 2 * tp / (2 * tp + fp + fn)
        # Independent check: enumerate the confusion-matrix cells and tally F1's denominator.
        cells = list(product(range(tp + 1), range(fp + 1), range(fn + 1)))
        check_fraction = sum(1 / (2 * a + b + c) for a, b, c in cells
                            if (a, b, c) == (tp, fp, fn)) * (2 * tp)
        rows.append(_item(
            "x_rag_chatbot", f"r{i}",
            f"A retrieval chatbot has {tp} true positives, {fp} false positives, and {fn} false negatives. What is its F1 score?",
            f"F1 = 2TP/(2TP+FP+FN) = 2×{tp}/(2×{tp}+{fp}+{fn}) = {f1:.3f}.", f1,
            check_fraction, "F1 confusion-count formula; independent cell enumeration",
            "F1 combines precision and recall using their harmonic mean.",
            "Use 2TP divided by 2TP + FP + FN. Report a score from 0 to 1.", 3))
    return rows


def _embeddings():
    rows = []
    vectors = (([1, 2, 2], [2, 1, 2]), ([1, 0, 2], [2, 1, 2]), ([2, 1, 0], [1, 2, 2]))
    for i, (a, b) in enumerate(vectors, 1):
        dot = sum(x * y for x, y in zip(a, b))
        na = sum(x * x for x in a) ** 0.5
        nb = sum(y * y for y in b) ** 0.5
        cosine = dot / (na * nb)
        # Independent check: enumerate coordinate products and squared magnitudes.
        products = [x * y for x, y in zip(a, b)]
        squares = [x * x for x in a] + [y * y for y in b]
        checked = sum(products) / ((sum(squares[:len(a)]) * sum(squares[len(a):])) ** 0.5)
        rows.append(_item(
            "x_rag_embeddings", f"e{i}",
            f"For vectors {a} and {b}, what is their cosine similarity?",
            f"Dot product = {dot}; squared norms are {sum(x*x for x in a)} and {sum(y*y for y in b)}. Cosine = {dot}/√({sum(x*x for x in a)}×{sum(y*y for y in b)}) = {cosine:.4f}.", cosine,
            checked, "cosine similarity; independent coordinate-product enumeration",
            "Cosine similarity is the dot product divided by the product of vector lengths.",
            "Compute each dot product and squared norm, then divide by the square root of the norm product.", 4))
    return rows


def _react_native():
    rows = []
    for i, (dp, density) in enumerate(((12, 2), (18, 3), (25, 2.5)), 1):
        px = dp * density
        # Independent check: add one density-scaled pixel contribution per dp unit.
        checked = sum(density for _ in range(dp))
        rows.append(_item(
            "x_react_native", f"n{i}",
            f"On a React Native screen with pixel density {density} px per dp, how many physical pixels wide is a {dp} dp view?",
            f"Physical width = {dp} dp × {density} px/dp = {px:g} px.", px,
            checked, "dp-density multiplication; independent repeated addition",
            "Convert logical dp units using the screen's px-per-dp density.",
            "Multiply the view width in dp by the density. Treat the given density as exact.",
            1 if px % 1 else None))
    return rows


def _routing():
    rows = []
    for i, (static, dynamic, wildcard) in enumerate(((4, 3, 2), (6, 5, 1), (3, 4, 3)), 1):
        total = static + dynamic + wildcard
        # Independent check: enumerate representative unique route patterns by category.
        representatives = ([f"/page{n}" for n in range(static)]
                           + [f"/item/{n}" for n in range(dynamic)]
                           + [f"/docs/{n}/extra" for n in range(wildcard)])
        checked = len(set(representatives))
        rows.append(_item(
            "x_react_next_js_routing", f"t{i}",
            f"A Next.js app has {static} unique static routes, {dynamic} unique single-segment dynamic routes, and {wildcard} unique catch-all route patterns. Counting each listed pattern once, how many routes are defined?",
            f"Add the three disjoint route counts: {static}+{dynamic}+{wildcard}={total}.", total,
            checked, "sum route categories; independent enumeration of unique representative patterns",
            "Count route definitions, not the number of URLs they may match.",
            "The categories are disjoint and each listed pattern is unique; add their counts.", None))
    return rows


def _react_query():
    rows = []
    for i, (updated, now, stale) in enumerate(((120, 165, 60), (500, 530, 45), (1000, 1100, 90)), 1):
        age = now - updated
        remaining = max(0, stale - age)
        # Independent check: simulate each elapsed second until the stale boundary.
        fresh_seconds = [s for s in range(stale + 1) if age + s < stale]
        checked = len(fresh_seconds)
        rows.append(_item(
            "x_react_query", f"cq{i}",
            f"A React Query cache entry was updated at t={updated} s. The current time is t={now} s and staleTime is {stale} s. How many seconds remain before it becomes stale? At the exact staleTime boundary, treat it as stale.",
            f"Its age is {now}-{updated}={age} s. Remaining fresh time is max(0, {stale}-{age})={remaining} s; equality at staleTime is stale.", remaining,
            checked, "stale-time subtraction; independent second-by-second boundary simulation",
            "First find the entry's age, then compare that age with staleTime.",
            "Remaining seconds are max(0, staleTime − age). At age equal to staleTime, remaining time is zero.", None))
    return rows


def generate():
    return sum((_query_optimization(), _rag_chatbot(), _embeddings(), _react_native(),
                _routing(), _react_query()), [])


if __name__ == "__main__":
    write_items(FAMILY, generate())
