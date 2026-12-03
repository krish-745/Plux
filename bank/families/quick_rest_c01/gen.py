"""Build exact, independently checked quick checks for objective CS leaves."""

from collections import Counter

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_rest_c01"


def cases():
    adt = (
        ("stack", ("push(x)", "pop()"), ("array[capacity]", "top = top + 1"), 2),
        ("queue", ("enqueue(x)", "dequeue()", "is_empty()"), ("front = (front + 1) % n", "items[rear] = x"), 3),
        ("set", ("insert(x)", "contains(x)"), ("buckets[hash(x)]", "resize_if_needed()", "probe_next_slot()"), 2),
    )
    for name, interface, implementation, answer in adt:
        yield "adt_interface_vs_implementation", Case(
            f"A {name} ADT has these notes: {interface + implementation}. Count the entries that are abstract operations a caller can invoke; storage declarations and update steps are implementation details.",
            f"The caller-visible operations are {interface}; storage declarations and update steps are internal. The count is {len(interface)}.", len(interface), answer,
            "enumerate explicitly designated ADT interface operations",
            "Separate caller-invoked abstract operations from storage declarations and update steps.",
            "Count each named public operation once; exclude representation details.")

    binary = ((3, 5, 2, 2), (4, 2, 3, 2), (2, 3, 4, 3))
    for size, count, read, expected in binary:
        actual = min(count, read)
        yield "c_file_binary_io", Case(
            f"At the start of a binary file with {count} records of {size} bytes each, code calls `fread(buf, {size}, {read}, fp)`. With a sufficiently large buffer and no I/O error, what integer does the call return?",
            f"`fread` returns one count per complete element: min({count} available, {read} requested) = {actual} records.",
            actual, expected, "fread complete-record count",
            "The return value counts complete elements, not bytes.",
            f"Enumerate the {read} requested records and count those backed by the {count} records in the short file.")

    applications = (
        ((("finance: score card-fraud alerts from 25 million transactions per day", 25_000_000), ("healthcare: forecast admissions from 12 million records per day", 12_000_000), ("logistics: route 800 parcels per day", 800)), 2),
        ((("marketing: recommend films from 30 million viewing events per day", 30_000_000), ("IoT: predict factory faults from a continuous stream of 40 million sensor events per day", 40_000_000), ("personal: compress one image at a time", 1), ("marketing: rank search results from 15 million queries per day", 15_000_000)), 3),
        ((("IoT: monitor irrigation using 20 million field-sensor readings per day", 20_000_000), ("marketing: segment customers from 3 million monthly profiles", 3_000_000), ("finance: flag transfers in a continuous stream of 18 million events per day", 18_000_000), ("transport: estimate city traffic from 11 million device pings per day", 11_000_000)), 3),
    )
    threshold = 10_000_000
    for examples, expected_count in applications:
        measured = sum(volume >= threshold for _, volume in examples)
        rendered = tuple(name for name, _ in examples)
        yield "bigdata_applications", Case(
            f"For this check, call a workload big data when it handles at least {threshold:,} records or events per day. Count the workloads meeting that scale: {rendered}.",
            f"Compare each concrete workload with {threshold:,} records or events per day; {measured} meet the stated scale.",
            measured, expected_count, "enumerate application workload scales",
            f"Use the supplied scale rule: at least {threshold:,} records or events per day.",
            "Compare each stated workload volume with the cutoff, then count those at or above it.")

    operations = (
        (("union", "intersection", "complement"), 1),
        (("union", "intersection", "difference", "complement", "concatenation"), 2),
        (("intersection", "complement", "reversal", "union"), 2),
    )
    for ops, answer in operations:
        closed = {"union", "concatenation", "reversal"}
        measured = len([op for op in ops if op in closed])
        yield "cfl_closure_properties", Case(
            f"For context-free languages, count the operations in this list under which the class is closed: {ops}.",
            f"CFLs are closed under union, concatenation and reversal among these listed operations; {measured} qualify.",
            measured, answer, "enumerate CFL closure operations in supplied list",
            "CFLs are closed under union, concatenation and reversal; intersection and complement are not generally closed.",
            "Count only union, concatenation and reversal wherever each appears.")

    hierarchy = (
        ("pairs", (("regular", "type 3"), ("context-free", "type 1"), ("context-sensitive", "type 2")), 1),
        ("pairs", (("unrestricted", "type 0"), ("regular", "type 3"), ("context-free", "type 2"), ("context-sensitive", "type 2")), 3),
        ("rules", (("A -> aB"), ("AB -> a"), ("S -> aSb"), ("aA -> b")), 2),
    )
    type_number = {"regular": 3, "context-free": 2, "context-sensitive": 1, "unrestricted": 0}
    for form, examples, answer in hierarchy:
        if form == "pairs":
            measured = sum(type_number[name] == int(kind.split()[-1]) for name, kind in examples)
            prompt = f"Count the correctly matched Chomsky hierarchy class/type pairs in this list: {examples}."
            explanation = f"The correct pairings in the list number {measured}."
            nudge = "Type 3 is regular, type 2 context-free, type 1 context-sensitive and type 0 unrestricted."
            step = "Check every pair against the class-to-type mapping and count the matches."
        else:
            measured = sum(len(rule.split(" -> ", 1)[0]) == 1 and rule.split(" -> ", 1)[0].isupper() for rule in examples)
            prompt = f"Here are candidate productions, with uppercase letters denoting nonterminals: {examples}. How many satisfy the left-side requirement for a type-2 grammar?"
            explanation = f"A type-2 production has exactly one nonterminal on the left; {measured} listed rules qualify."
            nudge = "A context-free production has a single nonterminal on its left side."
            step = "Count rules whose entire left side is one nonterminal; the right side may contain terminals and nonterminals."
        method = "compare Chomsky classes with their type numbers" if form == "pairs" else "enumerate type-2 production left sides"
        yield "chomsky_hierarchy", Case(
            prompt, explanation,
            measured, answer, method,
            nudge, step)

    chart_for = {"change over time": "line chart", "category totals": "bar chart",
                 "numerical association": "scatterplot", "one-variable distribution": "histogram"}
    chart_cases = (
        ((("change over time", "line chart"), ("category totals", "scatterplot"),
          ("one-variable distribution", "histogram")), 2),
        ((("numerical association", "scatterplot"), ("one-variable distribution", "bar chart"),
          ("change over time", "histogram"), ("category totals", "bar chart")), 2),
        ((("change over time", "bar chart"), ("category totals", "histogram"),
          ("one-variable distribution", "histogram")), 1),
    )
    for proposed, expected in chart_cases:
        accepted = [task for task, chart in proposed if chart_for[task] == chart]
        yield "chart_choice_principles", Case(
            "An editor uses connected positions for a time trend, separate length comparisons for unordered categories, "
            "paired points for association, and binned frequencies for one numerical variable. "
            f"How many of these (analysis goal, proposed chart) pairs follow those encoding requirements? {proposed}",
            f"The proposals that use the required encoding are {accepted}.",
            len(accepted), expected, "encoding requirement classification",
            "Identify what the marks need to show for each goal.",
            "Match the proposed chart to the encoding required for that goal.",
        )

    thesis_claims = (
        ("Every effectively calculable function can be computed by a Turing machine.",
         "Every computable function runs in polynomial time.", "Every mathematical function is computable."),
        ("Every finite algorithm can be simulated by some Turing machine.",
         "A model can sometimes compute functions that no Turing machine can compute, using only effective steps.",
         "All Turing-machine simulations run with identical memory use.",
         "Anything calculable by an effective procedure is Turing-computable."),
        ("The ordinary thesis places an efficiency bound on every simulation.",
         "Effective computation and Turing computability describe the same class of functions.",
         "The thesis supplies an algorithm for deciding whether arbitrary programs halt."),
    )
    thesis_positions = ((1,), (1, 4), (2,))
    exact_claims = {thesis_claims[0][0], thesis_claims[1][0], thesis_claims[1][3], thesis_claims[2][1]}
    for claims, positions in zip(thesis_claims, thesis_positions, strict=True):
        measured = sum(claim in exact_claims for claim in claims)
        yield "church_turing_thesis", Case(
            f"How many of these statements express the ordinary Church–Turing thesis? {claims}",
            f"Statements {positions} concern the scope of effective computation and express the thesis. "
            "The thesis makes no claim about speed or a solution to the halting problem.",
            measured, len(positions), "classify ordinary Church–Turing thesis statements",
            "Distinguish a claim about which functions can be calculated from claims about resources.",
            "Count statements equating effective calculability with Turing computability.",
        )


def generate():
    items = []
    counts = Counter()
    for skill, case in cases():
        if case.result != case.checked:
            raise ValueError(f"{skill}: {case.method} disagrees with the key")
        counts[skill] += 1
        answer = numeric_key(case.result)
        parts = dict(zip(PARTS, (2, 1, 1, 2), strict=True))
        items.append({
            "id": f"g_{FAMILY}_{skill}_{counts[skill]:02d}", "family": FAMILY,
            "question_text": case.prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": answer, "answer_value": float(answer), "tolerance": 0,
            "checked_by": case.method, "key_receipt": {"method": case.method, "value": numeric_key(case.checked)},
            "solution": f"{case.work} The result is {answer}.",
            "hint": {"nudge": case.nudge, "step": case.step},
            "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
            "difficulty_raw": sum(parts.values()),
        })
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
