import ast
import re
from collections import OrderedDict

from bank.families.gate_numeric4.generate import generate


def answer(item):
    return int(item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])])


def test_hard_ast_attributes():
    for item in generate()[28:30]:
        expression = re.search(r'`([^`]+)`', item['question_text']).group(1)
        def visit(node):
            if isinstance(node, ast.Constant):
                return node.value
            return visit(node.left) + visit(node.right) + {ast.Add: 1, ast.Sub: 2, ast.Mult: 3}[type(node.op)]
        assert answer(item) == visit(ast.parse(expression, mode='eval').body)


def test_hard_fcfs_ready_time():
    for item in generate()[40:42]:
        stem = item['question_text']
        q, r = map(int, re.search(r'Q needs (\d+) ms and R needs (\d+)', stem).groups())
        # Time on the ready queue is the end of P's dispatch minus its I/O return.
        first_switch_start = int(re.search(r'P runs for (\d+) ms', stem).group(1))
        ready_at = first_switch_start + 1
        resume_at = first_switch_start + 2 + q + 2 + r + 2
        assert answer(item) == resume_at-ready_at


def bus_count(accesses, write_back):
    cache = OrderedDict()
    transactions = 0
    for op, block in accesses:
        if block not in cache:
            transactions += 1
            if len(cache) == 2:
                _, dirty = cache.popitem(last=False)
                transactions += int(write_back and dirty)
            cache[block] = False
        dirty = cache.pop(block)
        if op == 'W':
            if write_back:
                dirty = True
            else:
                transactions += 1
        cache[block] = dirty
    return transactions + (sum(cache.values()) if write_back else 0)


def test_hard_cache_policies_independently_simulated():
    for item in generate()[46:48]:
        n = int(re.search(r'then `W A` (\d+) times', item['question_text']).group(1))
        accesses = [('R', 'A'), ('W', 'A'), ('W', 'B'), ('R', 'C')] + [('W', 'A')]*n + [('W', 'C'), ('R', 'B')]
        assert answer(item) == bus_count(accesses, False)-bus_count(accesses, True)
