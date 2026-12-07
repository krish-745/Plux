"""Independent re-solvers for software engineering items."""
import ast
import itertools
import re


def lists(text):
    return [ast.literal_eval(x) for x in re.findall(r'\[[^\]]*\]', text)]


def independently_solve(index, text):
    kind = index // 6
    nums = [int(x) for x in re.findall(r'\d+', text)]
    if kind == 0:
        purchases = lists(text)[1]
        threshold = int(re.search(r'amount >= (\d+)', text).group(1))
        return sum(any(c == d and amount >= threshold for d, amount in purchases) for c, _ in purchases)
    if kind == 1:
        teams, scores = lists(text)
        limit = int(re.search(r'number <= (\d+)', text).group(1))
        ordered = sorted(scores, key=lambda s: (s[1], -s[2], s[0]))
        return sum(sum(s[1] == team for s in ordered[:i + 1]) <= limit for i, (_, team, _) in enumerate(ordered))
    if kind == 2:
        values = lists(text)[0]
        target = int(re.search(r'Search for (\d+)', text).group(1))
        # Insert into a nested representation and traverse it.
        root = [values[0], None, None]
        for x in values[1:]:
            node = root
            while True:
                side = 1 if x < node[0] else 2
                if node[side] is None:
                    node[side] = [x, None, None]; break
                node = node[side]
        node = root; visits = 1
        while node[0] != target:
            node = node[1 if target < node[0] else 2]; visits += 1
        seq = sorted(values)
        while seq:
            middle = (len(seq) - 1) // 2
            visits += 1
            if seq[middle] == target: return visits
            seq = seq[:middle] if target < seq[middle] else seq[middle + 1:]
    if kind == 3:
        values = lists(text)[0]
        deleted = int(re.search(r'Delete (\d+)', text).group(1))
        before = int(re.search(r'immediately before (\d+)', text).group(1))
        i = values.index(deleted)
        j = values.index(before)
        return len(values[i + 1:]) + len(values[1:j])
    if kind == 4:
        duration = int(re.search(r'Max-Age=(\d+)', text).group(1))
        return len([1 for time, path, scheme in lists(text)[0]
                    if time < duration and (path == '/app' or path.startswith('/app/')) and scheme == 'https'])
    if kind == 5:
        a = int(re.search(r'return x\+(\d+)', text).group(1))
        b = int(re.search(r'return 2\*x\+(\d+)', text).group(1))
        x = int(re.search(r'Start x=(\d+)', text).group(1))
        for t in lists(text)[0]: x = x + a if t == 'A' else x + x + b
        return x
    if kind == 6:
        if 'shared prefix' in text:
            common = int(re.search(r'R and (\d+) commits', text).group(1))
            first, second = map(int, re.search(r'add (\d+) and (\d+) commits', text).groups())
            third = int(re.search(r'P and adds (\d+)', text).group(1))
            return len({'R', 'M', 'N'} | {f'P{i}' for i in range(common)} |
                       {f'A{i}' for i in range(first)} | {f'B{i}' for i in range(second)} |
                       {f'C{i}' for i in range(third)})
        a = int(re.search(r'Branch A adds (\d+)', text).group(1))
        b = int(re.search(r'branch B adds (\d+)', text).group(1))
        return len({'R', 'M'} | {f'A{i}' for i in range(a)} | {f'B{i}' for i in range(b)})
    if kind == 7:
        if 'cross_site_cookie_sent' in text:
            return sum((sink == 'script' or not escaped) and cookie and not token
                       for sink, escaped, cookie, token in lists(text)[0])
        return lists(text)[0].count((False, False))
    n = int(re.search(r'ordering of (\d+) named', text).group(1))
    start = int(re.search(r'starts at (\d+)', text).group(1))
    inc = int(re.search(r'local value plus (\d+)', text).group(1))
    fail = 0
    for events in itertools.permutations(range(2 * n)):
        if any(events.index(2 * t) > events.index(2 * t + 1) for t in range(n)): continue
        value = start; read = {}
        for event in events:
            t, op = divmod(event, 2)
            if op == 0: read[t] = value
            else: value = read[t] + inc
        fail += value != start + n * inc
    return fail

