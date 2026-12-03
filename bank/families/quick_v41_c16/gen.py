"""Numeric quick checks for the v41 chunk 16 software units."""

from collections import deque
from itertools import product

from bank.common import PARTS, write_items


FAMILY = "quick_v41_c16"


def _cases():
    # Each tuple is (skill, stem, worked calculation, answer, independent check,
    # method, first hint, second hint, precision). Precision is None for integer
    # keys and an integer number of requested decimal places otherwise.
    rows = []

    # Collections: report list size after explicit operations; enumerate the
    # resulting sequence independently from the arithmetic size calculation.
    for initial, appended, removed in (([4, 7, 4], [9, 2], 1),
                                       ([1, 3, 5, 7], [2, 4, 6], 2),
                                       ([8, 8, 1], [3, 5, 3], 3)):
        result = len(initial) + len(appended) - removed
        sequence = list(initial)
        sequence.extend(appended)
        for _ in range(removed):
            sequence.pop(0)
        rows.append(("x_java_collections",
                     f"An ArrayList starts with elements {initial}. Append {appended}, then remove the first {removed} elements. What is its final size?",
                     f"The size is {len(initial)} + {len(appended)} - {removed} = {result}.",
                     result, len(sequence), "list-size arithmetic checked by simulating append and removals",
                     "Track the number of elements; their values do not affect list size.",
                     "Add appended elements to the count, then subtract each removed element.", None))

    # Generics: candidates and type relationships are fully supplied, so each
    # count is objective; filtering is checked by explicit candidate enumeration.
    generic_rows = [
        (["Integer", "Double", "String", "Long"], {"Integer", "Double", "Long"}, 3,
         "A method declares `<T extends Number>`. From the listed candidate types [Integer, Double, String, Long], how many can be used for T? Assume exactly Integer, Double, and Long extend Number.",
         "Three listed candidates satisfy the bound: Integer, Double, and Long.",
         "A type argument must satisfy the declared upper bound.",
         "Check each listed candidate against the supplied Number relationship."),
        (["Integer", "Double", "BigDecimal", "String", "Long"], {"Integer", "Double", "BigDecimal", "Long"}, 4,
         "A method declares `<T extends Number>`. From [Integer, Double, BigDecimal, String, Long], how many candidates satisfy the bound? Assume exactly Integer, Double, BigDecimal, and Long extend Number.",
         "Four candidates satisfy the bound; String does not.",
         "Use only the type relationships stated in the question.",
         "Count matching candidates once each; do not count how many bounds they satisfy."),
        (["String", "StringBuilder", "Integer", "CharBuffer", "Double"], {"String", "StringBuilder", "CharBuffer"}, 6,
         "For `<K extends CharSequence, V extends Number>`, K must be chosen from [String, StringBuilder, Integer, CharBuffer] and V from [Integer, Double]. Assume String, StringBuilder, and CharBuffer implement CharSequence. How many ordered (K,V) choices satisfy both bounds?",
         "There are 3 eligible K choices and 2 eligible V choices, so 3 × 2 = 6.",
         "Count eligible choices for each type variable separately.",
         "Each valid K can pair with each valid V; count the Cartesian product."),
    ]
    for idx, (candidates, allowed, answer, stem, work, h1, h2) in enumerate(generic_rows):
        if idx < 2:
            check = sum(1 for candidate in candidates if candidate in allowed)
            method = "candidate-bound count checked by enumerating the supplied types"
        else:
            check = sum(1 for k, v in product(candidates, ["Integer", "Double"])
                        if k in allowed and v in {"Integer", "Double"})
            method = "generic-bound Cartesian product checked by enumerating ordered type pairs"
        rows.append(("x_java_generics", stem, work, answer, check, method, h1, h2, None))

    # JVM & GC: count unreachable objects in a stated directed reference graph.
    graphs = [
        ({"A": ["B"], "B": ["C"], "C": [], "D": ["E"], "E": []}, ["A"], 2),
        ({"r": ["a", "b"], "a": ["c"], "b": [], "c": [], "x": ["y"], "y": []}, ["r"], 2),
        ({"root": ["p"], "p": ["q"], "q": ["p"], "u": [], "v": ["u"]}, ["root"], 3),
    ]
    for graph, roots, answer in graphs:
        reachable = set(roots)
        queue = deque(roots)
        while queue:
            for target in graph[queue.popleft()]:
                if target not in reachable:
                    reachable.add(target)
                    queue.append(target)
        result = len(graph) - len(reachable)
        # Independent oracle: start a fresh depth-first search from every root
        # and then count graph nodes absent from the union.
        visited = set()
        for root in roots:
            stack = [root]
            while stack:
                node = stack.pop()
                if node not in visited:
                    visited.add(node)
                    stack.extend(graph[node])
        check = sum(1 for node in graph if node not in visited)
        graph_text = ", ".join(f"{node}→{targets}" for node, targets in graph.items())
        rows.append(("x_jvm_and_gc",
                     f"A heap has objects and outgoing references {graph_text}. The only live root is {roots[0]}; every object reachable from it is live. How many objects are unreachable and eligible for collection?",
                     f"Reachability from {roots[0]} covers {sorted(reachable)}. There are {len(graph)} objects total, so {len(graph)} - {len(reachable)} = {result} are unreachable.",
                     result, check, "root reachability count checked by independent depth-first traversals",
                     "Begin at the live root and follow references in their stated direction.",
                     "Mark every object reachable from the root; subtract that count from the heap total.", None))

    # LoRA: count trainable entries in A and B, versus direct coordinate
    # enumeration of both matrices. Biases are excluded in each stated setup.
    for d_in, d_out, rank in ((8, 6, 2), (12, 10, 3), (5, 9, 1)):
        result = rank * d_in + rank * d_out
        check = sum(1 for _ in product(range(rank), range(d_in))) + sum(
            1 for _ in product(range(d_out), range(rank)))
        rows.append(("x_key_papers_lora",
                     f"A LoRA adapter uses A with shape {rank}×{d_in} and B with shape {d_out}×{rank}. Biases are not trained. How many adapter parameters are trainable?",
                     f"A contains {rank}×{d_in} = {rank * d_in} parameters and B contains {d_out}×{rank} = {d_out * rank}; total = {rank * d_in} + {d_out * rank} = {result}.",
                     result, check, "LoRA matrix parameter formula checked by enumerating matrix coordinates",
                     "Count entries in both low-rank matrices; do not include the frozen base matrix.",
                     "Multiply each matrix's two dimensions and add the two entry counts.", None))

    # Latency/accuracy: among models within the stated budget, compute the best
    # accuracy; independently enumerate eligible rows and take their maximum.
    model_rows = [
        ([("A", 80, 91), ("B", 120, 94), ("C", 150, 96), ("D", 70, 89)], 120, 94),
        ([("A", 35, 82), ("B", 50, 87), ("C", 65, 90), ("D", 45, 85)], 50, 87),
        ([("A", 210, 93), ("B", 180, 92), ("C", 160, 89), ("D", 240, 95)], 200, 92),
    ]
    for models, budget, expected in model_rows:
        eligible = [model for model in models if model[1] <= budget]
        result = max(model[2] for model in eligible)
        check = max([accuracy for _, latency, accuracy in models for _budget in [budget]
                     if latency <= _budget])
        table = "; ".join(f"{name}: {latency} ms, {accuracy}%" for name, latency, accuracy in models)
        rows.append(("x_latency_vs_accuracy",
                     f"Four model choices have (latency, accuracy): {table}. Only choices at or below {budget} ms meet the latency budget. What is the highest accuracy among eligible choices, in percent?",
                     f"Eligible choices are {[m[0] for m in eligible]}. Their accuracies are {[m[2] for m in eligible]}, so the maximum is {result}%.",
                     result, check, "latency-budget maximum checked by enumerating eligible table rows",
                     "First discard every model over the latency budget.",
                     "Compare the accuracy values only for the remaining models.", None))
        assert result == expected

    # Lazy loading: count transitive dependencies of an entry point. The first
    # implementation uses a queue; the oracle repeatedly expands all known
    # reachable dependencies to a fixed point.
    module_rows = [
        ({"app": ["api", "ui"], "api": ["json"], "ui": [], "json": [], "unused": []}, "app", 4),
        ({"main": ["auth", "cache"], "auth": ["crypto"], "cache": ["store"], "crypto": [], "store": [], "test": []}, "main", 5),
        ({"start": ["a"], "a": ["b", "c"], "b": [], "c": ["d"], "d": [], "cold": []}, "start", 5),
    ]
    for deps, entry, answer in module_rows:
        loaded = {entry}
        pending = deque([entry])
        while pending:
            for module in deps[pending.popleft()]:
                if module not in loaded:
                    loaded.add(module)
                    pending.append(module)
        result = len(loaded)
        closure = {entry}
        while True:
            expanded = closure | {child for parent in closure for child in deps[parent]}
            if expanded == closure:
                break
            closure = expanded
        check = sum(1 for module in deps if module in closure)
        listing = "; ".join(f"{m} imports {deps[m]}" for m in deps)
        rows.append(("x_lazy_loading",
                     f"A lazy module loader starts with entry module {entry}. Dependencies are {listing}. Count the modules loaded after resolving all transitive imports of {entry}; unrelated modules stay unloaded.",
                     f"The transitive dependency closure is {sorted(loaded)}, including the entry module, so {len(loaded)} modules load.",
                     result, check, "lazy dependency closure checked by fixed-point expansion",
                     "Start with the entry module and load only its direct imports.",
                     "For every newly loaded module, add its imports; stop when no new modules appear.", None))

    # Linux processes: count a child's descriptor-table entries after specified
    # open/dup/close operations and fork. Both models preserve descriptor numbers.
    fd_rows = [
        (["open", "open", "dup:3", "close:4"], 2),
        (["open", "open", "open", "close:4", "dup:3", "close:5"], 2),
        (["open", "dup:2", "open", "close:3", "open"], 3),
    ]
    for actions, answer in fd_rows:
        descriptors = {0, 1, 2}
        for action in actions:
            if action == "open":
                fd = 0
                while fd in descriptors:
                    fd += 1
                descriptors.add(fd)
            elif action.startswith("dup:"):
                source = int(action.split(":")[1])
                if source in descriptors:
                    fd = 0
                    while fd in descriptors:
                        fd += 1
                    descriptors.add(fd)
            elif action.startswith("close:"):
                descriptors.discard(int(action.split(":")[1]))
        result = sum(1 for fd in descriptors if fd >= 3)  # fork copies the current descriptor table
        # Independent model applies the same log to an ordered table, then
        # enumerates occupied descriptor numbers in the child copy.
        table = [0, 1, 2]
        for action in actions:
            if action == "open":
                fd = 0
                while fd in table:
                    fd += 1
                table.append(fd)
            elif action.startswith("dup:"):
                source = int(action.split(":")[1])
                if source in table:
                    fd = 0
                    while fd in table:
                        fd += 1
                    table.append(fd)
            else:
                number = int(action.split(":")[1])
                table = [fd for fd in table if fd != number]
        check = sum(1 for fd in table.copy() if fd >= 3)
        rows.append(("x_linux_and_shell_processes",
                     f"A Linux process starts with descriptors 0, 1, and 2 open. It runs these successful open/dup/close operations in order: {actions}. Each `open` returns the lowest-numbered available descriptor starting at 0; `dup:n` duplicates open descriptor n to the lowest-numbered available descriptor. A failed dup changes nothing. The process then forks. How many descriptors numbered 3 or higher are open in the child?",
                     f"After the operations the parent's descriptor table is {sorted(descriptors)}; the descriptors numbered 3 or higher are {sorted(fd for fd in descriptors if fd >= 3)}. Fork copies that table, so the child has {result} such descriptors.",
                     result, check, "descriptor-table simulation checked by a separate ordered-table replay",
                     "Track descriptor numbers, not just the number of open calls.",
                     "A successful dup creates a new number; close removes that exact number. Fork copies the final table.", None))

    return rows


def generate():
    items = []
    for index, row in enumerate(_cases(), start=1):
        skill, stem, work, result, checked, method, nudge, step, places = row
        if result != checked:
            raise ValueError(f"independent check disagrees for {skill}: {stem}")
        answer = str(result) if places is None else f"{result:.{places}f}"
        tolerance = 0 if places is None else 0.5 * 10 ** -places
        if places is not None:
            stem += f" Enter your answer as a decimal rounded to {places} places."
        items.append({
            "id": f"g_{FAMILY}_{skill}_{index:02d}",
            "family": FAMILY,
            "question_text": stem,
            "source_kind": "generated",
            "needs_figure": False,
            "checked_by": method,
            "key_receipt": {"method": method, "value": str(checked)},
            "solution": f"{work} The answer is {answer}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
            "difficulty_raw": 6,
            "format": "numeric",
            "answer": answer,
            "answer_value": float(answer),
            "tolerance": tolerance,
        })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
