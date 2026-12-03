"""Deterministic software and AI questions with computed integer keys."""
import random
from bank.common import write_items

FAMILY = 'swe_ai_numeric2'
PAIRS = [
 ('classes_objects_methods', 'defining_classes'),
 ('inheritance_basics', 'method_overriding'),
 ('imperative_paradigm', 'c_runtime_debugging'),
 ('neural_network_intro', 'tensors_vectorization'),
 ('mutex_semaphores', 'threads_vs_processes'),
 ('autoregressive_pretraining', 'decoder_only_transformer'),
 ('bfs_search_ai', 'a_star_search'),
 ('amortized_analysis',),
 ('sql_indexing',),
]


def problem(kind, level, variant, rng, wide=False):
    a, b = rng.randint(2, 30 if wide else 6), rng.randint(2, 5)
    n = level + 2
    if kind == 0:
        # Repeated calls mutate the same instance; a second instance is untouched.
        stem = (f'In Python, `class Box` has `__init__(self, x): self.x = x` and '
                f'`add(self, y): self.x += y; return self.x`. Create `p = Box({a})` '
                f'and `q = Box({b})`. Call `p.add({b})` {n} times, then call '
                f'`q.add(p.x)` once. What integer does the last call return?')
        value = b + a + n*b
        wrong = [(a+n*b, 'ignored the initial value of q'), (a+b, 'ignored q and counted only one call on p'),
                 (b+a+n*b+b, 'added the initial value of q twice')]
        solution = f'After the calls, p.x = {a} + {n} × {b} = {a+n*b}.\nThe last call adds that to q.x = {b}, giving {value}.'
    elif kind == 1:
        stem = (f'In Python, `Base.f(self, x)` returns `x + {a}`. `Child` inherits '
                f'`Base` and overrides `f` to return `2 * super().f(x)`. Let '
                f'`obj = Child()` and `x = {b}`. Repeat `x = obj.f(x)` {n} times. '
                f'What integer is x afterwards?')
        x=b
        for _ in range(n): x=2*(x+a)
        value=x
        wrong = [(b+n*a, 'dispatched to the base method without the override'),
                 (2**n*b+n*a, 'added the base increment only once per iteration outside the multiplication'),
                 (2**n*b, 'ignored the base method increment')]
        solution = f'Each virtual call applies x → 2(x + {a}).\nStarting from {b}, apply this {n} times to obtain {value}.'
    elif kind == 2:
        stem = (f'A program starts with `x = {a}` and `total = 0`. For i = 1 through {n} '
                f'inclusive, it first executes `x = x + {b} * i` and then `total = total + x`. '
                f'What integer is total after the loop?')
        x=a; value=0
        for i in range(1,n+1): x+=b*i; value+=x
        wrong = [(n*a+b*sum(i*(n-i) for i in range(1,n+1)), 'added x before updating it'),
                 (a+b*n*(n+1)//2, 'reported the final x instead of total'),
                 ((n-1)*a+b*sum(i*(n-i+1) for i in range(1,n)), 'omitted the final iteration')]
        solution = f'Trace x after each update and add those values to total.\nThe {n} accumulated values sum to {value}.'
    elif kind == 3:
        stem = (f'A dense layer has {a} input features and {b} output neurons, each with one bias. '
                f'It is applied independently to a batch of {n} input vectors. How many trainable '
                f'scalar parameters does this layer have? The same parameters are shared across the batch.')
        value=(a+1)*b
        wrong=[(a*b,'omitted the biases'),(n*value,'counted a separate parameter set per batch element'),
               (a+b,'counted one weight per input instead of per connection')]
        solution=f'There are {a} weights and one bias per neuron.\nThus the shared parameter count is ({a} + 1) × {b} = {value}.'
    elif kind == 4:
        stem=(f'A counting semaphore starts at {a}. A single process has {n} threads, each making '
              f'{b} successful wait operations and no posts. Every wait decrements the semaphore '
              f'by 1. Before these waits, another thread makes exactly {n*b} posts, each incrementing '
              f'it by 1. All operations finish. What is the final semaphore value?')
        value=a
        wrong=[(a+n*b,'ignored the waits'),(0,'ignored the initial count'),(a+2*n*b,'treated waits as increments')]
        solution=f'The posts add {n*b}; the successful waits subtract {n} × {b} = {n*b}.\nThe final count is {a}.'
    elif kind == 5:
        stem=(f'During next-token pretraining, a decoder-only transformer uses a causal attention mask on a sequence of {a+n} tokens. '
              f'Each query position may attend to itself and every earlier position, with no padding. '
              f'Across one attention head, how many query-key position pairs are allowed?')
        m=a+n; value=m*(m+1)//2
        wrong=[(m*m,'allowed attention to future positions'),(m*(m-1)//2,'excluded each position itself'),
               (m,'allowed only self-attention')]
        solution=f'The successive queries have 1, 2, ..., {m} permitted keys.\nTheir sum is {m} × {m+1} / 2 = {value}.'
    elif kind == 6:
        # A* with h=0 equals uniform-cost search; all edges have cost one.
        stem=(f'An unweighted directed graph is a chain S → A → B → G with {a} additional '
              f'dead-end neighbors of S and {n} additional dead-end neighbors of A. All edges '
              f'cost 1. BFS and A* with heuristic h = 0 both seek G. How many edges are on '
              f'the shortest path they return? Dead ends have no outgoing edges.')
        value=3
        wrong=[(a+n+3,'counted dead-end edges in the path'),(2,'omitted the last edge'),(4,'counted vertices rather than edges')]
        solution='The only route to G is S → A → B → G.\nIt has 3 edges; dead ends do not belong to the path.'
    elif kind == 7:
        stem=(f'An initially empty dynamic array has capacity 1. Before an insertion into a full '
              f'array, it doubles capacity and copies all existing elements. Inserting the new '
              f'element costs 1; each copied element also costs 1. What is the total cost of '
              f'the first {2**(level+2)+variant} insertions?')
        count=2**(level+2)+variant; cap=1; copies=0
        while cap<count: copies+=cap; cap*=2
        value=count+copies
        wrong=[(count,'ignored all copy costs'),(copies,'ignored insertion costs'),(count+2*copies,'counted each copied element twice')]
        solution=f'Copies occur at capacities 1, 2, ... up to {cap//2}, totalling {copies}.\nAdd {count} insertion costs to get {value}.'
    else:
        stem=(f'A B+ tree stores all records in leaves. Every leaf holds at most {a} records; '
              f'every internal node has at most {b} children. The root is internal and every '
              f'root-to-leaf path has exactly {n} edges. What is the maximum number of records '
              f'the tree can hold?')
        value=a*b**n
        wrong=[(b**n,'counted leaves but not records per leaf'),(a*b*(n+1),'multiplied by levels instead of branching at each level'),
               (a*b**(n-1),'omitted one internal level')]
        solution=f'At depth {n} there can be {b}^{n} leaves.\nWith {a} records per leaf, the maximum is {value}.'
    return stem, value, wrong, solution


def generate(seed=0):
    items=[]; seen=set()
    for kind, skills in enumerate(PAIRS):
        for level in range(3):
            for variant in range(2):
                rng=random.Random(f'{seed}:{kind}:{level}:{variant}')
                # Redraw if named mistakes collide with one another or the answer.
                # Some kinds have few distinct stems (kind 5 has 7 across all levels); a seed that uses them up
                # draws `a` from a wider range, so seed 0's items stay as they are.
                for attempt in range(2000):
                    stem, value, wrong, solution=problem(kind, level, variant, rng, wide=attempt >= 1000)
                    if stem not in seen and len({value, *(v for v, _ in wrong)}) == 4:
                        break
                else:
                    raise ValueError(f'no distinct distractors for {kind}, {level}, {variant}')
                seen.add(stem)
                item={'id': f'g_{FAMILY}_{len(items)+1:04d}', 'family': FAMILY,
                      'format': 'numeric' if variant == 0 else 'mcq', 'question_text': stem,
                      'solution': solution, 'tests': [{'skill': s, 'w': 1/len(skills)} for s in skills],
                      'checked_by': 'deterministic computation and independent test',
                      'difficulty_parts': dict(zip(('concepts','length','insight','calculation'),
                                                   ((1,1,1,2),(2,2,2,2),(3,3,3,3))[level])),
                      'difficulty_raw': (5,8,12)[level]}
                if variant == 0:
                    item['question_text'] += ' Give the exact integer count or value; no rounding.'
                    item.update(answer=str(value), answer_value=float(value), tolerance=0.0)
                else:
                    entries=[(value, '')]+wrong
                    rng.shuffle(entries)
                    item['options']=[str(v) for v, _ in entries]
                    item['distractor_reasons']=[reason for _, reason in entries]
                    item['answer']='ABCD'[next(i for i, (_, reason) in enumerate(entries) if not reason)]
                items.append(item)
    return items


if __name__ == '__main__':
    write_items(FAMILY, generate())




