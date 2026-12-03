"""Numeric, independently checked quick questions for v41 chunk C08."""

from collections import deque
from itertools import product
from math import ceil
from random import Random

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_v41_c08"
SKILLS = (
    "x_core_web_vitals",
    "x_cost_optimization",
    "x_cpp_raii",
    "x_cpp_stl",
    "x_cpp_templates",
    "x_cross_platform_flutter",
    "x_cryptography_hashing",
    "x_cryptography_tls",
)


def _case(prompt, result, checked, method, nudge, step, work):
    return Case(prompt, work, result, checked, method, nudge, step)


def lcp(rng, level):
    times = sorted(rng.sample(range(80, 901), 4 + level))
    candidates = [(time, rng.randint(0, 1)) for time in times]
    candidates.append((times[-1] + rng.randint(10, 100), 1))
    result = max((time for time, is_content in candidates if is_content), default=0)
    ordered = sorted(candidates, key=lambda row: row[0])
    checked = next((time for time, is_content in reversed(ordered) if is_content), 0)
    return _case(
        f"A page records (presentation time in ms, is a new largest-contentful-paint candidate event) as {candidates}. "
        "A 1 means that entry became the largest painted content so far; 0 means it did not. "
        "The page remains open and no user input occurs through the final entry. What is the final LCP time in ms?",
        result, checked, "maximum qualifying presentation timestamp / descending independent scan",
        "LCP is the latest presentation time among the reported content candidates.",
        "Ignore rows marked 0, then take the greatest time.",
        f"The 1 entries occur at {[time for time, flag in candidates if flag]} ms. Their maximum is "
        f"{result} ms, so the final largest-contentful-paint event is at {result} ms.",
    )


def inp(rng, level):
    interactions = [rng.randint(40, 700) for _ in range(7 + 2 * level)]
    rank = ceil(0.75 * len(interactions))
    result = sorted(interactions)[rank - 1]
    checked = min(value for value in interactions if sum(other <= value for other in interactions) >= rank)
    return _case(
        f"A page's interaction latencies in ms are {interactions}. Using the nearest-rank 75th percentile "
        f"(rank ceil(0.75 × {len(interactions)})), what is the INP estimate in ms?",
        result, checked, "sorted nearest-rank percentile / rank-count selection",
        "For this question, use the stated nearest-rank convention for the 75th percentile.",
        "Find the smallest latency with at least the requested rank observations at or below it.",
        f"There are {len(interactions)} observations, so the requested rank is {rank}. In sorted order, "
        f"the value at position {rank} is {result} ms; therefore the stated INP estimate is {result} ms.",
    )


def savings(rng, level):
    old = rng.randint(120, 800) * (level + 1)
    new = rng.randint(40, old - 1)
    instances = rng.randint(2, 9)
    result = (old - new) * instances
    checked = sum(old - new for _ in range(instances))
    return _case(
        f"A service costs ${old} per instance each month before optimization and ${new} afterwards. "
        f"For {instances} instances, how many dollars are saved per month?",
        result, checked, "per-instance monthly difference × count / repeated savings sum",
        "Compute the monthly reduction for one instance first.",
        "Add that same reduction once for each instance.",
        f"One instance saves ${old} − ${new} = ${old - new} monthly. Across {instances} instances, "
        f"${old - new} × {instances} = ${result} per month.",
    )


def payback(rng, level):
    investment = rng.randint(300, 2400) * (level + 1)
    monthly = rng.randint(50, 400)
    result = ceil(investment / monthly)
    months, accumulated = 0, 0
    while accumulated < investment:
        months += 1
        accumulated += monthly
    return _case(
        f"An optimization costs ${investment} up front and saves ${monthly} each month. "
        "After how many whole months have the savings paid back the cost?",
        result, months, "ceiling of investment divided by monthly savings / month-by-month accumulation",
        "The final month may recover only part of its savings before reaching break-even.",
        "Keep adding one month's savings until the accumulated amount reaches the investment.",
        f"${investment} ÷ ${monthly} = {investment // monthly} remainder ${investment % monthly}. "
        f"The remainder requires one more full month, so the payback time is {result} months.",
    )


def raii_destruction(rng, level):
    resources = rng.randint(2, 5 + level)
    successful = [rng.choice([True, False]) for _ in range(resources)]
    acquired = sum(successful)
    result = acquired
    events = ["construct" if ok else "construction throws" for ok in successful]
    events += ["scope exits"]
    checked = sum(event == "construct" for event in events)
    return _case(
        f"A C++ scope attempts to construct {resources} local RAII guards in order, with outcomes "
        f"{events[:-1]}. A throwing construction creates no guard; already constructed guards are destroyed "
        "when the scope exits. How many guard destructors run?",
        result, checked, "count successful constructions / count constructed events in the scope trace",
        "Only fully constructed guards have destructors.",
        "Count the successful constructions before scope exit.",
        f"The construction outcomes are {successful}; {acquired} guards finish construction. "
        f"RAII destroys each completed local when the scope exits, so {acquired} destructors run.",
    )


def raii_peak(rng, level):
    actions = []
    live = 0
    for _ in range(5 + level):
        if live == 0 or rng.choice([True, False]):
            actions.append("acquire")
            live += 1
        else:
            actions.append("release")
            live -= 1
    result = peak = 0
    live = 0
    for action in actions:
        live += 1 if action == "acquire" else -1
        peak = max(peak, live)
    result = peak
    # Independent sweep: each acquisition contributes an interval [start, release).
    endpoints = []
    count = 0
    for index, action in enumerate(actions):
        if action == "acquire":
            count += 1
            endpoints.append((index, count))
        else:
            count -= 1
            endpoints.append((index, count))
    checked = max((value for _, value in endpoints), default=0)
    return _case(
        f"A scope applies these RAII resource operations in order: {actions}. Starting with no live resources, "
        "what is the greatest number simultaneously alive?",
        result, checked, "live-resource trace maximum / endpoint sweep",
        "Acquisition raises the live count; destruction lowers it.",
        "Track the count after each operation and retain the largest value.",
        f"Applying {actions} gives live-resource counts "
        f"{_resource_counts(actions)}. The maximum count is {result}.",
    )


def _resource_counts(actions):
    count = 0
    counts = []
    for action in actions:
        count += 1 if action == "acquire" else -1
        counts.append(count)
    return counts


def stl_unique(rng, level):
    values = [rng.randint(0, 7 + level) for _ in range(8 + level)]
    result = len(set(values))
    seen = []
    for value in values:
        if value not in seen:
            seen.append(value)
    checked = len(seen)
    return _case(
        f"A C++ std::vector<int> contains {values}. How many distinct integer values does it contain?",
        result, checked, "set cardinality / ordered linear distinct-value scan",
        "Repeated values contribute only once.",
        "Scan left to right and record a value only the first time it appears.",
        f"The distinct values are {sorted(set(values))}; the set contains {result} values.",
    )


def stl_lower_bound(rng, level):
    values = sorted(rng.sample(range(0, 80), 8 + level * 2))
    target = rng.randint(0, 80)
    result = sum(value < target for value in values)
    checked = next((index for index, value in enumerate(values) if value >= target), len(values))
    return _case(
        f"A sorted C++ vector is {values}. What index would std::lower_bound return for {target} "
        "(the first position whose value is not less than the target, or the end index)?",
        result, checked, "count of values below target / first qualifying index scan",
        "lower_bound returns the insertion position before the first value at least the target.",
        "Count the sorted elements that are strictly smaller than the target.",
        f"The values strictly below {target} are {values[:result]}. There are {result} of them, "
        f"so the first value not less than {target} is at index {result} (or that is the end index).",
    )


def template_product(rng, level):
    axes = [rng.randint(2, 4) for _ in range(2 + level)]
    result = 1
    for size in axes:
        result *= size
    checked = len(list(product(*(range(size) for size in axes))))
    return _case(
        f"A C++ variadic template is instantiated for every combination of argument types. "
        f"There are {axes} choices for its successive type parameters. How many distinct combinations are there?",
        result, checked, "product of independent type choices / explicit Cartesian-product enumeration",
        "Each type choice combines with every choice on the other parameters.",
        "Multiply the number of choices for each parameter.",
        f"The parameter counts are {axes}, so the number of combinations is "
        f"{' × '.join(map(str, axes))} = {result}.",
    )


def template_specializations(rng, level):
    type_choices = rng.randint(2, 4)
    value_choices = rng.randint(2, 5 + level)
    result = type_choices * value_choices
    checked = sum(1 for _type in range(type_choices) for _value in range(value_choices))
    return _case(
        f"A C++ function template is called with every pairing of {type_choices} argument types and "
        f"{value_choices} distinct non-type template values. Assuming each pairing forms one specialization, "
        "how many specializations are formed?",
        result, checked, "type-choice × value-choice count / nested specialization enumeration",
        "A specialization is identified by both its type and its non-type value.",
        "Enumerate every value for each type, or multiply the two choice counts.",
        f"Each of {type_choices} types pairs with all {value_choices} values: "
        f"{type_choices} × {value_choices} = {result} specializations.",
    )


def flutter_subtree(rng, level):
    size = 7 + 2 * level
    parents = [-1] + [rng.randrange(index) for index in range(1, size)]
    root = rng.randrange(size)
    result = 1
    frontier = [root]
    while frontier:
        parent = frontier.pop()
        children = [index for index, candidate in enumerate(parents) if candidate == parent]
        result += len(children)
        frontier.extend(children)
    checked = sum(1 for node in range(size) if _has_ancestor(node, root, parents))
    return _case(
        f"A Flutter widget tree is encoded by parent indexes {parents}, where -1 is the tree root. "
        f"If setState rebuilds the subtree rooted at widget index {root}, how many widgets are in that subtree?",
        result, checked, "child traversal / independent ancestor-chain membership count",
        "The rebuilt subtree includes its root and every descendant.",
        "Follow each widget's parent links; count the widget if the chain reaches the selected root.",
        f"Starting at widget {root}, the descendant traversal visits "
        f"{_subtree_nodes(root, parents)}. Including the root gives {result} widgets in the rebuilt subtree.",
    )


def _has_ancestor(node, root, parents):
    while node >= 0:
        if node == root:
            return True
        node = parents[node]
    return False


def _subtree_nodes(root, parents):
    nodes = [root]
    for node in nodes:
        nodes.extend(index for index, parent in enumerate(parents) if parent == node)
    return nodes


def flutter_rebuild(rng, level):
    size = 6 + 2 * level
    parents = [-1] + [rng.randrange(index) for index in range(1, size)]
    dirty = rng.randrange(1, size)
    # A state change marks its own element and descendants dirty in this model.
    result = sum(1 for node in range(size) if _has_ancestor(node, dirty, parents))
    queue = deque([dirty])
    visited = set()
    children = {node: [] for node in range(size)}
    for child in range(1, size):
        children[parents[child]].append(child)
    while queue:
        node = queue.popleft()
        if node in visited:
            continue
        visited.add(node)
        queue.extend(children[node])
    checked = len(visited)
    return _case(
        f"In this simplified Flutter element tree, parent indexes are {parents}. A stateful widget at index "
        f"{dirty} marks itself and every descendant dirty. How many elements are marked?",
        result, checked, "ancestor-chain count / breadth-first dirty-element propagation",
        "Include the stateful widget itself along with descendants in this model.",
        "Start at that element and visit each child recursively once.",
        f"Dirty propagation from widget {dirty} visits element indexes {sorted(visited)}. "
        f"Thus {len(visited)} elements are marked dirty.",
    )


def digest_hex(rng, level):
    bits = rng.choice([256, 384, 512])
    result = bits // 4
    # Enumerating all nibbles is an independent count of hexadecimal characters.
    checked = len([nibble for _ in range(bits // 4) for nibble in range(16) if nibble == 0])
    return _case(
        f"A fixed-length cryptographic hash has a {bits}-bit digest. How many hexadecimal characters encode "
        "the digest, with each character representing one 4-bit nibble?",
        result, checked, "digest bits divided by four / nibble enumeration",
        "One hexadecimal digit encodes four bits.",
        "Divide the digest length in bits by four.",
        f"Each hexadecimal character represents 4 bits, so {bits} ÷ 4 = {result} characters.",
    )


def digest_bytes(rng, level):
    bits = rng.choice([224, 256, 384, 512])
    result = bits // 8
    checked = sum(1 for bit in range(bits) if bit % 8 == 0)
    return _case(
        f"A hash algorithm outputs a fixed {bits}-bit digest. How many bytes are in one digest?",
        result, checked, "digest bits divided by eight / byte-boundary enumeration",
        "A byte contains eight bits.",
        "Group the digest bits into groups of eight.",
        f"Grouping {bits} digest bits into 8-bit bytes gives {bits} ÷ 8 = {result} bytes.",
    )


def tls_records(rng, level):
    payloads = [rng.randint(1, 1200) for _ in range(2 + level)]
    # TLS 1.3 application-data record: 5-byte header plus 1-byte inner content type.
    result = sum(payload + 6 for payload in payloads)
    checked = sum(len(bytes(payload)) + len(bytes(6)) for payload in payloads)
    return _case(
        f"A TLS 1.3 application-data transfer uses records with payload lengths {payloads} bytes. "
        "Assume each record adds a 5-byte record header and a 1-byte encrypted inner content type, "
        "ignoring padding and authentication-tag bytes. How many total bytes are transferred?",
        result, checked, "payload total plus six bytes per record / explicit header-byte counting",
        "Each listed record contributes its payload and the two stated overhead fields.",
        "Add six overhead bytes to every payload length, then total the records.",
        f"The record totals are {[payload + 6 for payload in payloads]} bytes "
        f"(each payload plus 5 header bytes and 1 inner-content-type byte). Their sum is {result} bytes.",
    )


def tls_flights(rng, level):
    flights = [rng.randint(1, 4) for _ in range(2 + level)]
    # In the stated model, each client-to-server flight after the first requires one RTT.
    result = max(0, len(flights) - 1)
    seen_client_flights = 0
    checked = 0
    for _messages_in_flight in flights:
        seen_client_flights += 1
        if seen_client_flights > 1:
            checked += 1
    return _case(
        f"A simplified TLS exchange has client-to-server handshake flights containing {flights} messages. "
        "Assume the first flight starts immediately and each later client flight waits for one round trip. "
        "How many round trips are required?",
        result, checked, "number of later client flights / explicit flight-wait counting",
        "The first client flight is sent without a prior round trip in this model.",
        "Count all client flights after the first.",
        f"There are {len(flights)} client flights. The first needs no prior round trip; "
        f"the remaining {len(flights) - 1} flights each wait for one, for {result} round trips.",
    )


BUILDERS = {
    "x_core_web_vitals": lcp,
    "x_cost_optimization": savings,
    "x_cpp_raii": raii_destruction,
    "x_cpp_stl": stl_unique,
    "x_cpp_templates": template_product,
    "x_cross_platform_flutter": flutter_subtree,
    "x_cryptography_hashing": digest_hex,
    "x_cryptography_tls": tls_records,
}
ALTERNATES = {
    "x_core_web_vitals": inp,
    "x_cost_optimization": payback,
    "x_cpp_raii": raii_peak,
    "x_cpp_stl": stl_lower_bound,
    "x_cpp_templates": template_specializations,
    "x_cross_platform_flutter": flutter_rebuild,
    "x_cryptography_hashing": digest_bytes,
    "x_cryptography_tls": tls_flights,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
