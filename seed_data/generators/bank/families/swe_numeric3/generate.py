"""Deterministic, code-keyed software engineering practice."""
import random
import sqlite3
from bank.common import write_items
from bank.families.swe_numeric3.check import independently_solve

FAMILY = 'swe_numeric3'


def sql_join_subquery(level, rng):
    # Count matching pairs, preserving duplicate purchase rows.
    customers = list(range(1, 5 + level))
    orders = [(rng.choice(customers), rng.randint(1, 9)) for _ in range(7 + 2 * level)]
    threshold = rng.randint(2, 6)
    conn = sqlite3.connect(':memory:')
    conn.execute('CREATE TABLE customer(id INTEGER PRIMARY KEY)')
    conn.execute('CREATE TABLE purchase(customer_id INTEGER, amount INTEGER)')
    conn.executemany('INSERT INTO customer VALUES (?)', [(x,) for x in customers])
    conn.executemany('INSERT INTO purchase VALUES (?, ?)', orders)
    query = ('SELECT COUNT(*) FROM customer c JOIN purchase p ON p.customer_id = c.id '
             'WHERE p.customer_id IN (SELECT customer_id FROM purchase WHERE amount >= ?)')
    value = conn.execute(query, (threshold,)).fetchone()[0]
    qualified = {c for c, a in orders if a >= threshold}
    assert value == sum(c in qualified for c, _ in orders)
    conn.close()
    stem = (f'Customer ids are {customers}. Purchase rows (customer_id, amount) are {orders}. '
            f'Execute `SELECT COUNT(*) FROM customer c JOIN purchase p ON p.customer_id = c.id '
            f'WHERE p.customer_id IN (SELECT customer_id FROM purchase WHERE amount >= {threshold})`. '
            'Each purchase row is distinct. How many joined rows are counted?')
    solution = (f'The subquery selects customers {sorted(qualified)}.\n'
                f'The join retains each matching purchase, giving {value} rows.')
    wrong = [(len(qualified), 'counted each qualifying customer once instead of each purchase'),
             (sum(a >= threshold for _, a in orders), 'filtered purchases by amount instead of using the customer subquery'),
             (len(orders), 'ignored the subquery filter')]
    return stem, value, solution, wrong


def sql_window(level, rng):
    groups = [(1, 'A'), (2, 'B')]
    rows = [(i, 1 + i % 2, rng.randint(1, 9)) for i in range(1, 7 + 2 * level)]
    cutoff = 1 + level
    conn = sqlite3.connect(':memory:')
    conn.execute('CREATE TABLE team(id INTEGER, name TEXT)')
    conn.execute('CREATE TABLE score(id INTEGER, team_id INTEGER, points INTEGER)')
    conn.executemany('INSERT INTO team VALUES (?,?)', groups)
    conn.executemany('INSERT INTO score VALUES (?,?,?)', rows)
    query = ('SELECT COUNT(*) FROM (SELECT ROW_NUMBER() OVER (PARTITION BY t.id '
             'ORDER BY s.points DESC, s.id ASC) AS rn FROM score s JOIN team t ON s.team_id=t.id) '
             'WHERE rn <= ?')
    value = conn.execute(query, (cutoff,)).fetchone()[0]
    assert value == sum(min(cutoff, sum(row[1] == t[0] for row in rows)) for t in groups)
    conn.close()
    stem = (f'Team rows (id, name) are {groups}; score rows (id, team_id, points) are {rows}. '
            f'Join scores to teams on team_id=id. Within each team, assign ROW_NUMBER ordered by '
            f'points descending, then score id ascending. How many joined rows have row number <= {cutoff}?')
    solution = (f'Number rows separately in each team; ties are resolved by score id.\n'
                f'Keep up to {cutoff} rows per team, producing {value} rows.')
    wrong = [(len(rows), 'kept all rows rather than limiting row numbers'),
             (min(cutoff, len(rows)), 'ranked all teams together instead of partitioning'),
             (sum(min(cutoff + 1, sum(row[1] == t[0] for row in rows)) for t in groups),
              'included one extra rank per team')]
    return stem, value, solution, wrong


def tree_search(level, rng):
    values = rng.sample(range(1, 60), 7 + 2 * level)
    target = rng.choice(values)
    tree = {}
    for v in values:
        if not tree:
            tree[v] = [None, None]
            continue
        current = values[0]
        while True:
            side = int(v > current)
            if tree[current][side] is None:
                tree[current][side] = v
                tree[v] = [None, None]
                break
            current = tree[current][side]
    current = values[0]; steps = 0
    while current is not None:
        steps += 1
        if current == target:
            break
        current = tree[current][int(target > current)]
    ordered = sorted(values); lo = 0; hi = len(ordered) - 1; binary = 0
    while lo <= hi:
        mid = (lo + hi) // 2; binary += 1
        if ordered[mid] == target:
            break
        if ordered[mid] < target: lo = mid + 1
        else: hi = mid - 1
    value = steps + binary
    stem = (f'Insert {values} in order into an initially empty binary search tree (no rebalancing). '
            f'Also sort the same keys into an array. Search for {target} in both structures. '
            'Count one comparison per visited tree node or examined array element; binary search uses '
            'inclusive bounds and floor((lo+hi)/2). What is the sum of the two comparison counts?')
    solution = (f'The tree search visits {steps} nodes.\n'
                f'The binary search examines {binary} array elements, so the sum is {value}.')
    return stem, value, solution, [(steps, 'counted only the tree search'), (binary, 'counted only the array search'),
                                   (value + 1, 'counted one extra comparison after finding the key')]


def sequence_update(level, rng):
    values = rng.sample(range(10, 90), 8 + 2 * level)
    remove = rng.randint(1, len(values) - 3)
    index = rng.randint(2, len(values) - 2)
    item = rng.choice([x for x in range(1, 10) if x not in values])
    steps = index - 1
    shifts = len(values) - remove - 1
    answer = shifts + steps
    stem = (f'An array and a singly linked list both initially hold {values}. Delete {values[remove]} from '
            f'the array; independently insert {item} immediately before {values[index]} in the list. '
            'For the array, count each existing element shifted left. For the list, start at the head and count each next-pointer traversal '
            'needed to reach the predecessor; do not count allocation or pointer writes. '
            'What is the sum of shifts and traversals?')
    solution = (f'The array moves {shifts} elements; the list follows {steps} next pointers.\n'
                f'The requested sum is {answer}.')
    return stem, answer, solution, [(shifts, 'omitted linked-list traversals'), (steps, 'omitted array shifts'),
                                    (answer + 1, 'counted the predecessor as an extra traversal')]


def cookies(level, rng):
    duration = rng.randint(4, 7) + level
    requests = ([(1, '/app', 'http')] + [(2, '/other', 'https')] * 2 +
                [(duration + i, '/app', 'https') for i in range(3)] +
                [(rng.randrange(1, duration), rng.choice(('/app', '/app/item')), 'https')
                 for _ in range(1 + level)])
    rng.shuffle(requests)
    path_ok = lambda p: p == '/app' or p.startswith('/app/')
    sent = sum(t < duration and path_ok(p) and scheme == 'https' for t, p, scheme in requests)
    stem = (f'At time 0 an HTTPS response sets a host-only cookie with Path=/app, Secure and Max-Age={duration}. '
            f'The same host receives requests (seconds since time 0, path, scheme): {requests}. '
            'Assume the cookie expires at its Max-Age boundary, no request redirects, and there are no other '
            'cookies or deletion headers. How many requests carry this cookie?')
    solution = (f'Only HTTPS requests with matching paths and time strictly below {duration} carry it.\n'
                f'There are {sent} such requests.')
    return stem, sent, solution, [
        (sum(t < duration and path_ok(p) for t, p, scheme in requests), 'sent the Secure cookie over HTTP'),
        (sum(t < duration and scheme == 'https' for t, p, scheme in requests), 'ignored the cookie path'),
        (sum(path_ok(p) and scheme == 'https' for t, p, scheme in requests), 'ignored expiry')]


def virtual_calls(level, rng):
    a, b = rng.sample(range(2, 9), 2)
    types = [rng.choice(('A', 'B')) for _ in range(3 + level)]
    x = rng.randint(1, 5); start = x
    for t in types:
        x = x + a if t == 'A' else 2 * x + b
    stem = (f'In Java, interface F declares int f(int x). Class A implements f as `return x+{a};`; '
            f'class B implements it as `return 2*x+{b};`. An array of F references contains instances '
            f'of types {types}, in that order. Start x={start}; for each reference execute `x = ref.f(x)`. '
            'What integer is x after the loop?')
    solution = (f'Each interface call dispatches to its referenced instance.\n'
                f'Apply the listed operations in order to {start}; the result is {x}.')
    y = start
    for t in reversed(types): y = y + a if t == 'A' else 2 * y + b
    z = start
    for t in types[:-1]: z = z + a if t == 'A' else 2 * z + b
    return stem, x, solution, [(y, 'applied the calls in reverse order'), (z, 'omitted the last call'),
                                (start + len(types) * a, 'dispatched every call to A')]


def git_commits(level, rng):
    # A linear branch and an independent branch merge at a single two-parent commit.
    first = rng.randint(2, 5) + level
    second = rng.randint(2, 5) + level
    if level == 2:
        common = rng.randint(1, 4)
        third = rng.randint(1, 4)
        answer = 3 + common + first + second + third
        stem = (f'Git history starts with root R and {common} commits in a shared prefix ending at P. '
                f'Branches A and B start at P and add {first} and {second} commits respectively. '
                f'Merge M has the A and B tips as parents. Branch C starts at P and adds {third} commits. '
                'A final merge N has M and the C tip as parents. How many distinct commits are reachable '
                'from N by following parent links, including R, P, M and N?')
        solution = (f'Count R and the {common} prefix commits once, then all three branches.\n'
                    f'Add both merges: 1 + {common} + {first} + {second} + {third} + 2 = {answer}.')
        return stem, answer, solution, [(answer - 1, 'omitted one merge commit'),
                                         (answer + common + 1, 'counted the shared ancestry twice'),
                                         (answer - third, 'omitted branch C')]
    stem = (f'A Git repository starts with one root commit R. Branch A adds {first} commits on R. '
            f'Independently branch B adds {second} commits on R. A merge commit M has the two branch tips '
            'as parents. Count each distinct commit once, including R and M. How many commits are reachable '
            'by following parent links from M?')
    answer = first + second + 2
    solution = (f'The root is shared, followed by {first} commits on A and {second} on B.\n'
                f'Include the merge commit: 1 + {first} + {second} + 1 = {answer}.')
    return stem, answer, solution, [(answer - 1, 'omitted the merge commit'),
                                     (answer + 1, 'counted the shared root twice'),
                                     (answer - 2, 'omitted both the root and the merge')]


def security(level, rng):
    # Each route handles untrusted text and a state-changing request independently.
    if level == 2:
        routes = [(rng.choice(('html', 'script')), bool(rng.getrandbits(1)),
                   bool(rng.getrandbits(1)), bool(rng.getrandbits(1))) for _ in range(10)]
        vulnerable = lambda sink, escaped: sink == 'script' or not escaped
        csrf = lambda cookie, token: cookie and not token
        count = sum(vulnerable(s, e) and csrf(c, t) for s, e, c, t in routes)
        stem = (f'For each route, (sink, html_escaped, cross_site_cookie_sent, csrf_token_checked) is {routes}. '
                'The attacker can supply payloads for each sink. HTML escaping protects the html text sink '
                'but does not make interpolation into a script sink safe; no JavaScript encoding is used. '
                'Assume a forged state change succeeds exactly when the cross-site cookie is sent and no '
                'CSRF token is checked. How many routes are vulnerable to both XSS and CSRF?')
        solution = (f'Classify XSS by sink and escaping, and CSRF by cookie delivery and token checking.\n'
                    f'Both conditions hold on {count} routes.')
        wrong = [(sum(not e and csrf(c, t) for _, e, c, t in routes), 'treated HTML escaping as safe in scripts'),
                 (sum(vulnerable(s, e) for s, e, _, _ in routes), 'counted XSS without checking CSRF'),
                 (sum(csrf(c, t) for _, _, c, t in routes), 'counted CSRF without checking XSS')]
        return stem, count, solution, wrong
    routes = [(bool(rng.getrandbits(1)), bool(rng.getrandbits(1))) for _ in range(4 + 2 * level)]
    # Return count of routes vulnerable to both conditions, not total findings.
    count = sum(not escaped and not token for escaped, token in routes)
    stem = (f'For each route the pair (escaped, csrf_checked) is {routes}, in order. Assume unescaped '
            'untrusted text reaches an HTML context and a missing CSRF check makes the state-changing '
            'request forgeable; every other defence is absent. How many routes have both the XSS flaw '
            'and the CSRF flaw? Count routes, not individual flaws.')
    solution = (f'XSS and CSRF both apply exactly where both flags are False.\n'
                f'Counting those pairs gives {count} routes.')
    return stem, count, solution, [(sum(not e or not c for e, c in routes), 'counted either flaw instead of both'),
                                    (sum(not e for e, _ in routes), 'counted XSS alone'),
                                    (sum(not c for _, c in routes), 'counted CSRF alone')]


def race_test(level, rng):
    # Enumerate each legal read/write ordering once; a failing assertion detects a lost update.
    n = level + 2
    initial = rng.randint(1, 9)
    increment = rng.randint(1, 4)
    failing = 0
    total = 0
    def walk(status, local, value):
        nonlocal failing, total
        if all(s == 2 for s in status):
            total += 1
            failing += value != initial + n * increment
            return
        for t in range(n):
            if status[t] == 2:
                continue
            states = status.copy(); saved = local.copy()
            if states[t] == 0:
                saved[t] = value
                states[t] = 1
                walk(states, saved, value)
            else:
                states[t] = 2
                walk(states, saved, saved[t] + increment)
    walk([0] * n, [0] * n, initial)
    stem = (f'A unit test runs every ordering of {n} named threads once. Shared x starts at {initial}. '
            f'Each thread reads x into a local variable and later writes its local value plus {increment} '
            'to x. Reads and writes are atomic, a thread reads before its own write, and there is no lock. '
            f'The test asserts x == {initial + n * increment} after all writes. How many of the {total} '
            'legal operation orderings fail this assertion? Count each ordering once.')
    solution = (f'Enumerate legal read/write interleavings and apply each thread’s saved read value.\n'
                f'Of {total} schedules, {failing} leave a lost update and fail the assertion.')
    return stem, failing, solution, [(total, 'assumed every ordering loses an update'),
                                     (total - failing, 'counted passing schedules instead of failing ones'),
                                     (failing - 1, 'omitted one failing schedule')]


CASES = [
    (sql_join_subquery, ('x_sql_joins', 'x_sql_subqueries')),
    (sql_window, ('x_window_functions', 'x_sql_joins')),
    (tree_search, ('bst_search_insert', 'binary_search')),
    (sequence_update, ('singly_linked_list', 'array_vs_linked_list')),
    (cookies, ('http', 'x_sessions_and_cookies')),
    (virtual_calls, ('interfaces', 'dynamic_binding')),
    (git_commits, ('version_control_git',)),
    (security, ('x_web_security_xss', 'x_web_security_csrf')),
    (race_test, ('critical_section_problem', 'x_testing_unit')),
]


def generate(seed=0):
    items = []
    seen = set()
    for kind, (problem, skills) in enumerate(CASES):
        for level in range(3):
            for variant in range(2):
                rng = random.Random(f'{seed}:{kind}:{level}:{variant}')
                for _ in range(1000):
                    stem, value, solution, wrong = problem(level, rng)
                    if (stem not in seen and len({value, *(v for v, _ in wrong)}) == 4
                            and independently_solve(kind * 6, stem) == value):
                        break
                else:
                    raise ValueError(f'No distinct distractors for {problem.__name__} {level}')
                seen.add(stem)
                parts = ((1, 1, 1, 2), (2, 2, 2, 2), (3, 3, 3, 3))[level]
                row = dict(id=f'g_{FAMILY}_{len(items)+1:04}', family=FAMILY, question_text=stem,
                           solution=solution, tests=[{'skill': s, 'w': 1 / len(skills)} for s in skills],
                           difficulty_parts=dict(zip(('concepts', 'length', 'insight', 'calculation'), parts)),
                           difficulty_raw=sum(parts), checked_by='independent enumeration or equivalent calculation')
                if variant == 0:
                    row.update(format='numeric', answer=str(value), answer_value=float(value), tolerance=0.0)
                    row['question_text'] += ' Give an exact integer; no rounding.'
                else:
                    entries = wrong[:]
                    rng.shuffle(entries)
                    entries.insert((kind * 3 + level + seed) % 4, (value, ''))
                    row.update(format='mcq', options=[str(v) for v, _ in entries],
                               distractor_reasons=[reason for _, reason in entries],
                               answer='ABCD'[next(i for i, (_, reason) in enumerate(entries) if not reason)])
                items.append(row)
    return items


if __name__ == '__main__':
    print(write_items(FAMILY, generate()))
