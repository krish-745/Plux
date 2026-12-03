import re
import subprocess
import sys
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.swe_ai_numeric2.generate import FAMILY, PAIRS, generate


def key(item):
    return int(item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])])


def test_items_and_spread():
    items = generate()
    assert len(items) == 54
    assert len({s for pair in PAIRS for s in pair}) == 16
    assert all(not check_item(item) for item in items)
    assert not check_spread(items)
    assert len({item['question_text'] for item in items}) == len(items)


def test_independent_resolutions():
    # Recover the given numbers from the published stems, then use a different method.
    for i, item in enumerate(generate()[:24]):
        stem = item['question_text']
        if i < 6:
            a, b, arg, n = map(int, re.search(r'p = Box\((\d+)\).*q = Box\((\d+)\).*p.add\((\d+)\)` (\d+) times', stem).groups())
            p, q = [a], [b]
            for _ in range(n): p[0] += arg
            q[0] += p[0]
            expected = q[0]
        elif i < 12:
            a, b, n = map(int, re.search(r'returns `x \+ (\d+)`.*`x = (\d+)`.*\(x\)` (\d+) times', stem).groups())
            expected = (2 ** n) * b + 2*a*(2 ** n - 1)
        elif i < 18:
            a, n, b = map(int, re.search(r'`x = (\d+)`.*through (\d+).*`x = x \+ (\d+) \* i`', stem).groups())
            expected = n*a + b*sum(j*(n-j+1) for j in range(1, n+1))
        else:
            a, b = map(int, re.search(r'has (\d+) input features and (\d+) output neurons', stem).groups())
            expected = len([(output, feature) for output in range(b) for feature in range(a+1)])
        assert key(item) == expected, item['id']


def test_rerun_writes_identical_bytes():
    path = Path('bank/out') / f'{FAMILY}.jsonl'
    before = path.read_bytes()
    subprocess.run([sys.executable, '-m', 'bank.families.swe_ai_numeric2.generate'], check=True)
    assert path.read_bytes() == before
