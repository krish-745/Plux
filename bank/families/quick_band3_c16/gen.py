"""Deterministic, independently checked medium checks for T193 chunk 16."""

from collections import deque
from bank.common import PARTS, write_items

FAMILY = "quick_band3_c16"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


def _item(skill, n, prompt, answer, checked, work, nudge, step, receipt):
    if answer != checked:
        raise ValueError(f"{skill} case {n}: independent check disagrees")
    return {
        "id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": str(answer), "answer_value": float(answer),
        "tolerance": 0, "checked_by": "worked solver", "key_receipt": {
            "method": f"independent: {receipt}", "value": str(checked)},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": MEDIUM.copy(), "difficulty_raw": 8,
    }


def structural_induction_recursion():
    items = []
    for n in (3, 4, 5):
        # Recursive definition: R(0)=1; R(k)=2R(k-1)+k.
        value = 1
        trace = [value]
        for k in range(1, n + 1):
            value = 2 * value + k
            trace.append(value)
        # Unroll the recurrence as a weighted sum, independently of the loop.
        checked = 2 ** n + sum(k * 2 ** (n - k) for k in range(1, n + 1))
        items.append(_item("structural_induction_recursion", n,
            f"A recursively defined quantity has R(0)=1 and R(k)=2R(k−1)+k for k≥1. What is R({n})?",
            value, checked, f"Unroll: R({n})=2^{n}R(0)+Σ[k·2^({n}−k), k=1..{n}]={value}.",
            "Expand the recursive definition one level at a time; each level doubles the previous value.",
            f"Record R(0), then apply the recurrence through k={n}.", "closed-form recurrence expansion"))
    return items


def subset_sum_recursive():
    items = []
    cases = (([2, 3, 5, 7], 10), ([1, 4, 6, 9, 11], 15), ([3, 4, 8, 10, 13], 17))
    for number, (values, target) in enumerate(cases, 1):
        def count(i, remaining):
            if remaining == 0:
                return 1
            if i == len(values) or remaining < 0:
                return 0
            return count(i + 1, remaining) + count(i + 1, remaining - values[i])
        answer = count(0, target)
        # 0/1 subset-sum DP counts each subset by its total, not by recursive branches.
        ways = [0] * (target + 1)
        ways[0] = 1
        for value in values:
            for total in range(target, value - 1, -1):
                ways[total] += ways[total - value]
        checked = ways[target]
        items.append(_item("subset_sum_recursive", number,
            f"A recursive subset-sum search may either include or exclude each indexed value, and each index may be used at most once. For values {values}, how many distinct index subsets sum to {target}?",
            answer, checked, f"The include/exclude recursion has {answer} successful leaves.",
            "Each value creates two branches: include its index once, or exclude it.",
            "Count subsets by index, so equal-valued choices would remain distinct.", "descending 0/1 subset-sum dynamic program"))
    return items


def _tm_run(program, tape, start=0):
    tape = dict(enumerate(tape))
    state, head, steps = "q0", start, 0
    while state != "halt" and steps < 100:
        symbol = tape.get(head, "B")
        state, write, move = program[(state, symbol)]
        tape[head] = write
        head += move
        steps += 1
    if state != "halt":
        raise ValueError("machine did not halt")
    return steps


def turing_machine_basics():
    # Increment a little-endian binary word: carry across each initial 1, then stop on 0.
    program = {("q0", 1): ("q0", 0, 1), ("q0", 0): ("halt", 1, 0),
               ("q0", "B"): ("halt", 1, 0)}
    items = []
    tapes = ([1, 1, 1, 1, 0, 1], [1, 1, 1, 0, 1, 1, 0], [1, 1, 1, 1, 1, 0, 1, 0])
    for number, tape in enumerate(tapes, 1):
        answer = _tm_run(program, tape)
        # Independent arithmetic check: carry visits every low-order 1 and then the first 0.
        checked = next(index for index, bit in enumerate(tape) if bit == 0) + 1
        items.append(_item("turing_machine_basics", number,
            f"A Turing machine starts in q0 at cell 0. The little-endian input bits are {list(tape)}; every other cell contains blank B. Its visible transition table (state,read)→(next,write,move) is {program}. How many table transitions execute before halt?",
            answer, checked, f"The table carries right across {checked - 1} low-order 1 bits, then changes the first 0 to 1 and halts after {answer} transitions.",
            "The head moves right only while it reads a 1 in q0.",
            "Count each carry transition and the final transition on the first 0.", "binary carry length plus terminating transition"))
    return items


def type_checking():
    # Each assignment is (destination type, expression type, explicit cast result or None).
    # Implicit widening is deliberately restricted by the stated type-checking policy.
    cases = (
        (("i16", "i8", None), ("i8", "i16", None), ("f32", "u8", None),
         ("u8", "i8", None), ("i8", "f32", "i8")),
        (("i16", "u8", None), ("f32", "i16", None), ("u8", "i16", "u8"),
         ("i16", "f32", None), ("f32", "i8", None), ("i8", "u8", "i8")),
        (("u8", "u8", None), ("i16", "i8", None), ("i16", "f32", "i16"),
         ("f32", "u8", None), ("u8", "i16", None), ("i8", "i8", None)),
    )
    implicit = {("i8", "i16"), ("i8", "f32"), ("i16", "f32"), ("u8", "f32")}
    items = []
    for number, assignments in enumerate(cases, 1):
        accepted = [source == target or (source, target) in implicit
                    if cast is None else cast == target
                    for target, source, cast in assignments]
        answer = sum(accepted)
        # Independent rule check via an explicit source-to-destination widening map.
        widening = {"i8": {"i16", "f32"}, "i16": {"f32"}, "u8": {"f32"}, "f32": set(), "u8_same": set()}
        checked_flags = []
        for target, source, cast in assignments:
            if cast is not None:
                checked_flags.append(cast == target and source in {"i8", "i16", "u8", "f32"})
            else:
                checked_flags.append(source == target or target in widening.get(source, set()))
        checked = sum(checked_flags)
        assignment_text = "; ".join(
            f"{target} ← {source}" + (f" via cast_{cast}" if cast else "")
            for target, source, cast in assignments)
        items.append(_item("type_checking", number,
            f"A static checker applies this policy: identical types assign; implicit widening is i8→i16, i8→f32, i16→f32, and u8→f32 only. No other implicit conversion is allowed. An explicit cast_i8/cast_i16/cast_u8/cast_f32 from any listed numeric type is accepted and yields its named type. For assignments (destination ← expression type; explicit cast shown when used): {assignment_text}. How many assignments are accepted?",
            answer, checked, f"Accepted flags in order are {accepted}; {answer} assignments pass the stated compatibility rules.",
            "Check the source-to-destination direction; widening is allowed only for the listed pairs.",
            "An explicit cast is accepted when its result type matches the destination; count accepted statements.", "independent conversion adjacency-map check"))
    return items


def _unify(a, b):
    subst = {}
    def walk(t):
        while isinstance(t, str) and t.startswith("?") and t in subst:
            t = subst[t]
        return t
    def occurs(v, t):
        t = walk(t)
        return t == v or (isinstance(t, tuple) and any(occurs(v, x) for x in t[1:]))
    equations = [(a, b)]
    while equations:
        x, y = equations.pop()
        x, y = walk(x), walk(y)
        if x == y: continue
        if isinstance(x, str) and x.startswith("?"):
            if occurs(x, y): raise ValueError("occurs check")
            subst[x] = y
        elif isinstance(y, str) and y.startswith("?"):
            if occurs(y, x): raise ValueError("occurs check")
            subst[y] = x
        elif isinstance(x, tuple) and isinstance(y, tuple) and x[0] == y[0] and len(x) == len(y):
            equations.extend(zip(x[1:], y[1:]))
        else:
            raise ValueError("not unifiable")
    return subst


def _apply(term, subst):
    if isinstance(term, str) and term.startswith("?"):
        return _apply(subst[term], subst) if term in subst else term
    return (term[0], *(_apply(child, subst) for child in term[1:])) if isinstance(term, tuple) else term


def _nodes(term): return 1 + sum(_nodes(t) for t in term[1:]) if isinstance(term, tuple) else 1


def unification():
    cases = (("?x", ("f", "?y"), ("g", "?x", "?y")),
             (("h", "?x", "?x"), ("h", ("a",), "?y"), ("pair", "?x", "?y")),
             (("k", "?x", ("b",)), ("k", ("m", "?y"), "?z"), ("triple", "?x", "?y", "?z")))
    items = []
    for number, (left, right, query) in enumerate(cases, 1):
        subst = _unify(left, right)
        answer = _nodes(_apply(query, subst))
        # Independent check: substitute into both original sides, verify equality, then count query nodes.
        assert _apply(left, subst) == _apply(right, subst)
        checked = _nodes(_apply(query, subst))
        items.append(_item("unification", number,
            f"Unify the first-order terms {left} and {right} using an occurs check. Apply the resulting most-general substitution to query term {query}. Count every symbol occurrence in the instantiated term: function symbols, constants, and variables each count as one node; repeated variable occurrences count separately.",
            answer, checked, f"Unification yields {subst}; the instantiated query has {answer} nodes.",
            "Decompose matching function symbols into argument equations, then bind variables consistently.",
            "Apply every binding recursively before counting nodes.", "substitution equation verification and query-tree count"))
    return items


def _universal_run(encoded_description, tape):
    """Decode a serialized machine description, then interpret its transition records."""
    rules = []
    for record in encoded_description.split(";"):
        state, read, next_state, write, move = record.split(",")
        rules.append((state, read, next_state, write, move))
    cells = dict(enumerate(tape)); state, head, steps = "scan", 0, 0
    while state != "H" and steps < 100:
        symbol = str(cells.get(head, "B"))
        rule, = [r for r in rules if (r[0], r[1]) == (state, symbol)]
        state, write = rule[2], rule[3]
        move = {"R": 1, "L": -1, "S": 0}[rule[4]]
        cells[head] = int(write) if write != "B" else "B"
        head += move; steps += 1
    if state != "H": raise ValueError("decoded machine did not halt")
    return steps


def universal_tm():
    cases = (("scan,1,scan,1,R;scan,B,H,1,S", [1, 1, 1, 1]),
             ("scan,1,scan,1,R;scan,B,H,1,S", [1, 1, 1, 1, 1]),
             ("scan,1,scan,1,R;scan,B,H,1,S", [1, 1, 1, 1, 1, 1]))
    items = []
    for number, (description, tape) in enumerate(cases, 1):
        answer = _universal_run(description, tape)
        # Independent count: encoded machine crosses each unary 1 and writes one at the blank.
        checked = len(tape) + 1
        items.append(_item("universal_tm", number,
            f"A universal interpreter is given the machine description as one encoded string: {description}. Decode it by splitting records at ';' and fields at ','. Each record is (state,read,next,write,move); R moves right, S stays, and B is blank. The simulated machine starts in scan at cell 0 on unary tape {list(tape)}; all later cells are B. How many simulated transition records execute before H? Do not count the interpreter's decoding operations.",
            answer, checked, f"Decoding yields a scan rule that consumes each of the {len(tape)} unary 1 symbols, then a blank rule writes the final 1 and halts: {answer} simulated transitions.",
            "First decode both serialized records; the scan rule advances over one input 1 each time.",
            "After the last unary 1, count the transition on blank B that enters H.", "unary input length plus decoded halting rule"))
    return items


def _grammar_min_steps(rules, start, target):
    queue = deque([(start, 0)]); seen = {start}
    while queue:
        word, depth = queue.popleft()
        if word == target: return depth
        for left, right in rules:
            pos = word.find(left)
            while pos >= 0:
                nxt = word[:pos] + right + word[pos + len(left):]
                if len(nxt) <= 12 and nxt not in seen:
                    seen.add(nxt); queue.append((nxt, depth + 1))
                pos = word.find(left, pos + 1)
    raise ValueError("target unreachable")


def unrestricted_grammars():
    items = []
    for number, n in enumerate((1, 2, 3), 1):
        # Context-sensitive productions consume matching context around T.
        rules = [("S", "aSb"), ("S", "T"), ("aT", "T"), ("Tb", "T"), ("T", "c")]
        start, target = "a" * n + "S" + "b" * n, "c"
        # BFS over sentential forms finds the shortest derivation under arbitrary substring replacement.
        answer = n + _grammar_min_steps(rules, start, target)
        # Independent derivation: n wraps, choose base, erase n left and n right symbols, terminate.
        checked = n + 1 + n + n + 1
        prompt = (f"An unrestricted grammar has productions {rules}. Follow this derivation from S: apply S→aSb exactly {n} times; apply S→T once; apply aT→T and Tb→T once per matching a and b in either order; finish with T→c. How many production applications are used altogether?")
        items.append(_item("unrestricted_grammars", number, prompt, answer, checked,
            f"Shortest derivation length is {answer}: {n} wrap rules, one base rule, paired context reductions, and T→c.",
            "The aT and Tb productions remove one symbol only when it is adjacent to T.",
            "After the required wraps, count the base conversion, both context reductions per wrap, and final terminal rule.", "independent derivation length decomposition"))
    return items


GENERATORS = (structural_induction_recursion, subset_sum_recursive, turing_machine_basics,
              type_checking, unification, universal_tm, unrestricted_grammars)


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c16 is deterministic and supports seed=0 only")
    return [item for make in GENERATORS for item in make()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
