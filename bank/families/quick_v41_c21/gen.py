"""Numeric quick checks for bank v41 chunk C21."""

from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations

from bank.common import write_items


FAMILY = "quick_v41_c21"


def _translation(flags, candidate_tokens):
    matched = sum(flags)
    # Primary: corpus unigram precision, the BLEU-1 precision component.
    score = Decimal(100 * matched) / Decimal(candidate_tokens)
    # Independent enumeration of accepted candidate tokens.
    checked = Decimal(100 * sum(1 for flag in flags if flag == 1)) / Decimal(len(flags))
    return score, checked, f"100 × {matched}/{candidate_tokens} = {score:.2f}%"


def _cassandra(replica_count, read_replicas, write_replicas):
    overlap = max(0, read_replicas + write_replicas - replica_count)
    # Enumerate all two replica sets and find their smallest intersection.
    nodes = range(replica_count)
    checked = min(
        len(set(read).intersection(write))
        for read in combinations(nodes, read_replicas)
        for write in combinations(nodes, write_replicas)
    )
    return overlap, checked, f"max(0, {read_replicas} + {write_replicas} − {replica_count}) = {overlap} replica(s)"


def _dynamodb(sizes, consistency):
    multiplier = Decimal("1") if consistency == "strong" else Decimal("0.5")
    units = sum(((size + 4095) // 4096) for size in sizes)
    score = Decimal(units) * multiplier
    # Count each 4 KiB block touched by each read; the last partial block counts.
    checked = sum(sum(1 for block in range((size + 4095) // 4096)) for size in sizes) * multiplier
    return score, checked, f"ceil-divided blocks: {[(size + 4095) // 4096 for size in sizes]}; {units} × {multiplier} = {score:.2f} RCU/s"


def _mongodb(statuses, target):
    count = statuses.count(target)
    # Independent pass over the aggregation's input documents.
    checked = sum(1 for status in statuses if status == target)
    return count, checked, f"Matching documents: {statuses.count(target)}; count = {count}"


def _oauth(issued, expires):
    lifetime = expires - issued
    # Enumerate the integer-second instants in the half-open lifetime interval.
    checked = sum(1 for second in range(issued, expires))
    return lifetime, checked, f"exp − iat = {expires} − {issued} = {lifetime} seconds"


def _box_iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    intersection_width = max(0, min(ax2, bx2) - max(ax1, bx1))
    intersection_height = max(0, min(ay2, by2) - max(ay1, by1))
    intersection = intersection_width * intersection_height
    area_a = (ax2 - ax1) * (ay2 - ay1)
    area_b = (bx2 - bx1) * (by2 - by1)
    union = area_a + area_b - intersection
    score = Decimal(100 * intersection) / Decimal(union)
    # Enumerate half-open unit cells as an independent intersection/union check.
    cells_a = {(x, y) for x in range(ax1, ax2) for y in range(ay1, ay2)}
    cells_b = {(x, y) for x in range(bx1, bx2) for y in range(by1, by2)}
    checked = Decimal(100 * len(cells_a & cells_b)) / Decimal(len(cells_a | cells_b))
    return score, checked, f"intersection {intersection}; union {area_a} + {area_b} − {intersection} = {union}; IoU = 100 × {intersection}/{union} = {score:.2f}%"


def _log_volume(events, days):
    daily_bytes = sum(count * bytes_each for count, bytes_each in events)
    score = Decimal(daily_bytes * days) / Decimal(1_000_000)
    # Enumerate each day's event bytes and convert decimal MB (1 MB = 1,000,000 B).
    checked = Decimal(sum(bytes_each for _day in range(days) for count, bytes_each in events for _ in range(count))) / Decimal(1_000_000)
    return score, checked, f"daily bytes = {daily_bytes}; {daily_bytes} × {days} / 1,000,000 = {score:.2f} MB"


def _trace_count(durations, errors, cutoff):
    count = sum(duration >= cutoff or error for duration, error in zip(durations, errors, strict=True))
    # Simulate the tail sampler one completed trace at a time.
    selected = []
    for trace_id, (duration, error) in enumerate(zip(durations, errors, strict=True)):
        if duration >= cutoff or error:
            selected.append(trace_id)
    checked = len(selected)
    return count, checked, f"Selected trace indexes {selected}; count = {count}"


CASES = {
    "x_nlp_tasks_translation": [
        ("Corpus unigram precision", ([1, 1, 0, 1], 4), 2),
        ("Corpus unigram precision", ([1, 0, 1, 1, 0, 1], 6), 2),
        ("Corpus unigram precision", ([1, 1, 1, 0, 0, 1, 1, 0], 8), 2),
    ],
    "x_nosql_cassandra": [
        ("minimum guaranteed quorum overlap", (3, 2, 2), 0),
        ("minimum guaranteed quorum overlap", (5, 3, 3), 0),
        ("minimum guaranteed quorum overlap", (7, 2, 4), 0),
    ],
    "x_nosql_dynamodb": [
        ("read capacity units per second", ([4096, 4097], "strong"), 2),
        ("read capacity units per second", ([1000, 8000, 4096], "eventual"), 2),
        ("read capacity units per second", ([1, 4096, 8193], "strong"), 2),
    ],
    "x_nosql_mongodb": [
        ("documents matching the aggregation match stage", (["open", "closed", "open", "open"], "open"), 0),
        ("documents matching the aggregation match stage", (["ok", "ok", "warn", "ok", "error", "warn"], "warn"), 0),
        ("documents matching the aggregation match stage", (["A", "B", "B", "C", "B", "A", "B"], "B"), 0),
    ],
    "x_oauth_2_0": [
        ("access-token lifetime", (1000, 4600), 0),
        ("access-token lifetime", (1700000000, 1700000900), 0),
        ("access-token lifetime", (42, 42 + 86400), 0),
    ],
    "x_object_detection_yolo_faster_r_cnn": [
        ("intersection-over-union percentage", ((0, 0, 4, 4), (2, 2, 6, 6)), 2),
        ("intersection-over-union percentage", ((1, 1, 7, 5), (3, 0, 8, 4)), 2),
        ("intersection-over-union percentage", ((0, 0, 5, 3), (5, 1, 8, 4)), 2),
    ],
    "x_observability_logging": [
        ("retained log volume", ([(100, 500), (40, 1250)], 7), 2),
        ("retained log volume", ([(80, 1200), (25, 3200)], 30), 2),
        ("retained log volume", ([(240, 750), (60, 5000)], 14), 2),
    ],
    "x_observability_tracing": [
        ("number of traces retained by the tail-sampling policy", ([20, 50, 80, 100], [False, True, False, False], 80), 0),
        ("number of traces retained by the tail-sampling policy", ([99, 100, 101, 200, 40], [False, False, False, False, True], 100), 0),
        ("number of traces retained by the tail-sampling policy", ([0, 10, 25, 26, 75, 90], [False, False, False, True, False, True], 25), 0),
    ],
}


BUILDERS = {
    "x_nlp_tasks_translation": _translation,
    "x_nosql_cassandra": _cassandra,
    "x_nosql_dynamodb": _dynamodb,
    "x_nosql_mongodb": _mongodb,
    "x_oauth_2_0": _oauth,
    "x_object_detection_yolo_faster_r_cnn": _box_iou,
    "x_observability_logging": _log_volume,
    "x_observability_tracing": _trace_count,
}


HINTS = {
    "x_nlp_tasks_translation": ("Count only the supplied clipped unigram matches.", "Divide matched candidate tokens by candidate length, then multiply by 100; the reference length is not the denominator here."),
    "x_nosql_cassandra": ("The smallest possible intersection depends on the total replica set size.", "For sets of sizes R and W from N replicas, the guaranteed overlap is max(0, R + W − N)."),
    "x_nosql_dynamodb": ("Each started 4 KiB block costs a read unit before consistency scaling.", "For each item use ceil(bytes/4096), sum those blocks, then multiply by 1 for strong or 0.5 for eventual reads."),
    "x_nosql_mongodb": ("Apply the match predicate to each listed document once.", "Count documents whose status equals the target exactly; repeated status values belong to separate documents."),
    "x_oauth_2_0": ("The lifetime is determined by the two token timestamps.", "Subtract iat from exp; the active interval includes iat and excludes exp, so its duration is exp − iat seconds."),
    "x_object_detection_yolo_faster_r_cnn": ("Find the overlap width and height before calculating areas.", "Use half-open [x1,x2) × [y1,y2) boxes; IoU is intersection area divided by area A + area B − intersection."),
    "x_observability_logging": ("Calculate one day's event bytes before applying retention days.", "Sum count × bytes per event, multiply by days, then divide by 1,000,000 for decimal MB."),
    "x_observability_tracing": ("Evaluate the completed-trace policy independently for each trace.", "Retain a trace when duration is at least the cutoff or its error flag is true; a trace satisfying both still counts once."),
}


def generate():
    items = []
    for skill, cases in CASES.items():
        builder = BUILDERS[skill]
        nudge, step = HINTS[skill]
        for index, (metric, args, places) in enumerate(cases, start=1):
            computed, checked, work = builder(*args)
            if Decimal(str(computed)) != Decimal(str(checked)):
                raise ValueError(f"{skill} case {index}: independent check disagrees")
            if places:
                answer = format(Decimal(str(computed)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP), f".{places}f")
                tolerance = 0.5 * 10 ** -places
            else:
                answer = str(int(computed))
                tolerance = 0
            if skill == "x_nlp_tasks_translation":
                flags, candidate_tokens = args
                context = f"Given clipped unigram match flags {flags} for a candidate translation of {candidate_tokens} tokens, "
                boundary = "A flag of 1 is one clipped match and 0 is a miss; count repeated candidate tokens separately."
            elif skill == "x_nosql_cassandra":
                n, r, w = args
                context = f"A Cassandra keyspace has N={n} replicas; a read contacts R={r} distinct replicas and a write contacts W={w} distinct replicas. "
                boundary = "Count only distinct replicas; the read and write sets may overlap, and the answer is the minimum overlap guaranteed by set sizes."
            elif skill == "x_nosql_dynamodb":
                sizes, consistency = args
                context = f"A DynamoDB workload reads one item of each size {sizes} bytes once per second using {consistency} consistency. "
                boundary = "Each started 4 KiB (4096-byte) block is charged; strong reads cost 1 RCU per block and eventual reads cost 0.5 RCU per block."
            elif skill == "x_nosql_mongodb":
                statuses, target = args
                context = f"A MongoDB aggregation receives documents with status values {statuses} and applies $match: {{status: '{target}'}}. "
                boundary = "Equality is exact and case-sensitive; count matching documents, including each document separately."
            elif skill == "x_oauth_2_0":
                issued, expires = args
                context = f"An OAuth access token has iat={issued} and exp={expires}, both Unix timestamps in seconds. "
                boundary = "The token is valid on the half-open interval [iat, exp): the issue instant is included and the expiration instant is excluded."
            elif skill == "x_object_detection_yolo_faster_r_cnn":
                a, b = args
                context = f"Two object detectors return axis-aligned boxes A={a} and B={b}, with coordinates (x1,y1,x2,y2). "
                boundary = "Coordinates define half-open boxes [x1,x2) × [y1,y2); edge-touching boxes share zero area."
            elif skill == "x_observability_logging":
                events, days = args
                context = f"A service writes event groups {events}, each listed as (events per day, bytes per event), and retains logs for {days} days. "
                boundary = "Assume the same daily volume on every retained day and use decimal MB, where 1 MB = 1,000,000 bytes."
            else:
                durations, errors, cutoff = args
                context = f"A tail sampler sees completed trace durations {durations} ms with corresponding error flags {errors}; its latency cutoff is {cutoff} ms. "
                boundary = "Retain a trace when duration is at least the cutoff or the error flag is true; count a trace meeting both rules once."
            if skill == "x_nlp_tasks_translation":
                precision = f" Enter the percentage rounded to {places} places."
            elif skill == "x_object_detection_yolo_faster_r_cnn":
                precision = f" Report the percentage rounded to {places} places."
            elif places:
                precision = f" Report the {metric} as a decimal rounded to {places} places."
            else:
                precision = " Report a whole-number count."
            item = {
                "id": f"g_{FAMILY}_{skill}_{index:02d}",
                "family": FAMILY,
                "format": "numeric",
                "question_text": context + boundary + f" What is the {metric}?" + precision,
                "answer": answer,
                "answer_value": float(answer),
                "tolerance": tolerance,
                "solution": f"{work}. The result is {answer}.",
                "hint": {"nudge": nudge, "step": step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": {"concepts": 2, "length": 2, "insight": 2, "calculation": 2},
                "difficulty_raw": 8,
                "checked_by": f"{builder.__name__} + independent enumeration",
                "key_receipt": {"method": f"{builder.__name__} + independent enumeration", "value": str(checked)},
                "source_kind": "generated",
                "needs_figure": False,
            }
            items.append(item)
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
