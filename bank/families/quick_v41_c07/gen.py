"""Numeric quick checks for v41 chunk 07."""
from bank.common import PARTS, write_items

FAMILY = "quick_v41_c07"
UNITS = (
    "x_color_spaces",
    "x_concept_drift",
    "x_concurrency_multithreading",
    "x_consensus_raft_paxos",
    "x_consistency_models",
    "x_containers_and_orchestration_kubeflow",
    "x_containers_dockerfiles",
    "x_context_api",
)


def _color(bits):
    # Number of distinct representable values in one uniformly quantized channel.
    answer = 2 ** bits
    check = len(set(range(2 ** bits)))
    return answer, check, f"An RGB image stores each channel with {bits} bits. How many distinct values can one channel represent?"


def _drift(before, after):
    # Count positions whose categorical value changed between two windows.
    answer = sum(left != right for left, right in zip(before, after, strict=True))
    check = len([index for index, pair in enumerate(zip(before, after, strict=True)) if pair[0] != pair[1]])
    return answer, check, f"A concept monitor sees labels {before} in the earlier window and {after} in the later window. At how many positions did the label change?"


def _threaded(tasks, workers):
    # Equal unit-time CPU tasks, greedily assigned to the currently least-loaded worker.
    loads = [0] * workers
    for _ in range(tasks):
        least = min(range(workers), key=loads.__getitem__)
        loads[least] += 1
    answer = max(loads)
    # Independent round-robin schedule has the same makespan for equal tasks.
    round_robin_loads = [sum(1 for task in range(tasks) if task % workers == worker) for worker in range(workers)]
    check = max(round_robin_loads)
    return answer, check, f"A CPU-bound program has {tasks} equal one-second tasks and {workers} worker threads. With no scheduling overhead, what is the wall-clock time in seconds?"


def _consensus(nodes):
    # Majority quorum and the maximum failures it survives.
    quorum = nodes // 2 + 1
    answer = nodes - quorum
    check = max(failures for failures in range(nodes + 1) if nodes - failures >= nodes // 2 + 1)
    return answer, check, f"A consensus group has {nodes} voters and requires a strict majority. How many voter failures can it tolerate while still forming a quorum?"


def _stale(versions):
    latest = max(versions)
    answer = sum(version < latest for version in versions)
    check = len(tuple(filter(lambda version: version != latest, versions)))
    return answer, check, f"An eventually consistent service has replica versions {versions}, where larger numbers are newer. How many replicas are stale relative to the newest version?"


def _pipeline(durations, edges):
    # Dynamic programming over the supplied topological order.
    finish = {}
    for node, duration in durations.items():
        finish[node] = duration + max((finish[parent] for parent, child in edges if child == node), default=0)
    answer = max(finish.values())
    # Independent check: enumerate all directed source-to-sink paths.
    children = {node: [child for parent, child in edges if parent == node] for node in durations}
    roots = [node for node in durations if not any(child == node for _, child in edges)]

    def path_totals(node, elapsed):
        elapsed += durations[node]
        if not children[node]:
            return [elapsed]
        return [total for child in children[node] for total in path_totals(child, elapsed)]

    check = max(total for root in roots for total in path_totals(root, 0))
    return answer, check, f"A Kubeflow pipeline has component durations {durations} in minutes and dependency edges {edges}. If components run as soon as dependencies finish, what is the minimum completion time in minutes?"


def _dockerfile(steps, changed):
    # A changed instruction invalidates its layer and every following layer.
    answer = len(steps) - changed
    check = sum(1 for index, _ in enumerate(steps) if index >= changed)
    return answer, check, f"A Dockerfile has ordered build instructions {steps}. A source change invalidates instruction {changed + 1} (1-based). Assuming every later layer must rebuild, how many instructions run again?"


def _context(window, message_tokens, reserve):
    # Remaining context after messages and a response reserve.
    answer = window - sum(message_tokens) - reserve
    remaining = window
    for count in message_tokens:
        remaining -= count
    remaining -= reserve
    return answer, remaining, f"An API context window holds {window} tokens. The request messages use {message_tokens} tokens total, and {reserve} tokens are reserved for the response. How many tokens remain available?"


def _worked(skill, args, answer, checked):
    if skill == "x_color_spaces":
        (bits,) = args
        return (
            f"A {bits}-bit channel has 2^{bits} possible code values, from 0 through {answer - 1}. Counting those values gives {answer}; enumerating the range gives the same count ({checked}).",
            "A channel code is a bit string; each bit doubles the number of possible codes.",
            f"Compute 2 to the power of {bits}, or list all codes from 0 to one less than that power.",
        )
    if skill == "x_concept_drift":
        before, after = args
        changed = [str(i + 1) for i, (left, right) in enumerate(zip(before, after, strict=True)) if left != right]
        return (
            f"Compare the aligned labels: positions {', '.join(changed) if changed else 'none'} differ. There are {answer} changed positions, and direct enumeration also counts {checked}.",
            "Align the earlier and later windows by position; compare each pair of labels.",
            "Mark each position whose labels differ, then count the marked positions once each.",
        )
    if skill == "x_concurrency_multithreading":
        tasks, workers = args
        return (
            f"Each worker handles one one-second task at a time. The makespan is ceil({tasks}/{workers}) = {answer} seconds; balancing the tasks across the workers gives the same schedule length ({checked}).",
            "With equal task lengths and no overhead, divide the task count among the workers as evenly as possible.",
            f"Use the largest worker load, which is the ceiling of {tasks} divided by {workers}.",
        )
    if skill == "x_consensus_raft_paxos":
        (nodes,) = args
        quorum = nodes // 2 + 1
        return (
            f"A strict majority of {nodes} voters is {quorum}. The group can lose {nodes} - {quorum} = {answer} voters and retain that quorum; checking each possible failure count confirms {checked}.",
            "First determine the smallest group size that is more than half of all voters.",
            f"Subtract that majority quorum from {nodes}; one more failure would leave fewer than {quorum} voters.",
        )
    if skill == "x_consistency_models":
        (versions,) = args
        latest = max(versions)
        stale = [version for version in versions if version < latest]
        return (
            f"The newest version is {latest}. The older replica versions are {stale}, so {answer} replicas are stale; counting the entries below {latest} independently gives {checked}.",
            "Find the largest version number first, then compare every replica with it.",
            "Count replicas with a version strictly below the newest value; replicas tied at the newest value are current.",
        )
    if skill == "x_containers_and_orchestration_kubeflow":
        durations, edges = args
        children = {node: [child for parent, child in edges if parent == node] for node in durations}
        roots = [node for node in durations if not any(child == node for _, child in edges)]

        def paths(node, names, elapsed):
            names = names + [node]
            elapsed += durations[node]
            if not children[node]:
                return [(names, elapsed)]
            return [path for child in children[node] for path in paths(child, names, elapsed)]

        path_sums = [path for root in roots for path in paths(root, [], 0)]
        listed = "; ".join(f"{' → '.join(names)} = {total}" for names, total in path_sums)
        return (
            f"Add durations along each dependency path: {listed}. Parallel branches overlap, so completion waits for the longest path, {answer} minutes; path enumeration independently gives {checked}.",
            "A component can start only after its dependencies finish; unrelated branches can run at the same time.",
            "Add durations along every source-to-sink path and take the largest path total.",
        )
    if skill == "x_containers_dockerfiles":
        steps, changed = args
        rerun = steps[changed:]
        return (
            f"The changed instruction is layer {changed + 1}. It and every following instruction rerun: {len(rerun)} instructions ({', '.join(rerun)}), matching the direct count of {checked}.",
            "A changed layer invalidates its own cached result and the layers that depend on it later in the file.",
            f"Count from instruction {changed + 1} through the final instruction, inclusive: {len(steps)} - {changed}.",
        )
    if skill == "x_context_api":
        window, message_tokens, reserve = args
        used = sum(message_tokens)
        expression = " + ".join(map(str, message_tokens))
        return (
            f"The messages use {expression} = {used} tokens. Subtract those and the {reserve}-token response reserve from {window}: {window} - {used} - {reserve} = {answer} tokens; sequential subtraction confirms {checked}.",
            "Add the token counts for all request messages before accounting for the response reserve.",
            f"Subtract the message total and the {reserve}-token reserve from the {window}-token window.",
        )
    raise ValueError(f"No worked explanation for {skill}")


def _cases():
    specs = {
        "x_color_spaces": [(_color, (bits,)) for bits in (3, 5, 8)],
        "x_concept_drift": [
            (_drift, (("A", "B", "A", "C"), ("A", "A", "A", "D"))),
            (_drift, (("red", "blue", "green", "blue", "red"), ("red", "green", "green", "blue", "blue"))),
            (_drift, ((0, 1, 1, 0, 1, 0), (1, 1, 0, 0, 0, 0))),
        ],
        "x_concurrency_multithreading": [(_threaded, pair) for pair in ((7, 3), (10, 4), (17, 5))],
        "x_consensus_raft_paxos": [(_consensus, (nodes,)) for nodes in (3, 5, 9)],
        "x_consistency_models": [
            (_stale, ((5, 5, 4, 3),)),
            (_stale, ((12, 10, 12, 11, 8),)),
            (_stale, ((2, 2, 2, 1, 0, 2),)),
        ],
        "x_containers_and_orchestration_kubeflow": [
            (_pipeline, ({"A": 3, "B": 5, "C": 2, "D": 4}, (("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")))),
            (_pipeline, ({"prep": 2, "train1": 6, "train2": 4, "merge": 3}, (("prep", "train1"), ("prep", "train2"), ("train1", "merge"), ("train2", "merge")))),
            (_pipeline, ({"fetch": 2, "clean": 3, "features": 5, "fit": 4, "eval": 2}, (("fetch", "clean"), ("clean", "features"), ("features", "fit"), ("fit", "eval")))),
        ],
        "x_containers_dockerfiles": [
            (_dockerfile, (("FROM", "COPY", "RUN", "ENV", "RUN"), 1)),
            (_dockerfile, (("FROM", "WORKDIR", "COPY", "RUN", "COPY", "RUN"), 3)),
            (_dockerfile, (("FROM", "COPY", "RUN", "RUN", "CMD"), 2)),
        ],
        "x_context_api": [(_context, spec) for spec in (
            (8192, (120, 250, 80), 1024),
            (32768, (500, 900, 300, 1200), 4096),
            (16384, (2048, 1024, 512), 2048),
        )],
    }
    for skill in UNITS:
        for index, (builder, args) in enumerate(specs[skill], start=1):
            answer, checked, stem = builder(*args)
            if answer != checked:
                raise AssertionError(f"{skill} check disagrees: {stem}")
            solution, nudge, step = _worked(skill, args, answer, checked)
            yield {
                "id": f"g_{FAMILY}_{skill}_{index:02d}",
                "family": FAMILY,
                "question_text": stem,
                "source_kind": "generated",
                "needs_figure": False,
                "checked_by": builder.__name__ + " + independent check",
                "key_receipt": {"method": "numeric builder checked independently", "value": str(checked)},
                "solution": solution,
                "hint": {"nudge": nudge, "step": step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
                "difficulty_raw": 6,
                "format": "numeric",
                "answer": str(answer),
                "answer_value": float(answer),
                "tolerance": 0,
            }


def generate():
    return list(_cases())


if __name__ == "__main__":
    write_items(FAMILY, generate())
