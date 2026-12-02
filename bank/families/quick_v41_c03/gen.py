"""Numeric quick checks for v41 chunk C03 units."""


from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_v41_c03"

# The unit IDs are used directly as the skill edges in generated items.
def agile_capacity(rng, level):
    capacity = 2 * (5 + level) + level + 1
    estimates = [rng.randrange(1, 9) for _ in range(5 + level)]
    completed = [rng.choice((True, False)) for _ in estimates]
    available = [size for size, done in zip(estimates, completed) if done]
    # Dynamic programming computes the maximum whole-story points within capacity.
    best = [0] * (capacity + 1)
    for size in available:
        for used in range(capacity, size - 1, -1):
            best[used] = max(best[used], best[used - size] + size)
    result = best[capacity]
    # Independent exhaustive search over every subset of completed stories.
    checked = max(
        (sum(size for index, size in enumerate(available) if mask & (1 << index))
         for mask in range(1 << len(available))
         if sum(size for index, size in enumerate(available) if mask & (1 << index)) <= capacity),
        default=0,
    )
    return Case(
        f"A Scrum team has capacity for {capacity} story points this sprint. Backlog story estimates in points "
        f"are {estimates}, with completion-eligible flags {completed}. Stories are indivisible and may be "
        "selected in any combination. What is the maximum number of eligible story points that fit?",
        f"Choose eligible whole stories whose total does not exceed {capacity}; the maximum total is {result}.",
        result, checked, "0-1 sprint-capacity dynamic program vs exhaustive subsets",
        "Only completion-eligible stories count, and a story cannot be split.",
        "Find the largest subset total that stays at or below sprint capacity.",
    )


def agile_burndown(rng, level):
    planned = [rng.randrange(2, 10) for _ in range(4 + level)]
    remaining = [rng.randrange(hours + 1) for hours in planned]
    result = sum(planned) - sum(remaining)
    # Independent task-by-task completion accounting.
    checked = sum(hours - left for hours, left in zip(planned, remaining))
    return Case(
        f"At a sprint check-in, tasks had planned hours {planned}; their remaining hours are {remaining}. "
        "Assuming no scope change, how many planned hours of work have been completed?",
        f"Subtract remaining from planned hours for each task. The completed hours sum to {result}.",
        result, checked, "taskwise planned-minus-remaining sum",
        "For each task, completed hours equal planned hours minus remaining hours.",
        "Compute each task's difference, then add those differences.",
    )


def kotlin_expression(rng, level):
    a, b = rng.randrange(2, 20), rng.randrange(1, 9)
    c, d = rng.randrange(2, 9), rng.randrange(2, 8)
    # Kotlin Int division truncates toward zero; all generated terms are nonnegative.
    result = (a + b) * c // d
    checked = sum(c for _ in range(a + b)) // d
    return Case(
        f"In Kotlin, all values are Int: val a = {a}; val b = {b}; val c = {c}; val d = {d}. "
        f"What integer does println((a + b) * c / d) print? Use Kotlin's integer division.",
        f"First compute ({a} + {b}) × {c} = {(a + b) * c}; integer division by {d} truncates the remainder. "
        f"The printed value is {result}.",
        result, checked, "Kotlin Int arithmetic with truncating division",
        "Int division discards the fractional remainder.",
        "Evaluate the parentheses and multiplication before dividing by d.",
    )


def kotlin_loop(rng, level):
    start = rng.randrange(1, 5)
    steps = rng.randrange(3, 8 + level)
    increment = rng.randrange(1, 5)
    result = start + steps * increment
    current = start
    for _ in range(steps):
        current += increment
    return Case(
        f"A Kotlin loop starts with var total = {start} and runs {steps} times, adding {increment} to total "
        "on each iteration. What is total after the loop?",
        f"The loop adds {increment} on each of {steps} iterations, giving {start} + {steps} × {increment} = {result}.",
        result, current, "closed-form loop accumulation vs iteration",
        "Each iteration adds the same amount exactly once.",
        "Multiply the increment by the iteration count and add the starting value.",
    )


def api_routes(rng, level):
    major = rng.randrange(1, 5)
    minor = rng.randrange(0, 5)
    target = (major, minor)
    routes = [(rng.randrange(1, 5), rng.randrange(0, 5), rng.randrange(major, major + 3),
               rng.randrange(0, 5)) for _ in range(5 + level)]
    normalized = [(lo_major, lo_minor, hi_major, hi_minor) if (hi_major, hi_minor) >= (lo_major, lo_minor)
                  else (lo_major, lo_minor, lo_major, lo_minor)
                  for lo_major, lo_minor, hi_major, hi_minor in routes]
    supported = [target for loM, lom, hiM, him in normalized
                 if (loM, lom) <= target <= (hiM, him)]
    result = len(supported)
    checked = sum(1 for loM, lom, hiM, him in normalized
                  if (loM < major or (loM == major and lom <= minor))
                  and (hiM > major or (hiM == major and him >= minor)))
    return Case(
        f"An API gateway accepts a route only for inclusive version ranges. The requested version is "
        f"{major}.{minor}. Route ranges (minimum major, minimum minor, maximum major, maximum minor) are "
        f"{normalized}. How many routes accept this request?",
        f"Compare {major}.{minor} with each inclusive minimum and maximum version. {result} routes accept it.",
        result, checked, "inclusive lexicographic version-range count",
        "Compare versions as (major, minor) pairs, not as decimal numbers.",
        "A route accepts the request when its version pair is at least the minimum and at most the maximum.",
    )


def api_deprecations(rng, level):
    current = rng.randrange(4, 9)
    sunset = current - rng.randrange(1, 4)
    clients = [rng.randrange(1, current + 3) for _ in range(6 + level)]
    result = sum(version >= sunset for version in clients)
    checked = len([version for version in clients if not version < sunset])
    return Case(
        f"An API's current major version is {current}; versions below major {sunset} have passed their sunset "
        f"date and are rejected. Client versions are {clients}. How many clients can still call the API?",
        f"Count client versions greater than or equal to {sunset}; there are {result}.",
        result, checked, "client-version threshold count",
        "The sunset boundary is inclusive for accepted versions.",
        f"Count every client whose major version is at least {sunset}.",
    )


def graphql_page(rng, level):
    rows = [(rng.choice((True, False)), rng.randrange(0, 10)) for _ in range(7 + level)]
    threshold = rng.randrange(3, 8)
    offset = rng.randrange(0, 3)
    limit = rng.randrange(2, 6)
    matches = [row for row in rows if row[0] and row[1] >= threshold]
    result = len(matches[offset:offset + limit])
    # Independent scan tracks eligible positions and then applies the requested window.
    eligible_positions = []
    for index, (active, score) in enumerate(rows):
        if active and score >= threshold:
            eligible_positions.append(index)
    checked = sum(offset <= rank < offset + limit for rank in range(len(eligible_positions)))
    return Case(
        f"A GraphQL query filters this ordered node list by active=true and score ≥ {threshold}, then requests "
        f"first {limit} matches after offset {offset}: {rows}. How many nodes are returned?",
        f"Filter the ordered list first, then apply offset {offset} and limit {limit}. The page contains {result} nodes.",
        result, checked, "filter-then-offset-limit pagination",
        "Apply the filter before offset and limit.",
        "Count matching nodes, discard the first offset matches, then cap the page at the limit.",
    )


def graphql_connection(rng, level):
    sizes = [rng.randrange(0, 5) for _ in range(4 + level)]
    page_size = rng.randrange(1, 5)
    result = min(page_size, sum(sizes))
    # Independent enumeration of each edge returned on the first page.
    edges = [edge for group, size in enumerate(sizes) for edge in range(size)]
    checked = len(edges[:page_size])
    return Case(
        f"A GraphQL connection has ordered group edge counts {sizes}. A request asks for the first {page_size} "
        "edges across the whole connection. How many edges are returned?",
        f"The connection contains {sum(sizes)} edges, so the first page returns min({page_size}, total) = {result}.",
        result, checked, "connection total capped by first-page size",
        "The page cannot contain more edges than either exist or were requested.",
        "Add all group counts, then take the smaller of that total and the page size.",
    )


def varint_bytes(value):
    count = 1
    while value >= 128:
        value >>= 7
        count += 1
    return count


def grpc_message(rng, level):
    lengths = [rng.randrange(0, 260) for _ in range(3 + level)]
    # Each field is length-delimited: one-byte tag, varint length, then payload.
    result = sum(1 + varint_bytes(size) + size for size in lengths)
    checked = 0
    for size in lengths:
        prefix_width = len(bin(size)[2:])
        prefix_width = max(1, (prefix_width + 6) // 7)
        checked += 1 + prefix_width + size
    return Case(
        f"A protobuf gRPC message contains {len(lengths)} length-delimited fields with payload byte lengths "
        f"{lengths}. Each field number's tag takes one byte. What is the total encoded message size in bytes, "
        "including each tag and length prefix?",
        f"Each field contributes one tag byte, its varint length-prefix width, and its payload. The total is {result} bytes.",
        result, checked, "protobuf length-delimited wire-size calculation",
        "A length prefix uses one byte per 7 payload bits, with at least one byte.",
        "For each field, add its payload length, the prefix width, and the one-byte tag.",
    )


def grpc_stream(rng, level):
    sizes = [rng.randrange(1, 90) for _ in range(4 + level)]
    window = rng.randrange(2, 6)
    result = sum(sizes[:window])
    # Independently simulate sending messages through a byte counter.
    transmitted = 0
    for size in sizes[:window]:
        for _ in range(size):
            transmitted += 1
    return Case(
        f"A gRPC stream sends message payloads of {sizes} bytes in order. The receiver processes the first "
        f"{window} messages. How many payload bytes has it received?",
        f"Add the payload sizes of the first {window} messages: {result} bytes.",
        result, transmitted, "ordered gRPC stream payload sum",
        "Only count the messages the receiver has processed.",
        f"Add the first {window} payload lengths.",
    )


def attention_argmax(rng, level):
    width = 3 + level
    query = [rng.randrange(-5, 6) for _ in range(width)]
    keys = [[rng.randrange(-5, 6) for _ in range(width)] for _ in range(4)]
    scores = [sum(q * k for q, k in zip(query, key)) for key in keys]
    # Ties go to the lowest position, matching max's first-occurrence rule.
    winner = max(range(len(scores)), key=lambda i: scores[i])
    checked_scores = []
    for key in keys:
        score = 0
        for index in range(width):
            score += query[index] * key[index]
        checked_scores.append(score)
    checked = max(range(len(checked_scores)), key=lambda i: checked_scores[i])
    return Case(
        f"One attention query is q={query}; the four key vectors, in positions 0–3, are {keys}. "
        "Using the unscaled dot product q·k to rank the keys, which key position has the largest score? "
        "If scores tie, choose the lowest position.",
        f"Compute q·k for each key; the scores are {scores}. The largest score is at position {winner}.",
        winner, checked, "query-key dot-product ranking",
        "For each key, multiply corresponding query and key coordinates, then sum.",
        "Compare the four dot products; in a tie, use the lowest position.",
    )


def attention_causal_mask(rng, level):
    length = 3 + level + rng.randrange(0, 3)
    position = rng.randrange(length)
    # At position t, causal self-attention can include positions 0 through t.
    result = position + 1
    allowed = [candidate for candidate in range(length) if candidate <= position]
    checked = len(allowed)
    return Case(
        f"In a causal self-attention sequence of length {length}, how many key positions are visible to the "
        f"query at zero-based position {position}, including its own position?",
        f"A causal mask allows positions 0 through {position}, inclusive, for a total of {result}.",
        result, checked, "causal attention mask enumeration",
        "A causal query can see earlier positions and itself.",
        f"Enumerate key positions from 0 through {position}, inclusive.",
    )


BUILDERS = {
    "x_agile_scrum": agile_capacity,
    "x_android_kotlin": kotlin_expression,
    "x_api_versioning": api_routes,
    "x_apis_graphql": graphql_page,
    "x_apis_grpc": grpc_message,
    "x_attention_is_all_you_need": attention_argmax,
}
ALTERNATES = {
    "x_agile_scrum": agile_burndown,
    "x_android_kotlin": kotlin_loop,
    "x_api_versioning": api_deprecations,
    "x_apis_graphql": graphql_connection,
    "x_apis_grpc": grpc_stream,
    "x_attention_is_all_you_need": attention_causal_mask,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
