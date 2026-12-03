"""Three multi-step, exact numeric checks for each requested T193 unit."""

from fractions import Fraction
from itertools import combinations
from bank.common import PARTS, write_items

FAMILY = "quick_band_c13"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, n, prompt, answer, independent, method, solution, hint1, hint2):
    if answer != independent:
        raise ValueError(f"{skill} case {n}: independent computation disagrees")
    return {
        "id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
        "source_kind": "generated", "needs_figure": False, "format": "numeric",
        "question_text": prompt, "answer": str(answer), "answer_value": float(answer),
        "tolerance": 0, "solution": f"{solution} Result: {answer}.",
        "checked_by": method, "key_receipt": {"method": f"independent: {method}", "value": str(independent)},
        "hint": {"nudge": hint1, "step": hint2}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": HARD.copy(), "difficulty_raw": 12,
    }


def ipc():
    cases = [([9, 14, 5, 11], [8, 7, 16]), ([17, 6, 13, 10, 4], [12, 9, 8]),
             ([7, 19, 12, 5, 15], [10, 11, 9])]
    for i, (writes, reads) in enumerate(cases, 1):
        # Producer completes all writes before the reader issues its listed reads.
        queued = sum(writes)
        for r in reads:
            queued -= min(queued, r)
        answer = queued
        # Independently: total produced minus bytes consumed by the reader, bounded by produced bytes.
        independent = sum(writes) - min(sum(writes), sum(reads))
        prompt = f"A byte stream pipe receives all writes {writes} in order before the reader performs reads {reads} in order; each read removes up to its stated bytes from the FIFO. After all operations, how many bytes remain buffered?"
        yield _item("ipc", i, prompt, answer, independent, "FIFO producer-consumer trace",
                    f"Apply each write and read to the FIFO; net buffered bytes are produced {sum(writes)} minus consumed {sum(reads)}.",
                    "A read removes available bytes; it cannot consume bytes that have not been written.",
                    "Track cumulative production and consumption, stopping consumption at the available total.")


def ipv4_subnetting_cidr():
    cases = [("192.168.40.0/24", 4), ("10.12.8.0/23", 8), ("172.20.16.0/22", 16)]
    for i, (cidr, subnets) in enumerate(cases, 1):
        prefix = int(cidr.split("/")[1]); host_bits = 32 - prefix
        borrowed = (subnets - 1).bit_length(); new_prefix = prefix + borrowed
        usable = (1 << (host_bits - borrowed)) - 2
        answer = usable
        independent = (1 << (32 - new_prefix)) - 2
        yield _item("ipv4_subnetting_cidr", i,
                    f"An organization divides {cidr} into at least {subnets} equal subnets by borrowing the minimum number of host bits. How many usable host addresses are in each subnet? Ignore special-purpose reservations beyond network and broadcast.",
                    answer, independent, "CIDR subnet partition",
                    f"Borrow ceil(log2({subnets}))={borrowed} bits, giving /{new_prefix}; subtract network and broadcast from 2^{32-new_prefix} addresses.",
                    "Borrow the smallest whole number of bits that can encode all requested subnets.",
                    "After borrowing, subtract the network and broadcast addresses from each block.")


def kruskal_mst():
    cases = [([("A","B",4),("A","C",7),("B","C",2),("B","D",6),("C","D",5),("C","E",9),("D","E",3)],5),
             ([ ("A","B",8),("A","C",3),("B","C",2),("B","D",7),("C","D",6),("C","E",5),("D","E",4),("D","F",9),("E","F",1)],6),
             ([ ("A","B",6),("A","C",4),("B","C",3),("B","D",8),("C","D",5),("C","E",7),("D","E",2),("D","F",9),("E","F",4)],6)]
    for i, (edges, vertices) in enumerate(cases, 1):
        parent = {}
        def find(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        chosen = []
        for u, v, w in sorted(edges, key=lambda e: (e[2], e[0], e[1])):
            a, b = find(u), find(v)
            if a != b:
                parent[a] = b; chosen.append(w)
        answer = sum(chosen)
        # Independent exhaustive spanning-tree minimum over all V-1 edge subsets.
        vertices_set = {v for u, v, _ in edges for v in (u, v)}
        tree_weights=[]
        for subset in combinations(edges, vertices - 1):
            seen={next(iter(vertices_set))}; changed=True
            while changed:
                changed=False
                for u,v,_ in subset:
                    if (u in seen) != (v in seen): seen.update((u,v)); changed=True
            if seen == vertices_set: tree_weights.append(sum(w for _,_,w in subset))
        independent = min(tree_weights)
        yield _item("kruskal_mst", i, f"Run Kruskal's algorithm on the undirected weighted graph with edges (u,v,w)={edges}. What is the total weight of its minimum spanning tree? The graph has {vertices} vertices.", answer, independent, "Kruskal sorted-edge union-find",
                    f"Sort edges by weight and accept an edge only when it joins two components. Accepted weights {chosen} connect all vertices.",
                    "Process edges from lowest weight upward, skipping any edge that closes a cycle.",
                    "Stop after V−1 accepted edges; add those edge weights.")


def lan_ethernet_switching():
    cases = [([("A","M1","M2"),("B","M2","M1"),("A","M1","M3"),("C","M3","M2"),("B","M2","M3")],3),
             ([ ("A","P","Q"),("B","Q","P"),("C","R","P"),("A","P","R"),("C","R","Q"),("B","Q","R")],3),
             ([ ("A","U","V"),("B","V","W"),("C","W","U"),("A","U","W"),("B","V","U"),("C","W","V")],3)]
    for i, (frames, ports) in enumerate(cases, 1):
        table = {}; forwarded = 0
        for ingress, src, dst in frames:
            table[src] = ingress
            egress = [p for p in "ABC" if p != ingress] if dst not in table else ([] if table[dst] == ingress else [table[dst]])
            forwarded += len(egress)
        answer = forwarded
        # Independent replay counts one for a learned destination on another port, else ports-1.
        table2 = {}; independent = 0
        for ingress, src, dst in frames:
            destination = table2.get(dst)
            independent += ports - 1 if destination is None else int(destination != ingress)
            table2[src] = ingress
        yield _item("lan_ethernet_switching", i, f"A learning Ethernet switch has ports A, B, C. For each frame (ingress, source MAC, destination MAC), learn the source on ingress, then forward to the known destination port unless it is the ingress; flood unknown destinations to all other ports. Count total transmitted copies for frames {frames}.", answer, independent, "switch MAC learning and forwarding trace",
                    f"Update the source MAC table before lookup; count one copy for a known remote destination and two for unknown destinations. Total={answer}.",
                    "A switch learns the source port from every arriving frame.",
                    "For each destination, use its learned port or flood to the two other ports.")


def level_order_traversal():
    cases = [([("A","B","C"),("B","D","E"),("C","F",None),("D",None,None),("E","G",None),("F",None,None),("G",None,None)],"G"),
             ([ ("R","S","T"),("S","U",None),("T","V","W"),("U",None,None),("V",None,None),("W","X",None),("X",None,None)],"X"),
             ([ ("M","N","O"),("N","P","Q"),("O","R",None),("P",None,None),("Q","S",None),("R",None,None),("S",None,None)],"S")]
    for i, (rows, target) in enumerate(cases, 1):
        kids = {n: [x for x in (l,r) if x] for n,l,r in rows}; queue=[rows[0][0]]; order=[]
        while queue:
            node=queue.pop(0); order.append(node); queue.extend(kids[node])
        answer = order.index(target) + 1
        # Independent level-wise concatenation from the explicit parent-child map.
        levels=[[rows[0][0]]]
        while any(levels[-1]):
            nxt=[child for node in levels[-1] for child in kids[node]]
            if not nxt: break
            levels.append(nxt)
        independent=sum(map(len, levels[:levels.index(next(level for level in levels if target in level))])) + 1
        yield _item("level_order_traversal", i, f"A binary tree has child records (node,left,right)={rows}. A breadth-first level-order traversal visits left child before right child. What is the 1-based visit position of node {target}?", answer, independent, "queue BFS and level concatenation",
                    f"Queue order is {order}; {target} is visited at position {answer}.",
                    "Visit nodes level by level, preserving left-to-right child order.",
                    "Count all nodes on earlier levels, then the target's place on its level.")


def lexer_conflict_resolution():
    cases=[([("IF","if"),("ID","ifx"),("ID","if"),("EQ","=="),("ASSIGN","="),("ID","x")],2),
           ([ ("LE","<="),("LT","<"),("ID","while"),("WHILE","while"),("ID","whilex"),("NUM","42")],2),
           ([ ("FLOAT","12.5"),("INT","12"),("DOT","."),("ID","else"),("ELSE","else"),("ID","elsewhere")],2)]
    for i, (candidates, priority_rule_count) in enumerate(cases, 1):
        # Each lexeme group keeps maximal length; tied lengths choose earliest listed rule.
        groups={}
        for rule, lexeme in candidates: groups.setdefault(lexeme, []).append(rule)
        selected=[min(rules, key=lambda r: next(j for j,(rr,_) in enumerate(candidates) if rr==r and _==lex)) for lex,rules in groups.items()]
        answer=sum(len(rules)>1 for rules in groups.values())
        # Independent count: lexemes with at least two distinct candidate rule names.
        independent=sum(len(set(r for r,_ in candidates if _==lex))>1 for lex in groups)
        yield _item("lexer_conflict_resolution", i, f"A lexer receives these rule matches as (rule, matched lexeme), in rule-priority order: {candidates}. For how many distinct lexemes must rule priority break a tie after maximal munch? The lexer has {priority_rule_count} priority rules.", answer, independent, "maximal-munch tie enumeration",
                    f"Group candidates by identical consumed lexeme; only equal-length matches for the same input prefix need priority. Ties occur for {answer} lexeme(s).",
                    "Longest match resolves different consumed lengths before priority is considered.",
                    "Count lexeme groups with multiple rule candidates of the same matched length.")


def lexer_from_automata():
    cases=[({0:{"a":{0,1},"b":{0}},1:{"a":set(),"b":{2}},2:{"a":set(),"b":set()}},3),
           ({0:{"a":{0,1},"b":{0}},1:{"a":{2},"b":set()},2:{"a":set(),"b":{3}},3:{"a":set(),"b":set()}},4),
           ({0:{"a":{0,1},"b":{0}},1:{"a":{2},"b":{2}},2:{"a":set(),"b":{3}},3:{"a":set(),"b":set()}},4)]
    for i,(nfa, states) in enumerate(cases,1):
        start=frozenset({0}); seen={start}; stack=[start]
        while stack:
            subset=stack.pop()
            for symbol in ("a","b"):
                nxt=frozenset(q for s in subset for q in nfa[s][symbol])
                if nxt and nxt not in seen: seen.add(nxt); stack.append(nxt)
        answer=len(seen)
        # Independent iterative closure by frontier rounds over the transition relation.
        reachable={frozenset({0})}; frontier=set(reachable)
        while frontier:
            new=set()
            for subset in frontier:
                for sym in ("a","b"):
                    dest=frozenset(q for state in subset for q in nfa[state][sym])
                    if dest and dest not in reachable: new.add(dest)
            reachable |= new; frontier=new
        independent=len(reachable)
        yield _item("lexer_from_automata",i,f"An NFA has states 0 through {states-1}, start subset {{0}}, and transitions {nfa}; omitted transitions are empty. Subset construction creates one DFA state for each nonempty reachable NFA-state subset. How many DFA states are reachable?",
                    answer,independent,"reachable subset construction",
                    f"Explore transitions on a and b from each discovered subset; the reachable nonempty subsets number {answer}.",
                    "A DFA state is a set of NFA states reached after one input prefix.",
                    "Starting from {{0}}, repeatedly compute the union of outgoing destinations for each symbol; ignore the empty subset.")


def limit_epsilon_delta():
    # For f(x)=x^2 at a=1, restrict delta<=1 so |x+1|<3, hence |f(x)-1|<3|x-1|.
    for i, eps in enumerate((1, 2, 3), 1):
        delta = min(Fraction(1), Fraction(eps, 3))
        answer = int(12 * delta)
        independent = max(units for units in range(1, 13) if 3 * units <= 12 * eps)
        yield _item("limit_epsilon_delta",i,f"For f(x)=x² and a=1, use the standard bound delta<=1, so |x+1|<3 whenever |x−1|<delta. Find the largest positive delta that this bound certifies for |f(x)−1|<{eps}. Enter 12 times that delta as an integer.",
                    answer,independent,"epsilon-delta factorization bound vs scaled grid search",
                    f"Factor |x²−1|=|x−1||x+1|<3|x−1|. Choose delta=min(1,{eps}/3)={delta}, then multiply by 12.",
                    "Factor the difference of squares and bound the second factor on the restricted neighborhood.",
                    "Require 3 delta<=epsilon while also respecting the stated delta<=1 restriction.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c13 is deterministic and accepts seed=0 only")
    builders=(ipc,ipv4_subnetting_cidr,kruskal_mst,lan_ethernet_switching,level_order_traversal,
              lexer_conflict_resolution,lexer_from_automata,limit_epsilon_delta)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY,generate(seed=0)))
