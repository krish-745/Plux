"""Numeric quick checks for bank v41 chunk C09."""

from collections import Counter

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_v41_c09"
UNITS = (
    "x_data_cleaning",
    "x_data_lakes",
    "x_data_privacy",
    "x_data_processing_outliers",
    "x_data_versioning_dvc",
    "x_debugging_debuggers",
    "x_debugging_profilers",
    "x_decoding_greedy_top_k_top_p_temperature",
)


def data_cleaning(rng, level):
    rows = [
        {"id": 1, "value": "A"}, {"id": 2, "value": None},
        {"id": 3, "value": ""}, {"id": 4, "value": "D"},
        {"id": 5, "value": None}, {"id": 6, "value": "F"},
    ][:4 + level]
    required = ("id", "value")
    result = sum(all(row.get(field) not in (None, "") for field in required) for row in rows)
    checked = len([row for row in rows if len(set(row) & set(required)) == len(required)
                   and not any(row[field] is None or row[field] == "" for field in required)])
    kept = [row["id"] for row in rows if all(row.get(field) not in (None, "") for field in required)]
    return Case(
        f"A cleaning step keeps a row only when both id and value are present and nonempty. "
        f"Given {rows}, how many rows remain?",
        f"Rows with ids {kept} have both required fields; {result} rows pass.",
        result, checked, "required-field validation count", "Check every required field in each row.",
        "A row is dropped if either field is absent, null, or an empty string.")


def data_lakes(rng, level):
    zones = {"raw": [3, 5, 8], "clean": [2, 7], "curated": [4, 6, 9]}
    selected = ([zones["raw"], zones["clean"]] if level == 0 else
                [zones["clean"], zones["curated"]] if level == 1 else list(zones.values()))
    result = sum(sum(partitions) for partitions in selected)
    checked = sum(value for partitions in selected for value in partitions)
    return Case(
        f"A data lake has partition sizes in GB: {selected}. How many GB are stored across these zones?",
        f"Adding all partition sizes gives {result} GB.", result, checked,
        "partition-size aggregation by zone", "Add every listed partition once.",
        "The total is the sum of the sizes of all listed partitions.")


def data_privacy(rng, level):
    records = ["AA", "AA", "AB", "BA", "BB", "BB", "BB", "CA", "CA", "CB"][:7 + level]
    k = 2 + (level == 2)
    counts = Counter(records)
    result = sum(count for count in counts.values() if count >= k)
    checked = sum(1 for record in records if sum(other == record for other in records) >= k)
    return Case(
        f"A release groups records by the two-character quasi-identifier shown here: {records}. "
        f"Using k={k}, how many records belong to an equivalence class of size at least k?",
        f"The qualifying classes contain {result} records in total.", result, checked,
        "k-anonymity equivalence-class count", "Count each quasi-identifier's frequency.",
        "Include every record in a class whose frequency is at least k.")


def outliers(rng, level):
    lower, upper = -4 - level, 12 + level
    values = [-8, -4, -1, 0, 2, 4, 7, 12, 13, 18]
    result = sum(value < lower or value > upper for value in values)
    checked = len([value for value in values if not (lower <= value <= upper)])
    return Case(
        f"A Tukey outlier check uses the already-computed inclusive fences [{lower}, {upper}]. "
        f"For values {values}, how many are outside the fences?",
        f"Values strictly below {lower} or above {upper} are outliers; there are {result}.",
        result, checked, "strict fence comparison", "Fence endpoints are included, so only values beyond them count.",
        "Count values less than the lower fence or greater than the upper fence.")


def data_versioning(rng, level):
    hashes = ["h1", "h2", "h1", "h3", "h2", "h4", "h3"][:5 + level]
    result = len(set(hashes))
    first_seen = []
    for digest in hashes:
        if digest not in first_seen:
            first_seen.append(digest)
    checked = len(first_seen)
    return Case(
        f"A DVC-tracked dataset references content hashes {hashes}. How many distinct content objects are needed?",
        f"Repeated hashes refer to the same content object, leaving {result} distinct objects.",
        result, checked, "content-addressed object deduplication", "Identical hashes identify identical stored content.",
        "Count each distinct hash once.")


def debuggers(rng, level):
    trace = [0, 1, 3, 2, 4, 3, 5, 3, 2, 6][:7 + level]
    target = 3 + (level == 2)
    result = sum(value == target for value in trace)
    hits = [index for index, value in enumerate(trace) if value == target]
    checked = len(hits)
    return Case(
        f"A debugger has a breakpoint condition `counter == {target}` while this trace runs: {trace}. "
        "How many times does execution stop at the breakpoint?",
        f"The condition is true at {hits}; execution stops {result} times.", result, checked,
        "conditional-breakpoint trace evaluation", "Evaluate the condition at each recorded trace value.",
        "Each matching trace entry is one breakpoint hit.")


def profilers(rng, level):
    calls = [(12, 4), (9, 2), (15, 5), (7, 1), (10, 3)][:3 + level]
    inclusive_total = sum(inclusive for inclusive, _ in calls)
    child_total = sum(children for _, children in calls)
    result = inclusive_total - child_total
    checked = sum(inclusive - children for inclusive, children in calls)
    return Case(
        f"A profiler reports (inclusive_ms, child_ms) per call as {calls}. "
        "What is the total exclusive time in milliseconds?",
        f"Subtracting child time from inclusive time across calls gives {result} ms.", result, checked,
        "inclusive time minus child time", "Exclusive time excludes time spent in child calls.",
        "For each call subtract child_ms from inclusive_ms, then sum.")


def decoding(rng, level):
    if level == 0:
        scores = [0.2, 1.7, 0.9, 1.1]
        token_ids = [41, 12, 33, 27]
        best = max(range(len(scores)), key=scores.__getitem__)
        result = token_ids[best]
        checked = token_ids[scores.index(max(scores))]
        prompt = f"Greedy decoding chooses the highest logit. For token ids {token_ids} with logits {scores}, what token id is chosen?"
        work = f"The largest logit is {max(scores)}, attached to token id {result}."
        method = "maximum-logit greedy selection"
        nudge, step = "Greedy decoding uses the largest logit.", "Locate the token paired with the maximum logit."
    elif level == 1:
        scores = [0.2, 1.7, 0.9, 1.1, 2.0, 0.4]
        k = 2 + level
        result = min(k, len(scores))
        checked = len(sorted(scores, reverse=True)[:k])
        prompt = f"Top-k decoding retains the k={k} highest-scoring tokens from logits {scores}. How many candidates remain?"
        work = f"Top-k retains exactly {result} candidates."
        method = "top-k candidate truncation"
        nudge, step = "Top-k retains at most k candidates.", "Here k is smaller than the number of logits."
    else:
        weights = [40, 25, 20, 10, 5]
        threshold = 80
        ordered = sorted(weights, reverse=True)
        total = sum(ordered)
        cumulative = 0
        result = 0
        for weight in ordered:
            cumulative += weight
            result += 1
            if cumulative * 100 >= threshold * total:
                break
        checked = next(count for count in range(1, len(ordered) + 1)
                       if sum(ordered[:count]) * 100 >= threshold * total)
        prompt = f"Nucleus (top-p) decoding keeps the smallest highest-probability prefix reaching p={threshold}%. " \
                 f"Token weights are {weights}. How many tokens are retained?"
        work = f"The descending prefix reaches {threshold}% after {result} tokens."
        method = "top-p cumulative probability prefix"
        nudge, step = "Sort token probabilities from highest to lowest.", "Add probabilities until the cumulative sum reaches p."
    return Case(prompt, work, result, checked, method, nudge, step)


BUILDERS = dict(zip(UNITS, (data_cleaning, data_lakes, data_privacy, outliers,
                            data_versioning, debuggers, profilers, decoding), strict=True))


def cases():
    return [(skill, level, BUILDERS[skill](None, level)) for skill in UNITS for level in range(3)]


def generate():
    items = []
    for skill, level, case in cases():
        if case.result != case.checked:
            raise ValueError(f"{skill}: independent check disagrees: {case.method}")
        answer = numeric_key(case.result)
        if "." in answer:
            raise ValueError(f"{skill}: expected an integer numeric answer, got {answer}")
        variant = level + 1
        parts = dict(zip(PARTS, ((2, 2, 1, 1), (2, 3, 2, 2), (3, 3, 3, 3))[level], strict=True))
        items.append({
            "id": f"g_{FAMILY}_{skill}_{variant:02d}", "family": FAMILY,
            "question_text": case.prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": answer, "answer_value": float(answer), "tolerance": 0,
            "checked_by": case.method, "key_receipt": {"method": case.method, "value": str(case.checked)},
            "solution": f"{case.work} The result is {case.result}.",
            "hint": {"nudge": case.nudge, "step": case.step},
            "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
            "difficulty_raw": sum(parts.values()),
        })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
