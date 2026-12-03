"""Numeric quick checks for eight v41 units in chunk C20."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

from bank.common import PARTS, write_items
from kg.gates.g1_shape import check as g1_check


FAMILY = "quick_v41_c20"
CASES = {
    "x_model_serving_torchserve": [
        # (requests, workers, max batch, seconds per dispatched batch)
        (96, 4, 8, 0.25),
        (75, 3, 5, 0.4),
        (50, 2, 4, 0.5),
    ],
    "x_model_serving_triton": [
        # (queued requests, max batch)
        (9, 4), (13, 5), (17, 6),
    ],
    "x_multi_agent_systems": [
        # (serial fraction, parallel workers)
        (0.2, 4), (0.35, 5), (0.1, 2),
    ],
    "x_multimodal_clip": [
        ((1, 2, 2), (2, 0, 1)),
        ((1, 0, 1), (0, 2, 2)),
        ((2, 1, 0), (1, 1, 2)),
    ],
    "x_multimodal_ocr": [
        ("VISIONAI", "VIS10NAI"),
        ("DOCUMENT", "DOCUMFNT"),
        ("READTEXT", "READTEXX"),
    ],
    "x_news_feed": [
        # (relevance, freshness, popularity), all normalized to [0, 1]
        (0.8, 0.5, 0.9), (0.6, 1.0, 0.4), (1.0, 0.2, 0.5),
    ],
    "x_nlp_tasks_classification": [
        # (true positives, false positives, false negatives)
        (18, 3, 6), (24, 8, 4), (7, 1, 5),
    ],
    "x_nlp_tasks_summarization": [
        # (reference tokens, candidate tokens)
        (("a", "small", "red", "bird"), ("small", "red", "bird", "flies")),
        (("models", "learn", "from", "data"), ("models", "learn", "fast")),
        (("the", "system", "summarizes", "text", "well"),
         ("system", "summarizes", "text", "clearly")),
    ],
}


def _rounded(value, places):
    quantum = Decimal(1).scaleb(-places)
    return Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)


def _case(skill, values):
    """Return (computed key, independent check, stem, worked solution, hint rungs)."""
    if skill == "x_model_serving_torchserve":
        requests, workers, batch, seconds = values
        key = requests / (max((n + batch - 1) // batch for n in [requests // workers + (i < requests % workers) for i in range(workers)]) * seconds)
        # Independent event simulation: assign requests round-robin and simulate
        # each worker's batch count; concurrent workers finish at the maximum time.
        assigned = [0] * workers
        for request_index in range(requests):
            assigned[request_index % workers] += 1
        worker_batches = [(n + batch - 1) // batch for n in assigned]
        checked = requests / (max(worker_batches) * seconds)
        stem = (f"A TorchServe deployment has {requests} requests all available initially and assigns them cyclically "
                f"to {workers} workers. Workers start concurrently. Each worker immediately dispatches full batches "
                f"of {batch} assigned requests, followed by at most one short final batch if needed; every dispatched "
                f"batch takes {seconds:g} seconds and batches on a worker run sequentially. A short final batch takes "
                "a full batch interval. What is aggregate wall-clock throughput in requests per second, rounded to "
                "2 decimal places?")
        work = (f"Round-robin assignment gives {assigned} requests per worker and batch counts {worker_batches}. "
                f"Concurrent workers finish after max{tuple(worker_batches)} × {seconds:g} = "
                f"{max(worker_batches) * seconds:.2f} seconds; throughput is {requests}/{max(worker_batches) * seconds:g} "
                f"= {key:.2f} requests/s. The independent event simulation yields the same maximum worker time.")
        hints = ("Distribute requests across workers and count each worker's batch intervals, including a partial last batch.",
                 "Workers run concurrently: divide completed requests by the slowest worker's elapsed batch time.")
    elif skill == "x_model_serving_triton":
        requests, capacity = values
        key = (requests + capacity - 1) // capacity
        # A queue-drain simulation removes up to capacity items until empty.
        queue = list(range(requests))
        dispatched = 0
        while queue:
            queue = queue[capacity:]
            dispatched += 1
        checked = dispatched
        stem = (f"A Triton dynamic-batching queue is closed with all {requests} requests already queued in FIFO order. "
                f"The dispatcher immediately emits a full batch whenever at least {capacity} requests are queued; "
                f"after the queue is drained of full batches, it emits the remaining short batch once, if any. "
                "No arrivals or timeout behavior affect dispatch. How many batches are dispatched, rounded to "
                "2 decimal places?")
        work = (f"Ceiling division gives ceil({requests}/{capacity}) = {key} batches. Draining the FIFO queue "
                f"{capacity} requests at a time also produces {checked} batches.")
        hints = ("A partially filled final batch still counts as a dispatched batch.",
                 "Use ceiling division, or repeatedly remove up to the maximum batch size until the queue is empty.")
    elif skill == "x_multi_agent_systems":
        serial, workers = values
        key = 1 / (serial + (1 - serial) / workers)
        # Independent time-budget calculation for one unit of total work.
        serial_time = serial
        parallel_time = (1 - serial) / workers
        checked = 1 / (serial_time + parallel_time)
        stem = (f"A multi-agent workload has serial fraction {serial:g}; the remaining work is perfectly parallel "
                f"across {workers} agents, with no communication overhead. By Amdahl's law, what is the speedup "
                "over one agent, rounded to 3 decimal places? Assume all work completes and include the serial portion.")
        work = (f"Serial time is {serial:g} of the baseline; parallel time is (1 − {serial:g})/{workers} = "
                f"{parallel_time:.6f}. The normalized parallel runtime is {serial_time:.6f} + {parallel_time:.6f}; "
                f"speedup is 1/runtime = {key:.3f}.")
        hints = ("Separate the work into a serial share and an evenly divided parallel share.",
                 "Add serial time to parallel time, then divide baseline time 1 by that total.")
    elif skill == "x_multimodal_clip":
        image, text = values
        dot = sum(a * b for a, b in zip(image, text))
        image_norm = sum(a * a for a in image) ** 0.5
        text_norm = sum(b * b for b in text) ** 0.5
        key = dot / (image_norm * text_norm)
        # Independent cosine check from squared Euclidean norms and dot product.
        checked_dot = image[0] * text[0] + image[1] * text[1] + image[2] * text[2]
        checked = checked_dot / ((sum(x*x for x in image) * sum(y*y for y in text)) ** 0.5)
        stem = (f"A CLIP image embedding is {list(image)} and a text embedding is {list(text)}. "
                "Compute their cosine similarity (dot product divided by the product of Euclidean norms), "
                "rounded to 3 decimal places. Use the supplied vectors exactly; no normalization other than cosine is needed.")
        work = (f"Dot product = {dot}; squared norms are {sum(x*x for x in image)} and {sum(y*y for y in text)}. "
                f"Thus cosine similarity = {dot}/√({sum(x*x for x in image)}×{sum(y*y for y in text)}) "
                f"= {key:.3f}.")
        hints = ("Cosine similarity uses the dot product and both vector lengths.",
                 "Square and sum each vector's coordinates, take both square roots, and divide the dot product by their product.")
    elif skill == "x_multimodal_ocr":
        reference, candidate = values
        errors = sum(a != b for a, b in zip(reference, candidate))
        key = 100 * errors / len(reference)
        # The supplied strings have equal length; independently count the differing positions.
        mismatch_positions = [index for index in range(len(reference)) if reference[index] != candidate[index]]
        checked = 100 * len(mismatch_positions) / len(reference)
        stem = (f"An OCR system returns “{candidate}” for reference text “{reference}”. Both strings have the same "
                f"number of characters and are compared position by position; there are no insertions or deletions. "
                f"What is character error rate as a percent, rounded to 2 decimal places? Divide substitutions by "
                "the reference character count.")
        work = (f"There are {errors} substituted characters among {len(reference)} reference characters, so "
                f"CER = {errors}/{len(reference)} × 100% = {key:.2f}%. The independently enumerated mismatches "
                f"are at positions {mismatch_positions} (zero-based).")
        hints = ("For this equal-length pair, count positions whose characters differ.",
                 "Divide the substitution count by the reference length, then multiply by 100.")
    elif skill == "x_news_feed":
        relevance, freshness, popularity = values
        key = 0.5 * relevance + 0.3 * freshness + 0.2 * popularity
        # Independently accumulate the weighted component contributions.
        parts = (0.5 * relevance, 0.3 * freshness, 0.2 * popularity)
        checked = sum(parts)
        stem = (f"A news-feed ranking rule scores one story as 0.50×relevance + 0.30×freshness + "
                f"0.20×popularity. Its normalized component scores are {relevance:g}, {freshness:g}, and "
                f"{popularity:g}, respectively. What is the final score, rounded to 2 decimal places? "
                "No clipping or tie-breaking is applied.")
        work = (f"Weighted contributions are 0.50×{relevance:g}={parts[0]:.2f}, "
                f"0.30×{freshness:g}={parts[1]:.2f}, and 0.20×{popularity:g}={parts[2]:.2f}; "
                f"their sum is {key:.2f}.")
        hints = ("Apply each component's weight separately; relevance has the largest weight.",
                 "Multiply relevance by 0.50, freshness by 0.30, popularity by 0.20, then add the three terms.")
    elif skill == "x_nlp_tasks_classification":
        tp, fp, fn = values
        key = 2 * tp / (2 * tp + fp + fn)
        # Compute the same F1 score by first deriving precision and recall.
        precision = tp / (tp + fp)
        recall = tp / (tp + fn)
        checked = 2 * precision * recall / (precision + recall)
        stem = (f"A classification system has TP={tp}, FP={fp}, and FN={fn} for one class. "
                "Compute its F1 score, rounded to 3 decimal places. Count each listed case once; true negatives "
                "are not part of this F1 calculation.")
        work = (f"F1 = 2TP/(2TP+FP+FN) = 2×{tp}/(2×{tp}+{fp}+{fn}) "
                f"= {2*tp}/{2*tp+fp+fn} = {key:.3f}. Precision is {precision:.4f} and recall is "
                f"{recall:.4f}; their harmonic mean agrees.")
        hints = ("F1 combines precision and recall; true negatives do not enter either denominator.",
                 "Use 2TP/(2TP+FP+FN), or compute precision and recall and take their harmonic mean.")
    elif skill == "x_nlp_tasks_summarization":
        reference, candidate = values
        counts = Counter(reference)
        matched = sum(min(counts[token], candidate.count(token)) for token in counts)
        key = matched / len(reference)
        # Independent set of per-token overlap counts implements multiset ROUGE-1 recall.
        checked = sum(min(reference.count(token), candidate.count(token)) for token in set(reference)) / len(reference)
        stem = (f"Reference summary tokens are {list(reference)} and candidate tokens are {list(candidate)}. "
                "Compute unigram ROUGE-1 recall as multiset token overlap divided by reference token count, "
                "rounded to 2 decimal places. Token order is ignored; repeated tokens count up to their reference frequency.")
        work = (f"Matched reference-token occurrences = {matched} of {len(reference)} "
                f"({matched}/{len(reference)}); ROUGE-1 recall = {key:.2f}.")
        hints = ("ROUGE-1 recall compares token counts without regard to order.",
                 "For each reference token, match at most the smaller of its reference and candidate counts; divide total matches by reference length.")
    else:
        raise KeyError(skill)
    return key, checked, stem, work, hints


def generate():
    items = []
    for skill, rows in CASES.items():
        for index, values in enumerate(rows, start=1):
            exact, checked, stem, work, hints = _case(skill, values)
            if abs(exact - checked) > 1e-12:
                raise AssertionError(f"{skill} case {index}: independent check disagrees ({exact} != {checked})")
            places = 3 if skill in {"x_multi_agent_systems", "x_multimodal_clip", "x_nlp_tasks_classification"} else 2
            rounded = _rounded(exact, places)
            answer = f"{rounded:.{places}f}"
            item = {
                "id": f"g_{FAMILY}_{skill}_{index:02d}",
                "family": FAMILY,
                "question_text": stem,
                "source_kind": "generated",
                "needs_figure": False,
                "checked_by": "numeric formula with independent recomputation",
                "key_receipt": {"method": "numeric formula with independent recomputation", "value": answer},
                "solution": f"{work} The answer is {answer}.",
                "hint": {"nudge": hints[0], "step": hints[1]},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": dict.fromkeys(PARTS, 2),
                "difficulty_raw": 8,
                "format": "numeric",
                "answer": answer,
                "answer_value": float(rounded),
                "tolerance": 0.5 * 10 ** -places,
            }
            errors = g1_check({**item, "kind": "question", "source": "generated"}, item)
            if errors:
                raise ValueError(f"G1 rejected {item['id']}: {errors}")
            items.append(item)
    if len(items) != 24:
        raise AssertionError(f"expected 24 checks, got {len(items)}")
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
