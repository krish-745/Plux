"""Fixed, reproducible exercises for high-priority Software leaves."""

from dataclasses import dataclass
from functools import reduce
from itertools import accumulate, combinations, product
from operator import add
from random import Random

from bank.common import check_spread, write_items

FAMILY = "priority_software"
DIFFICULTY = ((2, 2, 1, 1), (2, 2, 2, 1), (2, 3, 2, 2),
              (3, 3, 2, 2), (3, 3, 3, 3), (4, 3, 3, 3))
DIMENSIONS = ("concepts", "length", "insight", "calculation")


@dataclass(frozen=True)
class Exercise:
    prompt: str
    result: int | str
    independently_checked_result: int | str
    explanation: str
    options: tuple[tuple[str, str], ...] = ()


def item(skill, index, exercise, hints, method, rng):
    if exercise.result != exercise.independently_checked_result:
        raise ValueError(f"Independent answer checks disagree for {skill} exercise {index}")
    parts = dict(zip(DIMENSIONS, DIFFICULTY[index - 1], strict=True))
    question = {
        "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
        "question_text": exercise.prompt, "solution": exercise.explanation,
        "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()), "checked_by": method,
        "hint": {"nudge": hints[0], "step": hints[1]},
    }
    if exercise.options:
        choices = [(str(exercise.result), ""), *exercise.options]
        rng.shuffle(choices)
        question.update(format="mcq", options=[label for label, _ in choices],
                        answer="ABCD"[choices.index((str(exercise.result), ""))],
                        distractor_reasons=[reason for _, reason in choices])
    else:
        question.update(format="numeric", answer=str(exercise.result),
                        answer_value=float(exercise.result), tolerance=0)
    return question


# HTTP properties are derived from the scenario and checked against the status and method definitions.
HTTP_STATUSES = {"created": 201, "empty_success": 204, "not_modified": 304, "conflict": 409}


def http():
    rows = (
        ("A service creates a new resource and returns its representation plus its address. Which HTTP success status specifically describes creation?", "created", 201,
         "Created identifies a successful creation. The address can be supplied in Location.", (("200", "This is generic success."), ("202", "This means processing was accepted and may still be pending."), ("204", "This status cannot carry response content."))),
        ("A DELETE has completed successfully. The response has no content, and the client should continue its current view. Which HTTP status fits these conditions?", "empty_success", 204,
         "No Content communicates completion without response content.", (("201", "Deletion is not creation."), ("202", "The deletion already finished."), ("304", "There is no conditional retrieval."))),
        ("A client sends a conditional GET with If-None-Match. Its stored strong validator equals the server's current strong validator. What status avoids sending the already-cached representation?", "not_modified", 304,
         "The matching validator makes the conditional GET return Not Modified.", (("200", "A full successful representation is unnecessary."), ("204", "Generic empty success does not report cache validation."), ("412", "A matching If-None-Match on GET uses the cache-specific response."))),
        ("A client submits an edit to a resource whose current workflow state disallows that edit. Authentication and syntax are valid, the resource exists, and the request supplied no HTTP precondition. Which status best describes this failure?", "conflict", 409,
         "Conflict identifies the incompatibility with the target resource's current state.", (("400", "The request syntax was accepted."), ("404", "The resource exists."), ("412", "The request did not supply a precondition."))),
    )
    exercises = [Exercise(stem, str(HTTP_STATUSES[event]), str(oracle), solution, options)
                 for stem, event, oracle, solution, options in rows]
    for methods, oracle in [(("GET", "POST", "PUT", "DELETE", "POST", "GET", "PATCH"), 4),
                            (("GET", "HEAD", "POST", "PUT", "OPTIONS", "PATCH", "DELETE", "GET", "POST"), 6)]:
        # Classify by the positive table, then subtract the complementary set.
        primary = sum(method in {"GET", "HEAD", "PUT", "DELETE", "OPTIONS"} for method in methods)
        secondary = len(methods) - sum(method in {"POST", "PATCH"} for method in methods)
        if secondary != oracle:
            raise ValueError("HTTP method fixture does not match RFC 9110 and RFC 5789")
        exercises.append(Exercise(
            f"An HTTPS client issues these HTTP requests in order: {', '.join(methods)}. "
            "Classify them solely by the standard method semantics. Use the general semantics of PATCH with no application guarantee. "
            "How many requests use an idempotent method?",
            primary, secondary,
            f"GET, HEAD, OPTIONS, PUT and DELETE are idempotent by standard semantics. This sequence has {primary} such requests."))
    return exercises


ACID = ("Atomicity", "Consistency", "Isolation", "Durability")


def acid():
    rows = (
        ("A transfer posts a debit, then fails before the credit. Its debit remains committed even though the transfer reports failure.", (False, True, True, True), "Atomicity",
         "A single transaction must fully apply or fully roll back."),
        ("A reservation commits with a negative seat count. The declared invariant requires a nonnegative count, and the transaction never ran concurrently with another one.", (True, False, True, True), "Consistency",
         "The committed state violates a declared invariant."),
        ("A report reads an uncommitted change from another transaction. That change rolls back, but the report has already used the temporary value. The application requires strict serializable execution.", (True, True, False, True), "Isolation",
         "The report observed an intermediate change from another transaction."),
        ("A transaction commits, acknowledges success, and no later transaction changes that row. A crash recovery discards the acknowledged row.", (True, True, True, False), "Durability",
         "An acknowledged commit must survive the stated crash recovery."),
        ("A library database enforces a fixed total number of copies across branches. A single transaction inserts a duplicate copy and successfully commits every write. Recovery preserves the commit and there were no concurrent operations.", (True, False, True, True), "Consistency",
         "The transaction fully applied and persisted, but the resulting copy total violates the constraint."),
        ("Two concurrent transactions each observe the other worker on duty, then each removes itself. Both commit intact and survive restart. Either serial ordering would leave one worker on duty. Which required property would rule out this execution under serializable isolation?", (True, True, False, True), "Isolation",
         "The observed outcome is impossible in either serial order because the second worker would see the first leave."),
    )
    meanings = {
        "Atomicity": "This property determines whether individual writes commit as a unit.",
        "Consistency": "This property requires the transaction to preserve declared constraints.",
        "Isolation": "This property governs effects observed across concurrent transactions.",
        "Durability": "This property governs recovery after a commit is acknowledged.",
    }
    exercises = []
    for scenario, properties, oracle, rationale in rows:
        answer, = (label for label, satisfied in zip(ACID, properties, strict=True) if not satisfied)
        prompt = scenario
        if not scenario.endswith("?"):
            prompt += " Which guarantee directly rules out the observed failure?"
        exercises.append(Exercise(prompt,
                                  answer, oracle, rationale,
                                  tuple((label, meanings[label]) for label in ACID if label != answer)))
    return exercises


def trie():
    rows = (
        (("bat", "bag", "bad", "bin"), "prefix", "ba"),
        (("seed", "seen", "sew", "sea", "set"), "prefix", "see"),
        (("plan", "plane", "plant", "plate"), "nodes", ""),
        (("ace", "acid", "acorn", "act", "bat", "batch"), "nodes", ""),
        (("run", "rune", "runner", "runs", "rung", "ruin", "ray"), "delete", "runner"),
        (("app", "apple", "apples", "apply", "ape", "apex", "apt", "arc"), "delete", "apple"),
    )
    examples = []
    for words, query, target in rows:
        tree = {}
        for word in words:
            node = tree
            for char in word:
                node = node.setdefault(char, {})
            node[""] = True

        def count(node):
            return 1 + sum(count(child) for char, child in node.items() if char)

        def count_words(node):
            return int("" in node) + sum(count_words(child) for char, child in node.items() if char)

        def delete(node, suffix):
            if not suffix:
                del node[""]
            else:
                first, rest = suffix[0], suffix[1:]
                if delete(node[first], rest):
                    del node[first]
            return not node

        def prefixes(remaining):
            return {word[:length] for word in remaining for length in range(1, len(word) + 1)}

        initial = f"An uncompressed trie stores {', '.join(words)}. Its root is excluded from node counts."
        if query == "prefix":
            start = reduce(dict.__getitem__, target, tree)
            found = count_words(start)
            oracle = sum(word.startswith(target) for word in words)
            prompt = f"{initial} How many complete words start with '{target}'?"
            rationale = f"Follow the prefix down the trie and count terminal markers in that subtree. There are {found}."
        elif query == "nodes":
            found = count(tree) - 1
            oracle = len(prefixes(words))
            prompt = f"{initial} How many character nodes exist?"
            rationale = f"Each distinct nonempty prefix needs one character node. The total is {found}."
        else:
            delete(tree, target)
            found = count(tree) - 1
            oracle = len(prefixes(word for word in words if word != target))
            prompt = f"{initial} Delete '{target}' and prune every node no remaining word uses. How many character nodes remain?"
            rationale = f"Unset the terminal marker, then prune only branches no other word uses. The remaining prefixes use {found} nodes."
        examples.append(Exercise(prompt, found, oracle, rationale))
    return examples


def kadane():
    rows = (
        ((3, -5, 6, 2), "sum", None),
        ((-6, -2, -8, -4), "sum", None),
        ((8, -1, -5, 7, 2, -9, 4), "ending", 4),
        ((-2, 4, -1, 3, -7, 5, 2, -8), "ending", 6),
        ((4, -8, 2, 3, -1, 4, -7, 5), "start", None),
        ((-7, 4, -1, 5, -12, 3, 2, -8, 4), "start", None),
    )
    examples = []
    for values, mode, target in rows:
        ending, start = values[0], 0
        best, best_start = ending, start
        endings = [ending]
        for index, value in enumerate(values[1:], 1):
            if value > ending + value:
                start = index
                ending = value
            else:
                ending += value
            endings.append(ending)
            if ending > best:
                best, best_start = ending, start
        intervals = [(sum(values[i:j + 1]), i, j)
                     for i in range(len(values)) for j in range(i, len(values))]
        prefix = f"Use zero-based indexing and nonempty subarrays. The array is {list(values)}."
        if mode == "sum":
            result, oracle = best, max(total for total, _, _ in intervals)
            prompt = f"{prefix} What is the maximum contiguous sum?"
            rationale = f"The running maximum of the best sums ending at each index is {result}."
        elif mode == "ending":
            result = endings[target]
            oracle = max(total for total, _, j in intervals if j == target)
            prompt = f"{prefix} What is the maximum contiguous sum among subarrays ending exactly at index {target}?"
            rationale = f"At each index, compare starting fresh with extending the previous best ending there. At the requested endpoint this gives {result}."
        else:
            optimal = [i for total, i, _ in intervals if total == best]
            if len(optimal) != 1:
                raise ValueError("The location question requires one optimal interval")
            result, oracle = best_start, optimal[0]
            prompt = f"{prefix} At what index does the unique maximum-sum contiguous subarray start?"
            rationale = f"Track the latest restart of the best ending sum and remember its start when it sets the global maximum. That start is {result}."
        examples.append(Exercise(prompt, result, oracle, rationale))
    return examples


def memoization():
    rows = ((5, (1, 2), "ways", ()), (5, (1, 3), "ways", ()),
            (8, (2, 3), "states", ()), (9, (3, 4), "states", ()),
            (9, (1, 2, 3), "ways", (3, 6)), (10, (1, 3, 4), "ways", (4, 7)))
    result = []
    for floor, moves, mode, blocked in rows:
        memo = {0: 1}

        def count(remaining):
            if remaining < 0 or floor - remaining in blocked:
                return 0
            if remaining not in memo:
                memo[remaining] = sum(count(remaining - move) for move in moves)
            return memo[remaining]

        top_down = count(floor)
        table = [1] + [0] * floor
        for position in range(1, floor + 1):
            if position not in blocked:
                table[position] = sum(table[position - move] for move in moves if move <= position)
        description = f"Start at position zero and reach position {floor} with step sizes {list(moves)} in any order."
        if blocked:
            description += f" Positions {list(blocked)} cannot be visited."
        if mode == "states":
            result.append(Exercise(
                f"{description} A top-down count works backwards from the target, caches each positive remaining distance once, "
                "and returns immediately for zero or a negative distance. How many positive remaining distances are cached?",
                len(memo) - 1,
                sum(any(sum(path) == floor - n for size in range(floor // min(moves) + 1)
                        for path in product(moves, repeat=size)) for n in range(1, floor + 1)),
                "Count only reachable positive states in the dependency graph. Repeated calls reuse the same cache entry."))
        else:
            result.append(Exercise(
                f"{description} How many legal ordered step sequences reach the target?",
                top_down, table[-1],
                f"Set the count at zero to one and sum the counts at legal predecessor positions. The target count is {top_down}."))
    return result


def closures():
    rows = ((2, (2, 3), "counter"), (7, (1, -2, 3), "counter"),
            (5, (2, 3, 4), "factories"), (6, (-1, 4, 3, 2), "factories"),
            (3, (4, -2, 8, 3), "alternating"), (11, (-3, 5, -4, 7, 2), "alternating"))
    result = []
    for start, increments, mode in rows:
        if mode == "counter":
            code = (f"function make() {{ let total = {start}; return x => (total += x); }}\n"
                    f"const bump = make();\n[{', '.join(f'bump({x})' for x in increments)}].at(-1);")
            values = list(accumulate(increments, initial=start))
            answer, oracle = values[-1], start + sum(increments)
            explanation = f"The returned function reuses its captured binding for every call. The final total is {answer}."
        elif mode == "factories":
            code = (f"function make(x) {{ return y => x + y; }}\n"
                    f"const jobs = {list(increments)}.map(make);\n"
                    f"jobs.reduce((total, job) => total + job({start}), 0);")
            makers = [lambda value, captured=x: captured + value for x in increments]
            answer = sum(make(start) for make in makers)
            oracle = len(increments) * start + sum(increments)
            explanation = f"Each call to make creates a new captured parameter. The sum of all calls is {answer}."
        else:
            which = ["first", "second"]
            code = (f"function make() {{ let total = {start}; return x => (total += x); }}\n"
                    "const first = make(), second = make();\n"
                    + "\n".join(f"{which[i % 2]}({x});" for i, x in enumerate(increments))
                    + "\nfirst(0) - second(0);")
            states = [start, start]
            for i, x in enumerate(increments):
                states[i % 2] += x
            answer, oracle = states[0] - states[1], sum(increments[::2]) - sum(increments[1::2])
            explanation = f"The two returned functions came from separate activations. Subtract their captured totals to obtain {answer}."
        result.append(Exercise(f"What numeric value does the final JavaScript expression evaluate to?\n\n```js\n{code}\n```",
                               answer, oracle, explanation))
    return result


def generators():
    rows = ((5, 2, "next"), (7, 3, "next"),
            (5, 2, "consume_then_sum"), (8, 3, "consume_then_sum"),
            (7, 2, "filter"), (9, 3, "filter"))
    result = []
    for size, count, mode in rows:
        stream = (n * n for n in range(size))
        if mode == "next":
            for _ in range(count):
                next(stream)
            answer, oracle = next(stream), count**2
            body = "What value does the next call return?"
            explanation = f"The generator has advanced past the first {count} values. Its next square is {answer}."
        elif mode == "consume_then_sum":
            for _ in range(count):
                next(stream)
            answer = sum(stream)
            oracle = sum(n * n for n in range(size)) - sum(n * n for n in range(count))
            body = "What result does sum(g) return now?"
            explanation = f"Summation uses only the values after the consumed prefix. They add to {answer}."
        else:
            filtered = (value for value in stream if value % count == 0)
            first = next(filtered)
            answer = sum(filtered)
            oracle = sum(k * k for k in range(1, size) if (k * k) % count == 0)
            body = (f"Wrap g in h = (value for value in g if value % {count} == 0). "
                    "Call next(h) once, then call sum(h). What is the sum?")
            explanation = f"The first matching square is {first}. After consuming it, only later matching squares contribute. Their total is {answer}."
        initial = f"In Python, set g = (n * n for n in range({size}))."
        if mode != "filter":
            initial += f" Call next(g) {count} times."
        result.append(Exercise(f"{initial} {body}", answer, oracle, explanation))
    return result


def subsets():
    rows = ((("a", "b", "c"), "all", 0), (("red", "blue", "gold", "green"), "all", 0),
            ((2, 4, 6, 8, 9), "size", 3), ((1, 3, 5, 7, 9, 11), "size", 4),
            ((1, 3, 4, 6, 8, 9), "sum", 13), ((2, 5, 7, 9, 11, 14, 17), "sum", 26))
    exercises = []
    for values, mode, target in rows:
        def backtrack(index, selected):
            if index == len(values):
                if mode == "size":
                    return int(len(selected) == target)
                if mode == "sum":
                    return int(sum(selected) == target)
                return 1
            return backtrack(index + 1, selected) + backtrack(index + 1, (*selected, values[index]))

        answer = backtrack(0, ())
        initial = f"Each of {list(values)} may be included once. Treat the result as a set, regardless of order."
        if mode == "all":
            oracle = 2 ** len(values)
            prompt = f"{initial} How many subsets are there, including the empty set?"
            explanation = f"Each element gives an independent include-or-skip choice, producing {answer} subsets."
        elif mode == "size":
            oracle = sum(1 for _ in combinations(values, target))
            prompt = f"{initial} How many subsets have exactly {target} elements?"
            explanation = f"Count one result every time the recursion reaches the end with exactly {target} included elements. This counts {answer} subsets."
        else:
            oracle = sum(sum(group) == target for size in range(len(values) + 1) for group in combinations(values, size))
            prompt = f"{initial} How many subsets sum to {target}?"
            explanation = f"Generate each subset with an include-or-skip branch, then retain the subsets whose sum is {target}. There are {answer}."
        exercises.append(Exercise(prompt, answer, oracle, explanation))
    return exercises


def processes():
    rows = (((3, 2), "stacks", 0), ((4, 3, 2), "stacks", 0),
            ((2, 4, 3), "sharing", 2), ((3, 5, 2, 1), "sharing", 2),
            ((2, 4, 3, 5), "pairs", 0), ((5, 2, 4, 3, 2), "pairs", 0))
    exercises = []
    for groups, mode, target in rows:
        workers = [(p, t) for p, count in enumerate(groups, 1) for t in range(count)]
        intro = f"There are {len(groups)} separate processes. In process-number order they have {list(groups)} threads."
        if mode == "stacks":
            answer, oracle = len(workers), sum(groups)
            prompt = f"{intro} Each thread has one private stack. How many stacks exist?"
            explanation = f"Add the thread counts, accounting for one stack per thread. The total is {answer}."
        elif mode == "sharing":
            answer = sum(p == target for p, _ in workers)
            oracle = groups[target - 1]
            prompt = f"{intro} Process {target} creates a global variable in its address space. How many threads can address that variable directly without shared memory or interprocess communication?"
            explanation = f"All threads in process {target} share that address space. Threads in other processes have their own address spaces. This gives {answer} threads."
        else:
            answer = sum(p1 == p2 for ((p1, _), (p2, _)) in combinations(workers, 2))
            oracle = sum(n * (n - 1) // 2 for n in groups)
            prompt = f"{intro} How many unordered pairs of distinct threads share an address space, assuming every process has its own address space?"
            explanation = f"For a process with n threads, count n(n-1)/2 pairs. Add the per-process counts to obtain {answer}."
        exercises.append(Exercise(prompt, answer, oracle, explanation))
    return exercises


def promises():
    rows = ((4, (3, 2), "await_chain"), (7, (4, 3), "await_chain"),
            (6, (3, 5), "catch"), (11, (5, 3), "catch"),
            (2, (3, 4, 5), "all"), (5, (2, 8, 3), "all"))
    exercises = []
    for initial, values, mode in rows:
        if mode == "await_chain":
            addend, multiplier = values
            code = (f"async function run() {{\n  const x = await Promise.resolve({initial});\n"
                    f"  const y = await Promise.resolve(x + {addend});\n  return y * {multiplier};\n}}\nrun();")
            answer = (initial + addend) * multiplier
            oracle = initial * multiplier + addend * multiplier
            explanation = f"Each await yields the fulfilled value. Add first, then multiply. The promise fulfills with {answer}."
        elif mode == "catch":
            subtract, factor = values
            code = (f"Promise.reject({initial})\n  .then(x => x - {subtract})\n"
                    f"  .catch(x => x + {subtract})\n  .then(x => x * {factor});")
            answer = (initial + subtract) * factor
            oracle = initial * factor + subtract * factor
            explanation = f"The first success handler is skipped. The catch recovers with the rejection value plus the addend, then the final handler multiplies it to {answer}."
        else:
            first, second, third = values
            code = (f"async function run() {{\n  const a = Promise.resolve({initial} + {first});\n"
                    f"  const b = Promise.resolve({second} * {third});\n"
                    "  const [x, y] = await Promise.all([b, a]);\n  return x - y;\n}\nrun();")
            answer = second * third - (initial + first)
            oracle = second * third - initial - first
            explanation = f"Promise.all reports values in input order. The first result is from b. Subtracting a gives {answer}."
        exercises.append(Exercise(f"With what numeric value does the final JavaScript promise fulfill?\n\n```js\n{code}\n```",
                                  answer, oracle, explanation))
    return exercises


SKILLS = {
    "x_http_https": (http, "http-semantics+rfc-status-and-method-cross-check",
        ("Look for the HTTP method or response condition stated in the scenario.",
         "Separate the HTTP rule from the encrypted transport, then match the specific method guarantee or response condition.")),
    "acid_properties": (acid, "transaction-invariants+fixed-scenario-key",
        ("Identify which part of the transaction contract the scenario challenges.",
         "Ask whether the failure concerns a partial update, a violated invariant, cross-transaction observation, or loss after commit.")),
    "x_advanced_trie": (trie, "trie-operations+prefix-enumeration",
        ("Shared prefixes correspond to shared character nodes.",
         "Trace the requested path, mark word endings independently of child nodes, and keep any prefix still needed by another word.")),
    "x_kadane_s_algorithm": (kadane, "kadane-recurrence+exhaustive-interval-enumeration",
        ("Track the best nonempty sum ending at the current index.",
         "Compare extending the previous segment with starting fresh, and update the global maximum only when the new ending sum is larger.")),
    "x_memoization_vs_tabulation": (memoization, "top-down-memo+bottom-up-or-enumeration",
        ("A subproblem can be represented by its remaining distance.",
         "Start with the base case, consider each permitted predecessor, and keep one count per reachable state.")),
    "x_javascript_typescript_closures": (closures, "binding-state-simulation+independent-arithmetic",
        ("A closure keeps a reference to a binding created by its enclosing call.",
         "Track the bindings created by each factory call and record which binding each returned function reads or changes.")),
    "x_python_generators": (generators, "python-generator-execution+finite-sequence-arithmetic",
        ("A generator resumes from its most recent suspension point.",
         "Mark which source values have already been consumed, then apply any filter only to the remaining values.")),
    "x_recursion_and_backtracking_subsets": (subsets, "include-exclude-recursion+closed-form-or-combinations",
        ("Every element offers one include-or-skip choice.",
         "Follow those choices to a leaf, and count that leaf only when it satisfies the requested condition.")),
    "x_processes_and_threads": (processes, "thread-enumeration+per-process-counting",
        ("Mark what belongs to the process and what belongs to an individual thread.",
         "Group threads by the process that owns them. Shared address spaces create within-group pairs only.")),
    "x_promises_async_await": (promises, "promise-data-flow+independent-arithmetic",
        ("Follow each value through the fulfillment or rejection path it actually takes.",
         "Skip success handlers for a rejection until a recovery handler runs. For a group of promises, keep the input order.")),
}


def generate(seed=0):
    rng = Random(seed)
    items = [item(skill, index, exercise, hints, method, rng)
             for skill, (builder, method, hints) in SKILLS.items()
             for index, exercise in enumerate(builder(), start=1)]
    if problems := check_spread(items):
        raise ValueError(problems)
    return sorted(items, key=lambda item: item["id"])


if __name__ == "__main__":
    write_items(FAMILY, generate())
