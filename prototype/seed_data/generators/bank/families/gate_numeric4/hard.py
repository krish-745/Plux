"""Multi-step variants for the hard band."""


def hard_problem(kind, variant, rng):
    a, b = rng.randint(4, 9), rng.randint(2, 5)
    if kind == 0:
        body = (f'enum Tone {{ A = {a}, B, C = {a+b}, D, E }};\n'
                '    int v[] = { B, D, E };\n    int s = 0;\n'
                '    for (int i = 0; i < 3; ++i) s += (i + 1) * v[i];\n'
                '    printf("%d", s - C);')
        vals = [a+1, a+b+1, a+b+2]
        total = sum((i+1)*x for i, x in enumerate(vals))
        value = total-(a+b)
        wrong = [(total, 'forgot to subtract C'),
                 (sum(vals)-(a+b), 'ignored the position weights in the loop'),
                 (value-5, 'used the explicit C value for D and C+1 for E')]
        solution = f'The array is {vals}; the weighted sum is {total}.\nSubtract C = {a+b} to get {value}.'
    elif kind == 1:
        body = (f'int x = {a}, y = {b};\n    int *p = &x, *q = &y;\n'
                '    for (int i = 0; i < 3; ++i) { *p += *q; q = p; p = &y; }\n'
                '    printf("%d", x + y);')
        x = a+b
        y = 2*(b+x)
        value = x+y
        wrong = [(a+b, 'ignored all writes through the pointers'),
                 (x+b, 'ignored the two writes to y'),
                 (x+(b+2*x), 'kept q pointing to x after the second iteration')]
        solution = f'After the first iteration x = {x}; p and q then point at y after the second.\nThe final y is {y}, so x + y = {value}.'
    elif kind == 2:
        v = [a+i*b for i in range(5)]
        body = (f'int v[] = {{{", ".join(map(str, v))}}};\n'
                '    int *p[] = { v + 1, v + 3, v, v + 1 };\n    int s = 0;\n'
                '    for (int i = 0; i < 4; ++i) {\n'
                '        *p[i] += i + 1;\n        s += *(p[i] + 1);\n    }\n'
                '    printf("%d", s);')
        original = v[2]+v[4]+v[1]+v[2]
        value = original+1
        wrong = [(original, 'ignored the first update before the later alias reads v[1]'),
                 (value-v[2], 'omitted the last iteration'),
                 (value+1, 'counted the first update twice in the third read')]
        solution = f'The reads are {v[2]}, {v[4]}, {v[1]+1}, {v[2]}.\nThe first update changes v[1] before the third read; their sum is {value}.'
    elif kind == 3:
        rows = [[a, a+b], [a+2*b, a+3*b]]
        body = ('struct Inner { int x; };\n    struct Row { struct Inner cell[2]; };\n'
                + ('    struct Row rows[2] = { { { {%d}, {%d} } }, { { {%d}, {%d} } } };\n' % (a, a+b, a+2*b, a+3*b))
                + '    struct Row *p = rows;\n    int s = 0;\n'
                '    for (int i = 0; i < 4; ++i) {\n'
                '        (p + i % 2)->cell[i / 2].x += i + 1;\n'
                '        s += (p + i % 2)->cell[1 - i / 2].x;\n    }\n'
                '    printf("%d", s);')
        read = [rows[0][1], rows[1][1], rows[0][0]+1, rows[1][0]+2]
        value = sum(read)
        wrong = [(sum([rows[0][1], rows[1][1], rows[0][0], rows[1][0]]), 'ignored earlier writes to the fields read later'),
                 (value-read[-1], 'omitted the last iteration'),
                 (value-1, 'ignored the first earlier update when it was read')]
        solution = f'Trace each row and cell update before its later read: the reads are {read}.\nTheir sum is {value}.'
    elif kind == 4:
        stem = (f'Construct a separate AST node for every occurrence in `(({a}+{b})*({a}+{b}))+({a}-{b})`; '
                f'do not share identical subtrees. An integer leaf has attribute equal to its value. '
                f'For every operator, its attribute is the sum of its children\'s attributes plus '
                f'1 for `+`, 2 for `-`, or 3 for `*`. What is the root attribute?')
        value = 3*(a+b)+8
        wrong = [(value-(a+b+1), 'shared the two identical addition subtrees'),
                 (value-2*b, 'subtracted the right child at the minus node'),
                 (value-8, 'omitted the operator contributions')]
        solution = f'The six separate leaves sum to 3({a}+{b}) and the five operators contribute 8.\nThe root attribute is {value}.'
    elif kind == 5:
        body = (f'int z = 1;\n    int out = 0;\n    for (int i = 0; i < 3; ++i) out = f(&z);\n'
                '    printf("%d", out + z);')
        prefix = (f'int f(int *p) {{\n    static int x = {a};\n'
                  f'    {{ int x = *p; x += {b}; *p = x; }}\n'
                  '    x += *p;\n    return x;\n}\n')
        z = 1+3*b
        out = a+3+6*b
        value = out+z
        wrong = [(a+2*z, 'reinitialised the static variable on the final call'),
                 (a+3+3*b+z, 'assumed p retained its original value on every call'),
                 (out, 'forgot to add the final z to the returned value')]
        solution = f'The three calls set z to {1+b}, {1+2*b}, and {z}; the static x accumulates all three.\nThe final return is {out}; adding z gives {value}.'
    elif kind == 6:
        switch = 2
        c = a+b
        stem = (f'At time 0, FCFS has processes P, Q, R ready in that order. P runs for {a} ms, '
                f'blocks for 1 ms of I/O, then rejoins the ready queue tail and needs another {b} ms '
                f'of CPU. Q needs {b+1} ms and R needs {c} ms. Every change between processes '
                f'costs {switch} ms; no charge occurs before the first dispatch or after completion. '
                f'The I/O runs in parallel and P rejoins during the first switch. '
                f'What is P\'s total time spent ready but not running, including its dispatch switches, in ms?')
        # P is blocked for the first millisecond of the switch away.
        value = (b+1)+c+3*switch-1
        wrong = [((b+1)+c, 'ignored all dispatch-switch time'),
                 (value+1, 'included the blocked I/O millisecond as ready time'),
                 (value+switch, 'charged an extra switch before the first dispatch')]
        solution = (f'P returns after 1 ms of the first 2 ms switch, behind Q and R.\n'
                    f'It waits 1 + {b+1} + 2 + {c} + 2 = {value} ms before its second run.')
    else:
        n = rng.randint(3, 8)
        stem = (f'A two-line fully associative cache starts empty. On a miss it fetches one block '
                f'over the bus and uses LRU replacement. Compare write-back, write-allocate with '
                f'write-through, write-allocate. In both cases a miss fetches before the access; '
                f'write-through sends every CPU write to memory; write-back sends a dirty block '
                f'on eviction and at the final flush. Each fetch or memory write is one bus transaction. '
                f'Process `R A, W A, W B, R C`, then `W A` {n} times, then `W C, R B`, '
                f'and finally flush dirty lines. How many fewer bus transactions does write-back use?')
        # Both policies see five misses. Write-back evicts dirty A, B, and A, then flushes C.
        # Write-through writes once per CPU write; both have the same reads.
        value = n-1
        wrong = [(n+3, 'counted write-through writes but omitted all write-back writes'),
                 (n+1, 'omitted two dirty write-back evictions or flushes'),
                 (n, 'omitted one dirty write-back eviction or flush')]
        solution = (f'The access order gives the same five block fetches under both policies.\n'
                    f'Write-through performs {n+3} writes; write-back performs four, so it saves {value} transactions.')
    if kind < 4 or kind == 5:
        code = '#include <stdio.h>\n' + (prefix if kind == 5 else '') + 'int main(void) {\n    ' + body + '\n    return 0;\n}'
        stem = 'What integer does this strictly conforming C program print?\n\n```c\n' + code + '\n```'
    return stem, value, wrong, solution
