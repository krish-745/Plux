"""Numerical quick checks for segmentation, embeddings, traces and discovery."""

import math

from bank.common import PARTS, write_items

FAMILY = "quick_v41_c27"


def segmentation_cases():
    for truth, prediction in [
        ({0, 1, 3, 5}, {0, 2, 3, 5}),
        ({0, 2, 4, 6, 8}, {0, 1, 4, 6, 9}),
        ({1, 2, 3, 7, 8, 10}, {0, 2, 3, 5, 7, 10}),
    ]:
        intersection, union = truth & prediction, truth | prediction
        result = len(intersection) / len(union)
        pixels = range(max(union) + 1)
        tp = sum(p in truth and p in prediction for p in pixels)
        fp = sum(p not in truth and p in prediction for p in pixels)
        fn = sum(p in truth and p not in prediction for p in pixels)
        checked = tp / (tp + fp + fn)
        yield (
            f"A binary segmentation uses pixel ids 0 through {max(union)}. Ground-truth foreground pixels are "
            f"{sorted(truth)} and predicted foreground pixels are {sorted(prediction)}. What is intersection over union "
            "(IoU)? Give a decimal rounded to 3 places.",
            f"The intersection has {len(intersection)} pixels and the union has {len(union)}: IoU = "
            f"{len(intersection)}/{len(union)} = {result:.3f}.", result, checked,
            "set intersection/union + exhaustive pixel confusion count",
            "Compare the foreground sets; IoU measures overlap against their combined area.",
            "Count true positives, false positives and false negatives. Divide true positives by their sum.",
            "Each listed pixel is one indivisible cell. Shared foreground pixels count once; background-background pixels are outside the union.",
            "x_segmentation_u_net_mask_r_cnn")


def embedding_cases():
    for a, b in [((1, 2, 2), (2, 1, 2)), ((3, 4), (4, 3)), ((2, -1, 2), (1, 2, 2))]:
        dot = sum(x * y for x, y in zip(a, b, strict=True))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        result = dot / (norm_a * norm_b)
        # Since ||a-b||² = ||a||² + ||b||² - 2(a·b), this check avoids dot products.
        distance_squared = sum((x - y) ** 2 for x, y in zip(a, b, strict=True))
        checked = (norm_a**2 + norm_b**2 - distance_squared) / (2 * norm_a * norm_b)
        yield (
            f"Two sentence embeddings are a = {list(a)} and b = {list(b)}. Using cosine similarity (dot product "
            "divided by the product of Euclidean norms), what is their similarity? Give a decimal rounded to 3 places.",
            f"The dot product is {dot}; the norms are sqrt({sum(x*x for x in a)}) and "
            f"sqrt({sum(y*y for y in b)}). Thus cosine similarity is {dot}/({norm_a:.6f} × {norm_b:.6f}) = {result:.3f}.",
            result, checked, "normalized dot product + squared-distance cosine identity",
            "Cosine similarity compares direction; normalize by both vector lengths.",
            "Multiply corresponding coordinates and sum, then divide by sqrt(sum of squares for a) times sqrt(sum of squares for b).",
            "Use every coordinate as given, including negatives, and do not round intermediate norms.",
            "x_sentence_embeddings")


def sequence_cases():
    traces = [
        (("call", "client", "api"), ("call", "api", "cache"), ("return", "cache", "api"), ("return", "api", "client")),
        (("call", "client", "api"), ("call", "api", "auth"), ("return", "auth", "api"),
         ("call", "api", "db"), ("return", "db", "api"), ("return", "api", "client")),
        (("call", "browser", "web"), ("call", "web", "catalog"), ("call", "catalog", "stock"),
         ("return", "stock", "catalog"), ("return", "catalog", "web"), ("call", "web", "price"),
         ("return", "price", "web"), ("return", "web", "browser")),
    ]
    for events in traces:
        stack, peak, intervals, labels, depths = [], 0, [], [], []
        for index, (kind, sender, receiver) in enumerate(events):
            if kind == "call":
                stack.append((sender, receiver, index))
                labels.append(f"{sender}→{receiver}")
                peak = max(peak, len(stack))
            else:
                if not stack or stack[-1][:2] != (receiver, sender):
                    raise ValueError("return does not match latest outstanding call")
                _, _, start = stack.pop()
                intervals.append((start, index))
                labels.append(f"{sender}←{receiver}")
            depths.append(len(stack))
        if stack:
            raise ValueError("trace has unmatched calls")
        # Independent count: at each event, count call intervals open across its boundary.
        checked = max(sum(start <= point < end for start, end in intervals) for point in range(len(events)))
        yield (
            f"A synchronous sequence trace is listed in time order: {', '.join(labels)}. What is the maximum number "
            "of calls simultaneously awaiting return? A call becomes active after its call arrow and inactive after its matching return.",
            f"The outstanding-call depths after each event are {depths}; their maximum is {peak}.", peak, checked,
            "call-stack replay + overlapping call intervals",
            "Track calls that have started but have not returned.",
            "Push at each call and pop at its matching return; record the largest stack size.",
            "Returns match the most recent outstanding synchronous call (last in, first out). Lifelines and activation bars are not counted.",
            "x_sequence_diagrams")


def discovery_cases():
    registries = [
        ([('api', 'a1', 'east', True), ('api', 'a2', 'east', True), ('api', 'a3', 'west', True), ('db', 'd1', 'east', True)], 'api', 'east'),
        ([('worker', 'w1', 'blue', True), ('worker', 'w2', 'blue', False), ('worker', 'w3', 'blue', True),
          ('worker', 'w3', 'blue', True), ('worker', 'w4', 'green', True)], 'worker', 'blue'),
        ([('search', 's1', 'zone-1', True), ('search', 's2', 'zone-1', False), ('search', 's3', 'zone-2', True),
          ('search', 's4', 'zone-1', True), ('cache', 'c1', 'zone-1', True)], 'search', 'zone-1'),
    ]
    for entries, service, zone in registries:
        eligible = {instance for name, instance, region, healthy in entries
                    if name == service and region == zone and healthy}
        result = len(eligible)
        unique_ids = {row[1] for row in entries}
        checked = sum(any(name == service and instance == candidate and region == zone and healthy
                          for name, instance, region, healthy in entries) for candidate in unique_ids)
        description = "; ".join(f"({n}, {i}, {z}, {'healthy' if h else 'unhealthy'})" for n, i, z, h in entries)
        yield (
            f"A service registry contains records {description}. A client discovers service '{service}' in zone '{zone}'. "
            "How many distinct healthy instances are eligible? Service and zone must match exactly.",
            f"The eligible instance IDs are {sorted(eligible)}, so the count is {result}.", result, checked,
            "registry filter and unique IDs + identifier-by-identifier eligibility enumeration",
            "Filter by both requested service and zone, then remove unhealthy entries.",
            "Count distinct instance IDs satisfying every filter; duplicate registry records do not add instances.",
            "Service and zone comparisons are exact; healthy entries qualify, unhealthy entries do not, and duplicate IDs count once.",
            "x_service_discovery")


BUILDERS = (segmentation_cases, embedding_cases, sequence_cases, discovery_cases)


def generate():
    items = []
    for number, case in enumerate((case for builder in BUILDERS for case in builder()), start=1):
        prompt, work, result, checked, method, nudge, step, boundary, skill = case
        if abs(result - checked) > 1e-12:
            raise ValueError(f"independent calculation disagrees for {skill}: {prompt}")
        decimal = isinstance(result, float)
        answer = f"{result:.3f}" if decimal else str(result)
        parts = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
        items.append({
            "id": f"g_{FAMILY}_{number:03d}", "family": FAMILY, "format": "numeric",
            "question_text": prompt, "source_kind": "generated", "needs_figure": False,
            "checked_by": method, "key_receipt": {"method": method, "value": answer},
            "solution": f"{work} Boundary convention: {boundary}",
            "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": parts, "difficulty_raw": sum(parts.values()),
            "answer": answer, "answer_value": float(answer), "tolerance": 0.0005 if decimal else 0,
        })
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
