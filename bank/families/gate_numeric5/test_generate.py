def test_first_four_skills():
    import ast
    import math
    import re
    from bank.common import check_item, check_spread
    from bank.families.gate_numeric5.generate import generate

    items = generate()
    assert len(items) == 96
    assert not check_spread(items)
    assert all(not check_item(item) for item in items)
    for item in items[:24]:
        text = item['question_text']
        skill = item['tests'][0]['skill']
        if skill == 'x_trees_and_bst_traversals':
            n, rank = map(int, re.search(r'numbered 1 through (\d+).*the (\d+)th visited', text).groups())
            stack, current, sequence = [], 1, []
            while stack or current <= n:
                while current <= n:
                    stack.append(current)
                    current *= 2
                current = stack.pop()
                sequence.append(current)
                current = current * 2 + 1
            expected = sequence[rank-1]
        elif skill == 'x_topological_sort':
            vertices, edges = re.search(r'has vertices (\[.*?\]) and edges (\[.*?\]);', text).groups()
            vertices, edges = ast.literal_eval(vertices), ast.literal_eval(edges)
            expected = math.factorial(len(vertices)) // math.factorial(len(edges)+1)
        else:
            l, r = re.search(r'Tables L\(id,k\) = (\[.*?\]) and R\(k,v\) = (\[.*?\]) contain', text).groups()
            l, r = ast.literal_eval(l), ast.literal_eval(r)
            pairs = [(i, v) for i, k in l for j, v in r if k == j]
            expected = len(pairs) if skill == 'x_sql_joins' else sum(v for i, v in pairs if i % 2 == 0)
        answer = item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])]
        assert __import__('fractions').Fraction(answer) == expected


def test_next_four_skills():
    import ast
    import itertools
    import re
    from collections import deque
    from bank.families.gate_numeric5.generate import generate
    for item in generate()[24:48]:
        text = item['question_text']
        skill = item['tests'][0]['skill']
        if skill == 'x_quick_sort':
            values = ast.literal_eval(re.search(r'partition to (\[.*?\])', text).group(1))
            expected = sum(x <= values[-1] for x in values[:-1])
        elif skill == 'x_operating_systems_scheduling':
            bursts = ast.literal_eval(re.search(r'bursts (\[.*?\]) milliseconds', text).group(1))
            q = int(re.search(r'quantum is (\d+)', text).group(1))
            remaining = bursts[:]
            queue = deque(range(len(bursts)))
            time = 0
            finish = [0]*len(bursts)
            while queue:
                i = queue.popleft()
                run = min(q, remaining[i]); time += run; remaining[i] -= run
                if remaining[i]: queue.append(i)
                else: finish[i] = time
            expected = __import__("fractions").Fraction(sum(finish)-sum(bursts), len(bursts))
        elif skill == 'x_operating_systems_deadlocks':
            maximum, alloc, available = re.search(r'claims are (\[.*?\]), current allocations are (\[.*?\]), and (\d+) units', text).groups()
            maximum, alloc, available = ast.literal_eval(maximum), ast.literal_eval(alloc), int(available)
            def safe(order):
                work = available
                for i in order:
                    if maximum[i]-alloc[i] > work: return False
                    work += alloc[i]
                return True
            expected = int(any(safe(p) for p in itertools.permutations(range(len(maximum)))))
        else:
            vertices, edges = re.search(r'vertices (\[.*?\]) and weighted edges (\[.*?\]), written', text).groups()
            vertices, edges = ast.literal_eval(vertices), ast.literal_eval(edges)
            weights = []
            for subset in itertools.combinations(edges, len(vertices)-1):
                seen = {vertices[0]}
                for _ in vertices:
                    for a, b, _ in subset:
                        if a in seen: seen.add(b)
                        if b in seen: seen.add(a)
                if len(seen) == len(vertices): weights.append(sum(e[2] for e in subset))
            expected = min(weights)
        answer = item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])]
        assert __import__('fractions').Fraction(answer) == expected



def test_third_four_skills():
    import ast
    import itertools
    import re
    from bank.families.gate_numeric5.generate import generate
    for item in generate()[48:72]:
        text = item['question_text']; skill = item['tests'][0]['skill']
        if skill == 'x_lis_lcs':
            a, b = re.search(r'strings `([^`]*)` and `([^`]*)`', text).groups()
            def subsequences(s):
                return {''.join(c for i, c in enumerate(s) if mask & (1 << i)) for mask in range(1 << len(s))}
            expected = max(map(len, subsequences(a) & subsequences(b)))
        elif skill == 'x_linked_lists_reversal':
            values, k, rank = re.search(r'contains (\[.*?\]).*group of (\d+) nodes.*position (\d+)', text).groups()
            values, k, rank = ast.literal_eval(values), int(k), int(rank)-1
            base = rank // k * k
            expected = values[base+k-1-rank%k] if base+k <= len(values) else values[rank]
        elif skill == 'x_graphs_dijkstra':
            vertices, edges = re.search(r'vertices (\[.*?\]) and edges (\[.*?\]), written', text).groups()
            vertices, edges = ast.literal_eval(vertices), ast.literal_eval(edges)
            d = [float('inf')]*len(vertices); d[0] = 0
            for _ in vertices:
                for a, b, w in edges: d[b] = min(d[b], d[a]+w)
            expected = d[-1]
        else:
            edges = ast.literal_eval(re.search(r'and edges (\[.*?\])\.', text).group(1))
            # The graph is a forward chain plus one edge from its last vertex to an ancestor.
            expected = sum(a >= b for a, b in edges)
        answer = item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])]
        assert __import__('fractions').Fraction(answer) == expected



def test_final_four_skills():
    import ast
    import re
    from collections import deque
    from bank.families.gate_numeric5.generate import generate
    for item in generate()[72:]:
        text = item['question_text']; skill = item['tests'][0]['skill']
        if skill == 'x_computer_architecture_pipelining':
            stages, n, stalls = re.search(r'empty (\d+)-stage pipeline processes (\d+) instructions.*add (\[.*?\])', text).groups()
            expected = int(stages)+int(n)-1+sum(ast.literal_eval(stalls))
        elif skill == 'x_binary_search':
            target, values = re.search(r'search for (\d+) in the sorted array (\[.*?\])', text).groups()
            values, target = ast.literal_eval(values), int(target)
            remaining, expected = values, 0
            while remaining:
                mid = (len(remaining)-1)//2; expected += 1
                if remaining[mid] == target: break
                remaining = remaining[mid+1:] if remaining[mid] < target else remaining[:mid]
        elif skill == 'x_bfs_dfs':
            vertices, edges, rank = re.search(r'vertices (\[.*?\]) and edges (\[.*?\]).*position (\d+)', text).groups()
            vertices, edges, rank = ast.literal_eval(vertices), ast.literal_eval(edges), int(rank)
            seen, queue, order = {0}, deque([0]), []
            while queue:
                u = queue.popleft(); order.append(u)
                neighbours = sorted(b if a == u else a for a,b in edges if u in (a,b))
                for v in neighbours:
                    if v not in seen: seen.add(v); queue.append(v)
            expected = order[rank-1]
        else:
            miss = int(re.search(r'miss rate is (\d+)%', text).group(1))
            expected = ((100-miss)*1 + miss*101)//100
        answer = item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])]
        assert int(answer) == expected



def test_output_is_deterministic_and_valid():
    from collections import Counter
    from bank.common import band, check_item, check_spread, write_items
    from bank.families.gate_numeric5.generate import FAMILY, SKILLS, generate
    items = generate(0)
    assert len(items) == 96
    assert len({it['question_text'] for it in items}) == 96
    assert len({it['id'] for it in items}) == 96
    assert all(not check_item(it) for it in items)
    assert not check_spread(items)
    counts = Counter((it['tests'][0]['skill'], band(it['difficulty_raw'])) for it in items)
    assert all(counts[s, b] == 2 for s in SKILLS for b in ('easy', 'medium', 'hard'))
    assert all(2 <= len(it['solution'].splitlines()) <= 5 for it in items)
    assert {it['format'] for it in items} == {'numeric', 'mcq'}
    from pathlib import Path
    path = Path('bank/out') / f'{FAMILY}.jsonl'
    before = path.read_bytes()
    assert write_items(FAMILY, items).read_bytes() == before
    assert write_items(FAMILY, generate(0)).read_bytes() == before

