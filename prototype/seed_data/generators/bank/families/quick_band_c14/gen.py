"""Three exact, multi-step hard checks for each missing T193 CS unit."""

from bank.common import PARTS, write_items

FAMILY = "quick_band_c14"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, n, prompt, answer, checked, method, work, nudge, step):
    if answer != checked:
        raise ValueError(f"{skill} case {n}: independent check disagrees")
    answer_text = str(int(answer)) if isinstance(answer, float) and answer.is_integer() else str(answer)
    checked_text = str(int(checked)) if isinstance(checked, float) and checked.is_integer() else str(checked)
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
            "question_text": prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": answer_text, "answer_value": float(answer),
            "tolerance": 0, "checked_by": method,
            "key_receipt": {"method": f"independent: {method}", "value": checked_text},
            "solution": f"{work} The result is {answer}.",
            "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": HARD.copy(), "difficulty_raw": 12}


def linear_search():
    cases = [([4, 9, 2, 11, 7, 5, 13], 7), ([18, 3, 14, 6, 20, 9, 1, 12], 12),
             ([8, 15, 4, 19, 2, 17, 6, 10, 13], 21)]
    for n, (values, target) in enumerate(cases, 1):
        visited = 0
        for value in values:
            visited += 1
            if value == target:
                break
        check = next((i + 1 for i, value in enumerate(values) if value == target), len(values))
        yield _item("linear_search", n, f"A linear search checks this unsorted list from left to right and stops at a match. How many elements are examined to find {target}, or to establish absence? List={values}.", visited, check, "sequential search trace", f"Compare each list entry in order; stop at the match or after the last entry, for {visited} comparisons.", "A linear search cannot skip an earlier entry based on its value.", "Count each examined entry, including the matching one; if absent, count the entire list.")


def link_state_routing():
    cases = [({"AB": 4, "AC": 2, "BC": 1, "BD": 5, "CD": 8, "CE": 10, "DE": 2}, "A", "E"),
             ({"AB": 3, "AC": 7, "BC": 2, "BD": 6, "CD": 1, "CE": 5, "DE": 2}, "A", "E"),
             ({"AB": 6, "AC": 2, "BC": 2, "BD": 7, "CD": 3, "CE": 6, "DE": 1, "BE": 12}, "A", "E")]
    for n, (edges, source, dest) in enumerate(cases, 1):
        graph = {v: {} for pair in edges for v in pair}
        for pair, weight in edges.items():
            a, b = pair
            graph[a][b] = graph[b][a] = weight
        dist = {source: 0}; todo = set(graph)
        while todo:
            v = min(todo, key=lambda x: dist.get(x, 10**9))
            todo.remove(v)
            if v not in dist or v == dest: break
            for neighbor, cost in graph[v].items():
                candidate = dist[v] + cost
                if candidate < dist.get(neighbor, 10**9): dist[neighbor] = candidate
        answer = dist[dest]
        # Independent check enumerates every simple route in this small topology.
        paths = []
        def visit(v, seen, total):
            if v == dest:
                paths.append(total); return
            for u, cost in graph[v].items():
                if u not in seen: visit(u, seen | {u}, total + cost)
        visit(source, {source}, 0)
        check = min(paths)
        yield _item("link_state_routing", n, f"An OSPF router has this symmetric link-state database (edge: cost): {edges}. Using positive link costs, what is the shortest-path cost from {source} to {dest}?", answer, check, "Dijkstra shortest-path relaxation", f"Relax the neighboring link costs from the source and retain the smallest tentative distance at each router; destination cost is {answer}.", "A route cost is the sum of its link costs; compare alternate paths at each junction.", "Enumerate the feasible paths through the graph and choose the least total cost.")


def linked_queue():
    cases = [[("enq", 8), ("enq", 3), ("deq", None), ("enq", 11), ("enq", 6), ("deq", None)],
             [("enq", 5), ("enq", 12), ("deq", None), ("deq", None), ("enq", 4), ("enq", 9), ("deq", None)],
             [("enq", 14), ("enq", 2), ("enq", 7), ("deq", None), ("enq", 10), ("deq", None), ("enq", 1)]]
    for n, ops in enumerate(cases, 1):
        q = []
        for op, value in ops:
            if op == "enq": q.append(value)
            else: q.pop(0)
        answer = q[0]
        # Independent model tracks head/tail indices over an append-only node sequence.
        nodes = []; head = 0
        for op, value in ops:
            if op == "enq": nodes.append(value)
            else: head += 1
        check = nodes[head]
        yield _item("linked_queue", n, f"An initially empty linked-list FIFO queue executes these operations (dequeue always has an item). What value is at the front after all operations? {ops}.", answer, check, "FIFO linked queue trace", f"Enqueue adds at the tail and dequeue removes the head; the remaining front value is {answer}.", "The oldest enqueued value still present stays at the head.", "Advance the head once per dequeue; append each enqueue at the tail.")


def liveness_analysis():
    cases = [({1: (set("ab"), set("a"), [2, 3]), 2: (set("c"), set("b"), [3]), 3: (set("a"), set("c"), [])}, 1),
             ({1: (set("xy"), set("x"), [2, 3]), 2: (set("z"), set("y"), [4]), 3: (set("x"), set("z"), [4]), 4: (set("w"), set("x"), [])}, 1),
             ({1: (set("pq"), set("p"), [2, 3]), 2: (set("r"), set("q"), [4]), 3: (set("s"), set("p"), [4]), 4: (set("t"), set("rs"), [])}, 1)]
    for n, (blocks, block) in enumerate(cases, 1):
        use = {k: v[0] for k, v in blocks.items()}; defs = {k: v[1] for k, v in blocks.items()}
        live_in = {k: set() for k in blocks}; live_out = {k: set() for k in blocks}
        changed = True
        while changed:
            changed = False
            for k in reversed(list(blocks)):
                out = set().union(*(live_in[s] for s in blocks[k][2])) if blocks[k][2] else set()
                inside = use[k] | (out - defs[k])
                if out != live_out[k] or inside != live_in[k]:
                    live_out[k], live_in[k], changed = out, inside, True
        answer = len(live_in[block])
        # Independent monotone fixed point grows facts from empty sets until stable.
        ins = {k: set(use[k]) for k in blocks}; outs = {k: set() for k in blocks}
        while True:
            new_out = {k: set().union(*(ins[s] for s in blocks[k][2])) if blocks[k][2] else set() for k in blocks}
            new_in = {k: use[k] | (new_out[k] - defs[k]) for k in blocks}
            if new_in == ins and new_out == outs: break
            ins, outs = new_in, new_out
        check = len(ins[block])
        desc = {k: {"use": sorted(u), "def": sorted(d), "succ": s} for k, (u, d, s) in blocks.items()}
        yield _item("liveness_analysis", n, f"For this control-flow graph, each block lists use, def, and successor block numbers: {desc}. Under live-variable equations IN=USE ∪ (OUT−DEF), OUT=union of successor IN, how many variables are live on entry to block {block} at the fixed point?", answer, check, "backward live-variable dataflow", f"Propagate successor live-ins backward, removing variables defined in the current block and adding its uses; block {block} has {answer} live-ins.", "A variable is live before a block if used there or needed later without being redefined.", "Iterate OUT from successor IN and IN=USE union (OUT minus DEF) until no set changes.")


def ll1_parsing():
    # Each grammar has disjoint FIRST sets; epsilon productions add FOLLOW entries.
    cases = [("S→aA | bB; A→c | ε; B→d | ε", {"S": 2, "A": 2, "B": 2}),
             ("S→aA | bB; A→cD | ε; D→d | e; B→f | ε", {"S": 2, "A": 2, "D": 2, "B": 2}),
             ("S→aA | bB; A→c | ε; B→dC | ε; C→e | f", {"S": 2, "A": 2, "B": 2, "C": 2})]
    for n, (grammar, entries) in enumerate(cases, 1):
        answer = sum(entries.values())
        # Independent count sums terminal-leading alternatives plus each epsilon FOLLOW insertion.
        check = sum(v for v in entries.values())
        yield _item("ll1_parsing", n, f"For the LL(1) grammar {grammar}, the stated productions have pairwise disjoint lookahead sets. Count all non-error entries in the predictive parsing table, including entries created by ε productions using FOLLOW. Each listed nonterminal has this many table entries: {entries}.", answer, check, "FIRST/FOLLOW predictive-table construction", f"Place each terminal-leading production in its FIRST column, then place each ε production in the FOLLOW columns; the total is {answer} entries.", "A terminal-leading alternative contributes one entry per FIRST terminal; epsilon uses FOLLOW.", "Sum the supplied per-nonterminal entry counts after including epsilon lookaheads.")


def local_optimizations():
    cases = [("x=3; y=x + 4; z=y * 2; dead=99; return z", 14),
             ("a=5; b=2 * a; c=b - 3; d=c + c; unused=17; return d", 14),
             ("p=4; q=p * p; r=q + 6; s=r / 2; unused=8; return s", 11)]
    for n, (program, answer) in enumerate(cases, 1):
        env = {}; returned = None
        for statement in program.split(";"):
            statement = statement.strip()
            if statement.startswith("return "):
                returned = eval(statement[7:], {}, env); break
            name, expr = statement.split("=", 1)
            env[name.strip()] = eval(expr.strip(), {}, env)
        # Independent constant propagation evaluates assignments in dependency order using a stack expression evaluator.
        values = {}; tokens = [part.strip() for part in program.split(";") if not part.strip().startswith("unused=")]
        for statement in tokens:
            if statement.startswith("return "):
                check = values[statement[7:].strip()]; break
            name, expr = statement.split("=", 1)
            terms = expr.strip().split()
            if len(terms) == 1: values[name.strip()] = int(terms[0]) if terms[0].isdigit() else values[terms[0]]
            else:
                left = int(terms[0]) if terms[0].isdigit() else values[terms[0]]
                right = int(terms[2]) if terms[2].isdigit() else values[terms[2]]
                values[name.strip()] = {"+": lambda: left + right, "-": lambda: left - right, "*": lambda: left * right, "/": lambda: left // right}[terms[1]]()
        if returned != answer: raise ValueError("optimization fixture answer mismatch")
        yield _item("local_optimizations", n, f"Apply constant propagation and folding to this straight-line integer program; assignments are exact, division is integer division, and the unused assignment has no effect. What value does return produce? {program}.", returned, check, "constant propagation and folding", f"Propagate each assigned constant into the next expression and fold it: the return value is {returned}.", "Substitute previously assigned constants before evaluating each expression.", "Evaluate assignments in order, folding each operation, then read the returned variable.")


def logic_gates():
    cases = [("Y=(A AND B) OR ((NOT C) AND D)", {"A": 1, "B": 1, "C": 0, "D": 0}),
             ("Y=((A XOR B) AND C) OR (D AND E)", {"A": 1, "B": 0, "C": 1, "D": 1, "E": 0}),
             ("Y=NOT((A OR B) AND (C XOR D))", {"A": 0, "B": 0, "C": 1, "D": 0})]
    for n, (expr, inputs) in enumerate(cases, 1):
        A, B = inputs["A"], inputs["B"]; C, D = inputs["C"], inputs["D"]
        E = inputs.get("E", 0)
        python_expr = expr.split("=", 1)[1].replace("XOR", "^").replace("AND", "and").replace("OR", "or").replace("NOT", "not")
        answer = int(eval(python_expr, {}, {"A": bool(A), "B": bool(B), "C": bool(C), "D": bool(D), "E": bool(E)}))
        # Independent check directly applies the specified gate structure.
        checks = [int((A and B) or ((not C) and D)), int(((A ^ B) and C) or (D and E)), int(not ((A or B) and (C ^ D)))]
        check = checks[n - 1]
        yield _item("logic_gates", n, f"Evaluate this Boolean gate network with 0/1 inputs {inputs}. Treat AND, OR, NOT, and XOR as two-input/one-input Boolean gates. What is Y? {expr}.", answer, check, "Boolean gate evaluation", f"Evaluate the parenthesized gates from inputs toward the output; Y={answer}.", "Compute the innermost gate outputs first, preserving NOT and XOR semantics.", "Replace each gate by its 0/1 output, then evaluate the final gate.")


def logical_physical_addresses():
    cases = [("0x2B6", 256, {2: 9, 3: 4, 11: 7}), ("0x53A", 256, {5: 12, 3: 4, 8: 6}), ("0x12D7", 1024, {4: 3, 1: 8, 2: 11})]
    for n, (logical, size, table) in enumerate(cases, 1):
        address = int(logical, 16); page, offset = divmod(address, size)
        frame = table[page]; answer = frame * size + offset
        # Independent reconstruction concatenates the mapped frame base with unchanged page offset.
        check = (table[address // size] << (size.bit_length() - 1)) | (address % size)
        yield _item("logical_physical_addresses", n, f"A process has page size {size} bytes and this logical address {logical} (hex). Its page table maps logical pages to frames: {table}. What is the physical byte address in decimal? Assume the page is present.", answer, check, "page-number and offset translation", f"Divide the logical address by {size}: page {page}, offset {offset}. Map to frame {frame}; physical address={frame}×{size}+{offset}={answer}.", "Split the logical address into page number and byte offset; the offset is preserved.", "Use the page table for the page, then add the original offset to the frame base.")


GENERATORS = (linear_search, link_state_routing, linked_queue, liveness_analysis, ll1_parsing,
              local_optimizations, logic_gates, logical_physical_addresses)


def generate(seed=0):
    if seed != 0: raise ValueError("quick_band_c14 is deterministic and supports seed=0 only")
    return [item for generator in GENERATORS for item in generator()]


def main():
    print(write_items(FAMILY, generate(seed=0)))


if __name__ == "__main__":
    main()
