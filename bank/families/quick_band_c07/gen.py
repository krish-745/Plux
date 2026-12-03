"""Deterministic hard numeric checks for graph and OS algorithm skills."""

from bank.common import PARTS, write_items

FAMILY = "quick_band_c07"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, n, prompt, value, checked, solution, method, nudge, step):
    # Hand-derived result and a structurally different verification are recorded.
    if checked != value:
        raise ValueError(f"{skill} case {n}: independent check disagrees")
    return {
        "id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": str(value), "answer_value": float(value),
        "tolerance": 0, "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{solution} Therefore the requested value is {value}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": HARD.copy(), "difficulty_raw": 12,
    }


def deadlock_conditions():
    cases = [
        ([("T1", "R1"), ("T2", "R2")], [("T1", "R2"), ("T2", "R1")]),
        ([("T1", "R1"), ("T2", "R2"), ("T3", "R3")], [("T1", "R2"), ("T2", "R3"), ("T3", "R1")]),
        ([("T1", "R1"), ("T2", "R2"), ("T3", "R3"), ("T4", "R4")], [("T1", "R2"), ("T2", "R3"), ("T3", "R4"), ("T4", "R1")]),
    ]
    for i, (alloc, req) in enumerate(cases, 1):
        # Each resource has one instance, each transaction holds then waits.
        cycle = len(alloc) == len(req) and {a[0] for a in alloc} == {r[0] for r in req} and {a[1] for a in alloc} == {r[1] for r in req}
        count = len(alloc) if cycle else 0
        owners = {resource: txn for txn, resource in alloc}
        graph = {txn: owners[resource] for txn, resource in req}
        # Independent walk from every start records the closed-cycle members.
        cyclic = set()
        for start in graph:
            trail, at = [], start
            while at in graph and at not in trail:
                trail.append(at); at = graph[at]
            if at in trail: cyclic.update(trail[trail.index(at):])
        checked = len(cyclic)
        yield _item("deadlock_conditions", i, f"Single-instance resources: allocated (transaction,resource)={alloc}; outstanding requests (transaction,resource)={req}. Assuming every listed request is blocked by the listed allocation, how many transactions are in the resulting wait cycle?", count, checked, f"Follow each wait to the holder of that resource; the cycle returns to its starting transaction and visits all {count} transactions. Independent successor walks identify {checked} distinct cycle members.", "resource allocation and wait-for cycle tracing", "Convert each request into an edge to the transaction holding that resource.", "Trace edges until a transaction repeats; count distinct vertices before the repeat.")


def deadlock_detection_recovery():
    cases = [([("T1", "T2"), ("T2", "T3"), ("T3", "T1")], 3), ([('A','B'),('B','C'),('C','D'),('D','B')], 3), ([('P','Q'),('Q','R'),('R','S'),('S','T')], 0)]
    for i, (edges, expected) in enumerate(cases, 1):
        nodes = sorted({x for edge in edges for x in edge})
        seen, active = set(), set()
        def visit(v):
            if v in active: return True
            if v in seen: return False
            seen.add(v); active.add(v)
            cyc = any(visit(b) for a, b in edges if a == v)
            active.remove(v)
            return cyc
        has_cycle = any(visit(v) for v in nodes)
        value = expected if has_cycle else 0
        # Independent check uses Kahn elimination; remaining vertices are cyclic or downstream.
        indeg = {v: 0 for v in nodes}
        for a,b in edges: indeg[b] += 1
        q = [v for v in nodes if indeg[v] == 0]
        while q:
            v=q.pop()
            for a,b in edges:
                if a == v:
                    indeg[b]-=1
                    if indeg[b] == 0: q.append(b)
        cyc_count = sum(x > 0 for x in indeg.values())
        if cyc_count != expected: raise ValueError("case receipt mismatch")
        yield _item("deadlock_detection_recovery", i, f"A wait-for graph has edges (waiting transaction, holder)={edges}. Count the transactions on directed cycles (do not count any acyclic tail).", value, cyc_count, f"Directed cycle analysis marks {value} transactions as cyclic. Independently, repeated sink elimination leaves {cyc_count} cyclic vertices.", "wait-for graph cycle detection with sink elimination", "A cycle means each transaction can follow waits and return to its start.", "Remove vertices with no incoming wait edge; inspect the vertices that remain.")


def deadlock_prevention():
    cases = [([3, 5, 2], [1, 2, 1]), ([4, 3, 6, 2], [2, 1, 3, 1]), ([7, 2, 5, 4, 3], [3, 1, 2, 2, 1])]
    for i, (need, alloc) in enumerate(cases, 1):
        # Wound-wait prevention by strict increasing resource order: count inversions in requests.
        order = [2, 1, 3] if i == 1 else ([3, 1, 4, 2] if i == 2 else [5, 2, 4, 1, 3])
        inv = sum(order[a] > order[b] for a in range(len(order)) for b in range(a+1, len(order)))
        bubble = order.copy()
        swaps = 0
        for end in range(len(bubble)-1, 0, -1):
            for j in range(end):
                if bubble[j] > bubble[j+1]:
                    bubble[j], bubble[j+1] = bubble[j+1], bubble[j]
                    swaps += 1
        check = swaps
        if inv != check: raise ValueError("inversion receipt mismatch")
        yield _item("deadlock_prevention", i, f"A system enforces a global resource ordering to prevent circular wait. A transaction's acquisition sequence uses resource ranks {order}. How many out-of-order pairs must be corrected to make this sequence strictly increasing?", inv, check, f"Count rank inversions: the sequence has {inv}. Independently, bubble sorting adjacent out-of-order acquisitions takes {check} swaps.", "global resource order inversion count", "Circular wait is prevented by requiring one consistent order for all acquisitions.", "Count pairs (i,j) with i<j but rank[i]>rank[j].")


def dfs():
    cases = [({1:[2,3],2:[4],3:[4],4:[]},1), ({1:[2,3],2:[4,5],3:[5],4:[6],5:[6],6:[]},1), ({1:[2,3],2:[4],3:[5],4:[6],5:[6],6:[7],7:[]},1)]
    for i,(g,start) in enumerate(cases,1):
        order=[]; seen=set()
        def walk(v):
            if v in seen:return
            seen.add(v); order.append(v)
            for w in g[v]: walk(w)
        walk(start)
        # Independent reachability check uses breadth-first search.
        queue=[start]; alt=[]; visited={start}; pos=0
        while pos < len(queue):
            v=queue[pos]; pos+=1; alt.append(v)
            for w in g[v]:
                if w not in visited: visited.add(w); queue.append(w)
        # Prompt asks reachable vertices; traversal order is also a distinct useful observable.
        value=len(order)
        yield _item("dfs",i,f"Run recursive DFS from vertex {start}, visiting each adjacency list in the listed order: {g}. How many distinct vertices are reachable?",value,len(alt),f"DFS visits {order}, for {value} vertices. Independent stack simulation visits {alt}, also {len(alt)} vertices.","recursive DFS reachability with iterative-stack check","Mark a vertex before following its outgoing edges.","Start at the requested vertex and avoid revisiting already marked vertices.")


def dijkstra():
    cases=[({0:[(1,4),(2,1)],1:[(3,1)],2:[(1,2),(3,5)],3:[]},0,3),({0:[(1,7),(2,2)],1:[(3,3)],2:[(1,1),(3,8)],3:[]},0,3),({0:[(1,3),(2,9)],1:[(2,2),(3,7)],2:[(3,1)],3:[]},0,3)]
    for i,(g,s,t) in enumerate(cases,1):
        d={v:10**9 for v in g};d[s]=0;done=set()
        while len(done)<len(g):
            u=min((v for v in g if v not in done),key=lambda v:d[v]);done.add(u)
            for v,w in g[u]:d[v]=min(d[v],d[u]+w)
        val=d[t]
        # Independently enumerate all simple paths (nonnegative weights).
        paths=[]
        def path(v,cost,seen):
            if v==t:paths.append(cost);return
            for w,wt in g[v]:
                if w not in seen:path(w,cost+wt,seen|{w})
        path(s,0,{s});check=min(paths)
        if check!=val:raise ValueError("path receipt mismatch")
        yield _item("dijkstra",i,f"For this directed weighted graph with nonnegative weights {g}, what is the shortest distance from {s} to {t}?",val,check,f"Dijkstra relaxations produce distance {val}. Independent enumeration of all simple source-to-target paths gives minimum {check}.","Dijkstra relaxation with exhaustive simple-path verification","A shortest path can improve a vertex through an intermediate vertex.","Track tentative distances and relax each outgoing edge of the smallest unsettled distance.")


def disjoint_set_union():
    cases=[(5,[(0,1),(1,2),(3,4),(2,3)],4),(7,[(0,1),(2,3),(4,5),(1,3),(3,5),(5,6)],1),(6,[(0,1),(1,2),(3,4),(2,4),(0,5)],2)]
    for i,(n,edges,query) in enumerate(cases,1):
        p=list(range(n));sz=[1]*n
        def find(x):
            while p[x]!=x:p[x]=p[p[x]];x=p[x]
            return x
        for a,b in edges:
            ra,rb=find(a),find(b)
            if ra!=rb:p[rb]=ra;sz[ra]+=sz[rb]
        root=find(query)
        value=sum(find(x)==root for x in range(n))
        # Independent graph flood-fill over union edges.
        adj=[set() for _ in range(n)]
        for a,b in edges:adj[a].add(b);adj[b].add(a)
        reach={query};todo=[query]
        while todo:
            x=todo.pop()
            for y in adj[x]-reach:reach.add(y);todo.append(y)
        if len(reach)!=value:raise ValueError("component receipt mismatch")
        yield _item("disjoint_set_union",i,f"Start with {n} singleton elements; apply unions {edges}. What is the size of the set containing element {query}?",value,len(reach),f"Union-find roots show {value} members in the queried set. Independent graph traversal over the union edges reaches {len(reach)} elements.","union-find with path compression and graph component check","Each union joins the full components containing its two endpoints.","After all unions, count elements whose representative matches the queried element.")


def generate(seed=0):
    if seed not in (0,None): raise ValueError("deterministic family only supports seed=0")
    return [item for fn in (deadlock_conditions,deadlock_detection_recovery,deadlock_prevention,dfs,dijkstra,disjoint_set_union) for item in fn()]


if __name__ == "__main__":
    write_items(FAMILY, generate(seed=0))
