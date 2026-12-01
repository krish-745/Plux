"""Find structural defects in a screen graph and score screen/kind flags."""
from collections import deque

TERMINAL = {'success'}


def check(flow):
    screens = {s['id']: s for s in flow['screens']}
    edges = {key: [] for key in screens}
    for t in flow['transitions']:
        edges[t['from']].append(t)
    parent = {flow['start']: None}
    queue = deque([flow['start']])
    while queue:
        source = queue.popleft()
        for t in edges[source]:
            if t['to'] not in parent:
                parent[t['to']] = source
                queue.append(t['to'])

    def can_return(source, target):
        seen = {source}
        todo = [source]
        while todo:
            for t in edges[todo.pop()]:
                if t['to'] == target:
                    return True
                if t['to'] not in seen:
                    seen.add(t['to'])
                    todo.append(t['to'])
        return False

    flaws = set()
    for sid, screen in screens.items():
        kind = screen['kind']
        out = edges[sid]
        if sid not in parent:
            flaws.add(('unreachable', sid))
            continue
        if kind not in TERMINAL and not out:
            flaws.add(('dead_end', sid))
        if kind == 'form' and any(t['trigger'] == 'submit' for t in out) and not any(screens[t['to']]['kind'] == 'error' for t in out):
            flaws.add(('missing_error_state', sid))
        if kind == 'list' and not any(screens[t['to']]['kind'] == 'empty' for t in out):
            flaws.add(('missing_empty_state', sid))
        if parent[sid] is not None and kind not in TERMINAL and out and not can_return(sid, parent[sid]):
            flaws.add(('no_back_path', sid))
        for t in out:
            if t['trigger'] in {'delete', 'pay'} and screens[t['to']]['kind'] != 'confirm':
                flaws.add(('destructive_without_confirm', sid))
    return [{'kind': kind, 'screen': screen} for kind, screen in sorted(flaws)]


def score(flow, student_flags):
    valid_kinds = {'dead_end', 'missing_error_state', 'missing_empty_state', 'no_back_path', 'unreachable', 'destructive_without_confirm'}
    ids = {s['id'] for s in flow['screens']}
    flags = set()
    for flag in student_flags:
        if not isinstance(flag, dict) or set(flag) != {'kind', 'screen'} or flag['kind'] not in valid_kinds or flag['screen'] not in ids:
            raise ValueError('flags must identify a valid flaw kind and screen')
        flags.add((flag['kind'], flag['screen']))
    actual = {(f['kind'], f['screen']) for f in check(flow)}
    found = len(flags & actual)
    return {'found': found, 'missed': len(actual - flags), 'false_flags': len(flags - actual),
            'recall': found / len(actual) if actual else 0.0,
            'precision': found / len(flags) if flags else 0.0}
