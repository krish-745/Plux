"""Deterministic medium and hard checks for missing T193 CS bands."""
from bank.common import PARTS, write_items

FAMILY = "quick_fd_c09"
SKILLS = ("church_turing_thesis", "csg", "db_architecture", "dbms_vs_files")


def _numeric(skill, band, number, prompt, answer, checked, work, method, nudge, step):
    if answer != checked:
        raise ValueError(f"{skill} {band} {number}: independent check disagrees ({answer} != {checked})")
    raw = 8 if band == "medium" else 12
    part = raw // 4
    value = str(answer)
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": value, "answer_value": int(answer), "tolerance": 0,
        "checked_by": method, "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{work} Therefore the answer is {value}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, (part,) * 4, strict=True)), "difficulty_raw": raw,
    }


def _thesis(band, number, options, target, explanation, nudge, step):
    # The planted feature is carried in typed properties and independently pinned to the rendered option.
    matches = [i for i, option in enumerate(options) if option["properties"] == target]
    if len(matches) != 1:
        raise ValueError("thesis fixture must plant exactly one matching property set")
    key = "ABCD"[matches[0]]
    rendered = [option["claim"] for option in options]
    checked = [i for i, claim in enumerate(rendered) if _classify_claim(claim)]
    if len(checked) != 1 or checked[0] != matches[0]:
        raise ValueError(f"rendered thesis classifier mismatch: {checked=} {matches=}")
    if rendered.count(options[matches[0]]["claim"]) != 1:
        raise ValueError("planted thesis claim must render once")
    raw = 8 if band == "medium" else 12
    part = raw // 4
    return {
        "id": f"g_{FAMILY}_church_turing_thesis_{band}_{number:02d}", "family": FAMILY,
        "question_text": (
            f"During a {band}-level review, {('a course note defines an effective procedure' if number == 1 else 'a researcher checks the scope of a computability claim' if number == 2 else 'a student asks whether the thesis promises speed')}. "
            "Under the stated course model, select the one claim that correctly states the Church-Turing thesis "
            "about effective computability, without adding an efficiency promise or oracle."
        ),
        "source_kind": "generated", "needs_figure": False, "format": "mcq",
        "options": rendered, "answer": key, "distractor_reasons": [
            "" if "ABCD"[i] == key else "It changes the thesis scope or asserts a different kind of claim."
            for i in range(4)
        ],
        "checked_by": "typed formal-scope property match",
        "key_receipt": {"method": "independent: rendered-claim property scan", "value": "ABCD"[checked[0]],
                        "planted_property": "effective computability thesis"},
        "solution": f"{explanation} The matching claim is option {key}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": "church_turing_thesis", "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, (part,) * 4, strict=True)), "difficulty_raw": raw,
    }


def _classify_claim(claim):
    text = claim.casefold()
    effective = "effective" in text or "effectively" in text
    machine = "turing" in text and "comput" in text
    computability = "comput" in text
    disqualifier = any(term in text for term in ("oracle", "efficiently solvable", "polynomial-time", "theorem", "axioms"))
    return effective and machine and computability and not disqualifier


def _thesis_items(band):
    if band == "medium":
        fixtures = [
            ({"effective_procedure", "computability", "thesis"}, "Every function computable by an effective procedure can be computed by a Turing machine, and vice versa.", "Both directions identify the same computability boundary; no speed claim is made.", "Separate computability from computational efficiency.", "Check that the statement concerns effective procedures and Turing computability."),
            ({"effective_procedure", "computability", "thesis"}, "A function is effectively computable exactly when some Turing machine computes it, under the ordinary finite algorithm model.", "The equivalence addresses which functions can be computed, not how quickly.", "Look for an equivalence about existence of a procedure.", "Do not infer a complexity bound from an existence claim."),
            ({"effective_procedure", "computability", "thesis"}, "Every effective calculation is Turing-computable.", "This is the effective-procedure/computability connection.", "Ask what property the machine must preserve.", "Runtime is outside this claim's scope."),
        ]
        shifts = (3, 2, 1)
    else:
        fixtures = [
            ({"effective_procedure", "computability", "thesis"}, "A function has an effective procedure exactly when a Turing machine computes it; the equivalence concerns computability, not feasible runtime.", "Both directions of the stated equivalence are needed, while the wording explicitly limits the claim to computability.", "Check both directions and the boundary between computability and efficiency.", "An equivalence has two directions; confirm neither is replaced by a speed guarantee."),
            ({"effective_procedure", "computability", "thesis"}, "If a procedure is effective, a Turing machine computes the same function; this says nothing about a practical time bound or implementation cost.", "This gives one direction and explicitly avoids an efficiency promise.", "For the one-way formulation, check effective procedure and Turing computability.", "Do not infer that the matching machine is fast."),
            ({"effective_procedure", "computability", "thesis"}, "Every effectively computable function is Turing-computable, even when the shortest matching computation is impractical on real hardware.", "The claim covers computability and explicitly allows impractical runtime.", "Separate existence of a computation from its resource cost.", "The thesis does not assert an efficient implementation."),
        ]
        shifts = (0, 3, 2)
    decoys = [
        {"claim": "Because an effective procedure can be modeled by a Turing machine, the thesis proves every such problem has a polynomial-time algorithm, and every equivalent formalism must use the same number of steps.", "properties": {"efficient", "polynomial"}},
        {"claim": "A machine equipped with a noncomputable oracle can decide any set by querying that oracle.", "properties": {"oracle", "computability"}},
        {"claim": "The equivalence between effective procedures and Turing machines follows as a theorem from any chosen axioms.", "properties": {"equivalence_theorem", "formal_model"}},
    ]
    for i, (props, correct, rationale, nudge, step) in enumerate(fixtures, 1):
        distractors = decoys.copy()
        if (band, i) in {("medium", 2), ("hard", 3)}:
            distractors[0] = {
                "claim": "Every effective procedure has an equivalent polynomial-time Turing computation.",
                "properties": {"efficient", "polynomial"},
            }
        options = distractors + [{"claim": correct, "properties": props}]
        shift = shifts[i - 1]
        options = options[shift:] + options[:shift]
        yield _thesis(band, i, options, props, rationale, nudge, step)


def _csg(band):
    if band != "medium":
        return []
    fixtures = [
        (("S", "S -> aAb; A -> aB; aB -> ab", [("S", "aAb"), ("A", "aB"), ("aB", "ab")], 3),
         {"aabb"},
         "How many distinct terminal strings are reachable from S in exactly three rewrites using S -> aAb, A -> aB, and context-sensitive rule aB -> ab?",
         "The final production needs a immediately before B; it rewrites the substring aB in aaBb."),
        (("S", "S -> aA | bB; A -> aa; B -> bb", [("S", "aA"), ("S", "bB"), ("A", "aa"), ("B", "bb")], 2),
         {"aaa", "bbb"},
         "Using S -> aA | bB, A -> aa, and B -> bb, how many distinct terminal strings are reachable from S in exactly two rewrites?",
         "Branch on S first, then apply the only rule for the remaining nonterminal."),
        (("S", "S -> aA | bB; A -> aa; B -> bb", [("S", "aA"), ("S", "bB"), ("A", "aa"), ("B", "bb")], 2),
         {"aA", "bB", "aaa", "bbb"},
         "Using S -> aA | bB, A -> aa, and B -> bb, how many distinct sentential forms occur at depth one or two?",
         "Collect forms at both depths and deduplicate."),
    ]
    out = []
    for i, ((start, rules_text, rules, depth), expected, prompt, nudge) in enumerate(fixtures, 1):
        answer = len(expected)
        if i < 3:
            checked = _bounded_csg(rules, start, depth, exact=True, terminal_only=True)
        else:
            checked = _bounded_csg(rules, start, depth, exact=False, terminal_only=False)
        if i == 1:
            work = ("Bounded search applies rules at each matching substring. The context rule aB -> ab "
                    "fires inside aaBb; Bb alone does not match.")
        elif i == 2:
            work = "At depth two, the branches finish as aaa and bbb."
        else:
            work = "Depth one has aA and bB; depth two adds aaa and bbb, for four distinct forms."
        out.append(_numeric("csg", band, i, prompt, answer, checked, work,
                            "bounded context-sensitive derivation search", nudge,
                            "Apply each rule at each matching substring; context symbols must remain adjacent."))
    return out


def _rewrite(form, rules):
    results = set()
    for lhs, rhs in rules:
        offset = 0
        while (index := form.find(lhs, offset)) >= 0:
            results.add(form[:index] + rhs + form[index + len(lhs):])
            offset = index + 1
    return results


def _bounded_csg(rules, start, depth, exact, terminal_only):
    frontier = {start}
    reached = set()
    for _ in range(depth):
        frontier = {candidate for form in frontier for candidate in _rewrite(form, rules)}
        reached |= frontier
    candidates = frontier if exact else reached
    if terminal_only:
        candidates = {form for form in candidates if form.islower()}
    return len(candidates)


def _architecture(band):
    if band != "medium":
        return []
    fixtures = [(3, 1, 2), (4, 2, 3), (2, 1, 1)]
    out = []
    for i, (physical_changes, dependent_mappings, preserved_views) in enumerate(fixtures, 1):
        mapping_edges = {f"P{j}": {f"M{j}"} for j in range(1, dependent_mappings + 1)}
        answer = 1 + dependent_mappings
        changed_details = [f"P{j}" for j in range(1, physical_changes + 1)]
        checked = len(_affected_schema_nodes(mapping_edges, changed_details))
        question = (f"A database changes {physical_changes} physical storage details. Exactly {dependent_mappings} "
                    f"logical-to-physical mappings depend on those details; the logical schema is unchanged. "
                    f"{preserved_views} external views still map to the same logical schema. Count the physical schema "
                    "definition and affected mappings that must be revised.")
        work = (f"The logical schema and external views remain valid. Revise the physical schema once and each of "
                f"the {dependent_mappings} affected mappings, for {answer} changes.")
        out.append(_numeric("db_architecture", band, i, question, answer, checked, work,
                            "schema dependency enumeration",
                            "Trace only mappings that depend on changed physical details.",
                            "Keep logical and external definitions fixed; count physical schema plus impacted mappings."))
    return out


def _affected_schema_nodes(mapping_edges, changed_details):
    pending = list(changed_details)
    reached = set()
    while pending:
        node = pending.pop()
        if node in reached:
            continue
        reached.add(node)
        pending.extend(mapping_edges.get(node, ()))
    return {"physical_schema"} | {node for node in reached if node.startswith("M")}


def _file_store(band):
    if band != "medium":
        return []
    fixtures = [(12, 8, 5), (20, 7, 4), (15, 9, 6)]
    out = []
    for i, (initial, delta_a, delta_b) in enumerate(fixtures, 1):
        written = (initial + delta_a, initial + delta_b)
        answer = delta_a
        checked = _replay_file_schedule(initial, delta_a, delta_b)
        question = (f"A file-based account record starts at balance {initial}. R1 reads it; then R2 reads the same "
                    f"balance. R1 adds {delta_a} and writes. R2 adds {delta_b} to its stale copy and writes last. "
                    f"The correct balance after both increments is {initial + delta_a + delta_b}. "
                    "How many balance units are missing from the final file?")
        work = (f"R1 writes {written[0]}. R2's stale read leads it to write {written[1]}, overwriting R1's increment. "
                f"The serial result is {initial + delta_a + delta_b}; the file is short by {answer}.")
        out.append(_numeric("dbms_vs_files", band, i, question, answer, checked, work,
                            "stale-write schedule replay",
                            "Compare the values each transaction read with the writes that reach the file.",
                            "Replay the writes, then compare the stored value against the serial total."))
    return out


def _replay_file_schedule(initial, delta_a, delta_b):
    snapshots = {"R1": initial, "R2": initial}
    writes = [(snapshots["R1"] + delta_a), (snapshots["R2"] + delta_b)]
    stored = writes[-1]
    serial_invariant = initial + delta_a + delta_b
    return serial_invariant - stored


def generate(seed=0):
    items = []
    items.extend(_thesis_items("medium"))
    items.extend(_csg("medium"))
    items.extend(_architecture("medium"))
    items.extend(_file_store("medium"))
    items.extend(_thesis_items("hard"))
    return sorted(items, key=lambda item: item["id"])


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
