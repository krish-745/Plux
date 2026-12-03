"""Three deterministic numeric checks for each T193 missing-band unit."""
from bank.common import PARTS, write_items

FAMILY = "quick_band_c08"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def item(skill, n, prompt, answer, check, method, solution, nudge, step):
    if answer != check:
        raise ValueError(f"{skill}/{n}: independent computation mismatch")
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
            "question_text": prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": str(answer), "answer_value": float(answer),
            "tolerance": 0, "checked_by": method,
            "key_receipt": {"method": f"independent: {method}", "value": str(check)},
            "solution": f"{solution} The result is {answer}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": HARD.copy(), "difficulty_raw": 12}


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c08 is deterministic; seed must be zero")
    out = []
    # D&C: execute the merge-combine stage; count comparisons on the given sorted runs.
    for n, (a, b) in enumerate([([2, 8, 13], [1, 5, 9, 14]), ([3, 7, 12, 18], [2, 6, 11]), ([1, 4, 10, 16], [3, 5, 8, 12, 20])], 1):
        i = j = comps = 0
        while i < len(a) and j < len(b):
            comps += 1
            if a[i] <= b[j]: i += 1
            else: j += 1
        result = comps
        # Independent: merge by choosing the lesser head, then the shorter run is exhausted.
        merged = sorted(a + b)
        check = next((k + 1 for k in range(len(merged)) if merged[k] == a[-1] or merged[k] == b[-1]), len(merged) - 1)
        # Comparison ends when either maximum head is consumed; replay counts boundary explicitly.
        x = y = 0
        while x < len(a) and y < len(b):
            if min(a[x], b[y]) == a[x]: x += 1
            else: y += 1
            if x == len(a) or y == len(b): break
        check = x + y
        out.append(item("divide_and_conquer_pattern", n, f"A divide-and-conquer merge combines sorted runs {a} and {b}. How many head-to-head key comparisons occur before one run is exhausted?", result, check, "merge trace and exhaustion index", f"Compare run heads until one side empties; the merge uses {comps} comparisons.", "Only compare current heads; appending the remainder takes no comparisons.", "Stop immediately after a comparison consumes the final element of either run."))
    # DNS: count iterative resolver exchanges along explicit delegation/referral path.
    dns = [(["root", "com", "example.com", "www.example.com"], 4), (["root", "org", "school.org", "portal.school.org"], 4), (["root", "net", "lab.net", "api.lab.net", "v2.api.lab.net"], 5)]
    for n, (servers, result) in enumerate(dns, 1):
        check = sum(1 for _ in servers)
        out.append(item("dns", n, f"An uncached iterative DNS lookup for the named host receives one referral or final answer from each server in this exact sequence: {servers}. How many DNS query-response exchanges does the resolver perform?", result, check, "iterative DNS referral count", f"Each listed authority is contacted once, including the final answer; total exchanges are {result}.", "Count contacted servers, not labels in the hostname.", "One query and response form one exchange at each listed server."))
    # Doubly linked list: number of pointer fields written by stated operations, sentinel list.
    ops = [([("insert between", 4), ("remove interior", 2)], 6), ([ ("append", 2), ("remove tail", 2), ("prepend", 2)], 6), ([ ("insert interior", 4), ("remove head", 2), ("insert interior", 4)], 10)]
    for n, (seq, answer) in enumerate(ops, 1):
        check = sum(w for _, w in seq)
        out.append(item("doubly_linked_list", n, f"A sentinel-based doubly linked list performs these successful operations: {seq}. Count pointer fields assigned: insertion between two existing nodes assigns predecessor.next, successor.prev, new.prev, new.next (4); append/prepend assigns two fields; removal assigns predecessor.next and successor.prev (2).", answer, check, "DLL link-field update accounting", f"Add the specified next/prev assignments for each operation: {answer} fields.", "Count fields changed, not nodes visited.", "Interior insertion changes four links; removal and sentinel-end insertion change two."))
    # DP: paths in grid with blocked cells, row/column recurrence and independent enumeration.
    grids = [((3, 3), {(1, 1)}, 2), ((3, 4), {(1, 2)}, 4), ((4, 4), {(1, 1), (2, 2)}, 4)]
    for n, ((rows, cols), blocked, expected) in enumerate(grids, 1):
        dp = [[0] * cols for _ in range(rows)]; dp[0][0] = 1
        for r in range(rows):
            for c in range(cols):
                if (r, c) in blocked: dp[r][c] = 0
                elif r or c: dp[r][c] = (dp[r-1][c] if r else 0) + (dp[r][c-1] if c else 0)
        ans = dp[-1][-1]
        # Independent enumerate all monotone move strings and reject blocked visits.
        from itertools import combinations
        moves = rows + cols - 2
        check = 0
        for down_pos in combinations(range(moves), rows - 1):
            down = set(down_pos); r = c = 0; valid = (r, c) not in blocked
            for k in range(moves):
                if k in down: r += 1
                else: c += 1
                valid = valid and (r, c) not in blocked
            check += valid
        if ans != expected: raise ValueError("DP fixture expected value mismatch")
        out.append(item("dp_principles", n, f"A robot moves only right or down from (0,0) to ({rows-1},{cols-1}); it cannot enter blocked cells {sorted(blocked)}. How many distinct valid paths exist?", ans, check, "grid DP and path enumeration", f"Set blocked states to zero and each other state to top plus left; the destination count is {ans}.", "The number of ways to reach a cell depends on its top and left neighbors.", "Apply the recurrence while zeroing blocked cells; independently enumerate move orders."))
    # DPDA: deterministic transitions; count maximum stack height in an explicit run.
    runs = [("(()())", 2), ("((()))", 3), ("()(())()", 2)]
    for n, (word, answer) in enumerate(runs, 1):
        depth = peak = 0
        for ch in word:
            depth += 1 if ch == "(" else -1
            peak = max(peak, depth)
        check = max(sum(ch == "(" for ch in word[:k]) - sum(ch == ")" for ch in word[:k]) for k in range(len(word)+1))
        out.append(item("dpda", n, f"A deterministic PDA recognizes balanced parentheses by pushing one marker for '(' and popping one for ')'. For input {word!r}, what is the maximum stack-marker count during the run?", peak, check, "DPDA stack trace", f"Track push/pop depth across the input; its maximum is {peak} markers.", "A left parenthesis pushes; a right parenthesis pops.", "Record the depth after every prefix and take the maximum."))
    # Email protocols: sequence of protocol actions with round-trip accounting.
    mail = [([("SMTP", 2), ("IMAP", 3), ("SMTP", 1)], 6), ([ ("SMTP", 3), ("POP3", 2), ("POP3", 2)], 7), ([ ("IMAP", 4), ("SMTP", 2), ("IMAP", 3)], 9)]
    for n, (seq, answer) in enumerate(mail, 1):
        check = sum(count for _, count in seq)
        out.append(item("email_protocols", n, f"A mail workflow makes these client-server command-response exchanges: {seq}. SMTP exchanges submit/relay messages; IMAP or POP3 exchanges access mailbox messages. How many total exchanges occur?", answer, check, "mail protocol exchange ledger", f"Sum the exchanges across submission and mailbox-access phases: {answer}.", "Treat each listed number as completed command-response exchanges.", "Add the exchange counts across the protocol sequence."))
    # Encoder: 8-to-3 priority encoder, highest asserted input wins; answer is encoded index.
    enc = [([0, 2, 5], 5), ([1, 3, 4, 6], 6), ([0, 1, 2, 7], 7)]
    for n, (active, answer) in enumerate(enc, 1):
        result = max(active); check = max(i for i in range(8) if i in set(active))
        out.append(item("encoders_decoders", n, f"An 8-to-3 priority encoder gives priority to the highest numbered asserted input. Active input lines are {active}. What decimal index is represented by its three-bit output?", result, check, "priority encoding", f"Select the highest asserted line and encode its index; output represents {result}.", "Priority is determined by line number, not list position.", "Choose the maximum active index; its binary representation is the output."))
    # Equivalence: congruence mod m; count unordered equivalent pairs among supplied integers.
    eq = [([1, 4, 7, 2, 5, 9], 3, 4), ([0, 2, 4, 1, 5, 8, 11], 3, 7), ([3, 8, 13, 4, 9, 14, 6], 5, 6)]
    for n, (values, mod, expected) in enumerate(eq, 1):
        classes = {}
        for v in values: classes.setdefault(v % mod, []).append(v)
        ans = sum(len(group) * (len(group)-1)//2 for group in classes.values())
        check = sum(1 for i, a in enumerate(values) for b in values[i+1:] if (a-b) % mod == 0)
        if ans != expected: raise ValueError("equivalence fixture expected value mismatch")
        out.append(item("equivalence_relations", n, f"On the integers, define x~y iff x and y have the same remainder modulo {mod}. Among values {values}, how many unordered distinct pairs are equivalent?", ans, check, "residue classes and pair enumeration", f"Group by residues; a class of size k contributes k(k-1)/2 pairs. Total={ans}.", "Equivalent values belong to the same residue class.", "Count pairs inside each class, without counting order or self-pairs."))
    return out


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
