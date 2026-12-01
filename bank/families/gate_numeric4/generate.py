"""Code-keyed CS questions. Run as a module to write the family."""
import random
from bank.common import write_items
from bank.families.gate_numeric4.hard import hard_problem

FAMILY = 'gate_numeric4'
PAIRS = [
    ('c_enums', 'c_formatted_io'),
    ('c_pass_by_reference', 'c_pointer_basics'),
    ('c_pointer_array_relation', 'c_array_of_pointers'),
    ('c_struct_arrays_nesting', 'c_struct_pointers'),
    ('ast_construction', 'attribute_grammars_sdd'),
    ('block_structure_scope', 'binding_lifetime'),
    ('fcfs_sjf_srtf', 'context_switching'),
    ('cache_write_policy', 'buses'),
]


def problem(kind, level, variant, rng):
    a = rng.randint(3, 9)
    b = rng.randint(2, 6)
    n = level + 2
    if kind == 0:
        # An explicit enum initializer resets the sequence of implicit values.
        body = (f'enum Tone {{ A = {a}, B, C = {a+b}, D, E }};\n'
                f'    printf("%d", B + D * {n} + E);')
        value = a+1 + (a+b+1)*n + a+b+2
        wrong = [(value-n-1, 'continued the sequence without adding one after the explicit initializer'),
                 (value+n, 'advanced D twice after the explicit initializer'),
                 (value-1, 'treated B as equal to A')]
        solution = f'B = {a+1}, D = {a+b+1}, and E = {a+b+2}.\nSubstitute these into the printf expression to obtain {value}.'
    elif kind == 1:
        body = (f'int x = {a}, y = {b};\n    int *p = &x;\n'
                f'    for (int i = 0; i < {n}; ++i) {{ *p += y; y += 1; }}\n'
                f'    printf("%d", x);')
        value = a + n*b + n*(n-1)//2
        wrong = [(a, 'updated a local pointer without changing x'),
                 (a+n*b, 'forgot that y increases after each update'),
                 (value+n, 'incremented y before using it in every iteration')]
        solution = f'The pointer p refers to x; add {b}, {b+1}, ... for {n} iterations.\nThe resulting x is {value}.'
    elif kind == 2:
        vals = [a, a+b, a+2*b, a+3*b, a+4*b]
        body = (f'int v[] = {{{", ".join(map(str, vals))}}};\n'
                f'    int *p[] = {{v + 1, v + 3, v}};\n'
                f'    int s = 0;\n    for (int i = 0; i < {n}; ++i) s += *(*(p + i) + 1);\n'
                f'    printf("%d", s);')
        selected = [vals[2], vals[4], vals[1], vals[2]][:n]
        # n <= 4: extend pointer array for the last iteration.
        body = body.replace('v + 3, v}', 'v + 3, v, v + 1}')
        value = sum(selected)
        no_offset = sum([vals[1], vals[3], vals[0], vals[1]][:n])
        wrong = [(no_offset, 'omitted the final pointer offset'),
                 (value+b, 'shifted one selected array element one place to the right'),
                 (value-b, 'shifted one selected array element one place to the left')]
        solution = f'The selected array values are {selected}.\nTheir sum is {value}.'
    elif kind == 3:
        body = (f'struct Inner {{ int x; }};\n    struct Row {{ struct Inner cell[2]; }};\n'
                + ('    struct Row rows[2] = { { { {%d}, {%d} } }, { { {%d}, {%d} } } };\n' % (a, a+b, a+2*b, a+3*b))
                + f'    struct Row *p = rows;\n    int s = 0;\n'
                f'    for (int i = 0; i < {n}; ++i) s += (p + i % 2)->cell[i / 2].x;\n'
                f'    printf("%d", s);')
        chosen = [a, a+2*b, a+b, a+3*b][:n]
        value = sum(chosen)
        wrong = [(value-a, 'omitted the first selected field'),
                 (value+b, 'increased one selected field by one step'),
                 (value-b, 'decreased one selected field by one step')]
        solution = f'The arrow selects rows and the cell index selects nested fields: {chosen}.\nAdding them gives {value}.'
    elif kind == 4:
        stem = (f'Build an abstract syntax tree for the fully parenthesised expression '
                f'`(({a} + {b}) * ({a+1} + {b+1}))` with one node per integer '
                f'and one per operator. Attach {n} more unary negation nodes above the root, '
                f'each wrapping the previous tree. A syntax-directed attribute `size` is 1 '
                f'for an integer and 1 plus the sum of child sizes for every operator. '
                f'What is the size attribute at the final root?')
        value = 7+n
        wrong = [(4, 'counted only integer leaves'),
                 (7, 'omitted all added negation nodes'),
                 (8+n, 'counted the final root twice')]
        solution = f'The original tree has four leaves and three binary operators.\nThe {n} unary nodes add {n}, giving {value} nodes.'
    elif kind == 5:
        stem = (f'In C, a function declares `static int x = {a};`. Each call then executes '
                f'`{{ int x = {b}; x += {n}; }}` and finally `return ++x;`. '
                f'The function is called {n} times in one execution. What integer does the last call return?')
        value = a+n
        wrong = [(b+n+1, 'returned the inner block variable after it went out of scope'),
                 (a+1, 'reinitialised the static variable on every call'),
                 (a+2*n, 'also applied the inner block increment to the static variable')]
        solution = f'The inner x shadows the static x and is discarded at the end of the block.\nThe static x persists and is incremented once per call, ending at {value}.'
    elif kind == 6:
        # All processes arrive together, so FCFS order is explicitly given.
        bursts = [a, b, n]
        switch = n+1
        stem = (f'Three processes arrive together at time 0, in FCFS order P, Q, R, '
                f'with CPU bursts {a}, {b}, and {n} milliseconds. A context switch '
                f'between consecutive processes takes {switch} milliseconds. No switch '
                f'is charged before P or after R. What is the completion time of R in milliseconds?')
        value = sum(bursts)+2*switch
        wrong = [(sum(bursts), 'ignored the context switches'),
                 (sum(bursts)+switch, 'counted only one of the two switches'),
                 (value+switch, 'charged an extra switch before the first process')]
        solution = f'The bursts total {sum(bursts)} ms and there are two switches of {switch} ms.\nR completes at {value} ms.'
    else:
        stem = (f'A write-through cache starts with {a} valid clean blocks. The CPU writes '
                f'{n} times to each block, and every write hits. Each write-through hit '
                f'causes one bus write to memory. Ignore all other bus traffic. '
                f'How many bus writes occur?')
        value = a*n
        wrong = [(a, 'counted one bus write per block rather than per CPU write'),
                 (0, 'treated write-through as deferred write-back'),
                 (a*(n+1), 'added a bus write per block for initial cache fill despite the stated hits')]
        solution = f'There are {a} times {n} CPU writes, and each causes one bus write.\nThe total is {value} bus writes.'
    if kind < 4:
        code = '#include <stdio.h>\nint main(void) {\n    ' + body + '\n    return 0;\n}'
        stem = 'What integer does this strictly conforming C program print?\n\n```c\n' + code + '\n```'
    return stem, value, wrong, solution


def generate(seed=0):
    items = []
    seen = set()
    for kind, skills in enumerate(PAIRS):
        for level in range(3):
            for variant in range(2):
                rng = random.Random(f'{seed}:{kind}:{level}:{variant}')
                for _ in range(1000):
                    stem, value, wrong, solution = (hard_problem(kind, variant, rng) if level == 2
                                                    else problem(kind, level, variant, rng))
                    if stem not in seen and len({value, *(w for w, _ in wrong)}) == 4:
                        break
                else:
                    raise ValueError(f'No distinct questions and distractors for {kind}, {level}')
                seen.add(stem)
                parts = ((1, 1, 1, 2), (2, 2, 2, 2), (3, 3, 3, 3))[level]
                item = dict(id=f'g_{FAMILY}_{len(items)+1:04d}', family=FAMILY,
                    format='numeric' if variant == 0 else 'mcq', question_text=stem,
                    solution=solution, tests=[{'skill': s, 'w': 0.5} for s in skills],
                    checked_by='computed key and independent test',
                    difficulty_parts=dict(zip(('concepts', 'length', 'insight', 'calculation'), parts)),
                    difficulty_raw=sum(parts))
                if variant == 0:
                    ask = ('Give the integer it prints.',) * 4 + ('Give the number of nodes.', 'Give the integer value.',
                           'Give the answer in milliseconds.', 'Give the number of bus writes.')
                    item['question_text'] += '\n' + ask[kind]
                    item.update(answer=str(value), answer_value=float(value), tolerance=0.0)
                else:
                    entries = [(value, '')] + wrong
                    rng.shuffle(entries)
                    item['options'] = [str(v) for v, _ in entries]
                    item['distractor_reasons'] = [reason for _, reason in entries]
                    item['answer'] = 'ABCD'[next(i for i, (_, reason) in enumerate(entries) if not reason)]
                    if kind == 2:
                        item['signals'] = ['c_pointer_arithmetic' if reason == 'omitted the final pointer offset' else None
                                           for _, reason in entries]
                items.append(item)
    return items


if __name__ == '__main__':
    write_items(FAMILY, generate())
