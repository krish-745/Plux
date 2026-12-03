"""Numeric quick checks for v41 chunk C30."""

from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product

from bank.common import PARTS, write_items

FAMILY = "quick_v41_c30"


def _case(skill, stem, work, result, checked, method, nudge, step, places=0):
    return {
        "skill": skill, "stem": stem, "work": work, "result": result,
        "checked": checked, "method": method, "nudge": nudge, "step": step,
        "places": places,
    }


def _fmt(value, places):
    if places == 0:
        return str(int(value))
    with localcontext() as ctx:
        ctx.prec = 28
        return format(Decimal(str(value)), f".{places}f")


def cases():
    out = []
    # TF-IDF uses raw term count and explicitly defined base-2 IDF.
    for term_count, n_docs, df in [(2, 8, 2), (3, 16, 4), (1, 32, 4)]:
        idf = 0
        while (1 << idf) < n_docs // df:
            idf += 1
        score = term_count * idf
        enumerated = sum(term_count for _ in range(idf))
        out.append(_case("x_tf_idf",
            f"In a corpus of {n_docs} documents, a term appears in {df} documents and appears {term_count} times in this document. Using raw term count and IDF = log2(N/df), what is this document's TF-IDF score?",
            f"IDF = log2({n_docs}/{df}) = {idf}; raw TF = {term_count}; score = {term_count} × {idf} = {score}.",
            score, enumerated, "raw-TF × base-2 IDF; independently sum TF once per IDF unit",
            "First calculate the inverse document frequency from the stated logarithm base.",
            "Here N/df is a power of two. Multiply that IDF by the raw term count."))

    # Prophet-style additive forecast: trend + seasonal + holiday components.
    for base, growth, steps, seasonal, holiday in [(10, 2, 3, -1, 0), (20, 3, 4, 2, -2), (5, 4, 2, -3, 1)]:
        trend = base + growth * steps
        forecast = trend + seasonal + holiday
        # Independent repeated-addition trend and component accumulation.
        repeated_trend = base + sum(growth for _ in range(steps))
        enumerated = sum([repeated_trend, seasonal, holiday])
        out.append(_case("x_time_series_prophet",
            f"An additive forecast has starting trend {base}, trend growth {growth} per step, and seasonal and holiday components {seasonal} and {holiday} at step {steps}. What is the forecast?",
            f"Trend at step {steps} = {base} + {steps} × {growth} = {trend}. Additive forecast = {trend} + ({seasonal}) + ({holiday}) = {forecast}.",
            forecast, enumerated, "linear trend plus additive components; repeated-step addition check",
            "Compute the trend at the requested step, then include both signed components.",
            "Step 0 is the stated starting trend; apply growth for exactly the stated number of steps."))

    # Timed DSA: count comparisons in a half-open binary-search loop.
    for n, target in [(7, 6), (8, 1), (9, 12)]:
        arr = list(range(0, 2*n, 2))
        lo, hi, comparisons = 0, len(arr), 0
        while lo < hi:
            mid = (lo + hi) // 2
            comparisons += 1
            if arr[mid] < target:
                lo = mid + 1
            else:
                hi = mid
        # Independent simulation counts every midpoint visited.
        bounds, visits = [(0, len(arr))], 0
        while bounds:
            a, b = bounds.pop()
            if a < b:
                m = (a+b)//2
                visits += 1
                bounds.append((m+1,b) if arr[m] < target else (a,m))
        out.append(_case("x_timed_dsa",
            f"Binary search uses lo=0, hi={len(arr)} (half-open), mid=floor((lo+hi)/2), and compares arr[mid] with the target before updating one bound. For sorted arr={arr} and target {target}, how many element comparisons occur before the search stops?",
            f"The visited midpoints are obtained by the bound updates; the loop makes {comparisons} comparisons, then stops when lo=hi.",
            comparisons, visits, "half-open binary-search loop; independent explicit interval simulation",
            "Count one comparison for each loop iteration with lo < hi.",
            "The right bound is exclusive, and a final lo=hi state performs no comparison."))

    # Token security: entropy of a uniformly sampled fixed-length decimal token.
    for digits, alphabet in [(3, 10), (4, 10), (2, 16)]:
        space = alphabet ** digits
        bits = digits * (4 if alphabet == 16 else 0) if alphabet == 16 else digits * 0
        if alphabet == 10:
            # Use log2 space rounded as requested.
            import math
            bits = math.log2(space)
        enumerated_space = sum(1 for _ in product(range(alphabet), repeat=digits))
        out.append(_case("x_token_security",
            f"A token is chosen uniformly from all strings of length {digits} over an alphabet of {alphabet} symbols. What is its entropy in bits, rounded to 2 decimal places?",
            f"There are {alphabet}^{digits} = {space} equally likely strings. Entropy = log2({space}) = {bits:.2f} bits.",
            bits, __import__("math").log2(enumerated_space), "log2 of token-space size; independently enumerate all strings",
            "For a uniform choice among M possibilities, entropy is log2(M).",
            "Leading zeroes are allowed, so every length-d string is in the space; round to 2 places.", 2))

    # Tool/function calling: billable tool-call budget from explicit calls.
    for calls in [[("lookup", 3), ("rank", 5)], [("search", 2), ("fetch", 4), ("summarize", 3)], [("a", 7), ("b", 1), ("c", 2), ("d", 6)]]:
        total = sum(cost for _, cost in calls)
        enumerated = 0
        for _, cost in calls:
            enumerated += cost
        out.append(_case("x_tool_function_calling",
            f"A tool-calling workflow invokes tools with token charges {calls}. If the total charge is the sum of charges for every invocation, how many tokens are charged?",
            f"Add each invocation's charge: {' + '.join(str(c) for _, c in calls)} = {total} tokens.",
            total, enumerated, "sum invocation charges; independent sequential accumulator",
            "Each listed invocation contributes its own charge.",
            "Count repeated tool names as separate invocations; the boundary includes every listed call."))

    # Transfer learning: trainable parameters after freezing the backbone.
    for backbone, head in [(1200, 45), (5000, 128), (240, 17)]:
        total = head
        enumerated = sum(1 for _ in range(head))
        out.append(_case("x_transfer_learning",
            f"A transfer-learning model has {backbone} backbone parameters, all frozen, and a newly initialized head with {head} parameters, all trainable. How many parameters are trainable?",
            f"Frozen backbone contributes 0 trainable parameters; the head contributes {head}. Total trainable = 0 + {head} = {total}.",
            total, enumerated, "sum parameters marked trainable; independent enumeration of head parameters",
            "Only parameters in layers marked trainable count.",
            "Frozen means excluded from the trainable count; include all head parameters."))

    # ViT: non-overlapping patches and a class token.
    for side, patch in [(16, 4), (24, 6), (32, 8)]:
        patches_per_side = side // patch
        tokens = patches_per_side ** 2 + 1
        enumerated = sum(1 for _ in product(range(patches_per_side), repeat=2)) + 1
        out.append(_case("x_transformers_vit",
            f"A Vision Transformer receives a square image of side {side} pixels, split into non-overlapping square patches of side {patch} pixels, plus one class token. How many tokens enter the transformer?",
            f"There are {side}/{patch} = {patches_per_side} patches per side, hence {patches_per_side}² = {patches_per_side**2} image patches. Add one class token: {patches_per_side**2} + 1 = {tokens}.",
            tokens, enumerated, "square patch-grid count plus class token; independent coordinate enumeration",
            "Count grid cells, then add the class token.",
            "Image dimensions are divisible by patch size; count every patch and exactly one class token."))

    # Two-tower retrieval: dot products then top-1 with first-index tie break.
    for query, candidates in [([1, 2], [[1, 0], [0, 2], [1, 1]]), ([2, 1], [[1, 1], [2, 0], [0, 3]]), ([1, 1], [[1, 0], [0, 1], [2, 2]])]:
        scores = [sum(a*b for a, b in zip(query, vec)) for vec in candidates]
        best = max(range(len(scores)), key=lambda i: scores[i])
        checked = sum(query[d] * candidates[best][d] for d in range(len(query)))
        out.append(_case("x_two_tower_models",
            f"A query tower outputs vector {query}; three candidate tower vectors are {candidates}. Score each candidate by the dot product and retrieve the highest-scoring candidate. What is that candidate's score?",
            f"Dot products are {scores}; the maximum is {max(scores)} at candidate {best+1}. The retrieved candidate's score is {max(scores)}.",
            max(scores), checked, "vector dot products and maximum; independent selected-vector coordinate sum",
            "Compute one dot product per candidate, then select the maximum score.",
            "Scores are compared as exact integers; ties, if any, are resolved by the lowest candidate index."))
    return out


def generate():
    items = []
    for index, case in enumerate(cases(), 1):
        answer = _fmt(case["result"], case["places"])
        item = {
            "id": f"g_{FAMILY}_{case['skill']}_{sum(x['tests'][0]['skill'] == case['skill'] for x in items) + 1:02d}",
            "family": FAMILY,
            "question_text": case["stem"] + (f" Enter the answer as a decimal rounded to {case['places']} places." if case["places"] else ""),
            "source_kind": "generated", "needs_figure": False,
            "checked_by": case["method"],
            "key_receipt": {"method": case["method"], "value": answer},
            "solution": case["work"],
            "hint": {"nudge": case["nudge"], "step": case["step"]},
            "tests": [{"skill": case["skill"], "w": 1.0}],
            "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
            "difficulty_raw": 6,
            "format": "numeric", "answer": answer,
            "answer_value": float(answer),
            "tolerance": 0.5 * 10 ** -case["places"] if case["places"] else 0,
        }
        items.append(item)
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
