import json
import re
import subprocess
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from bank.common import band, check_item, check_spread
from bank.families.econ_numeric2.generate import SKILLS, generate

OUT = Path('bank/out/econ_numeric2.jsonl')


def test_contract_and_spread():
    items = generate(0)
    assert len(items) == 144
    assert {t['skill'] for item in items for t in item['tests']} == set(SKILLS)
    assert not check_spread(items)
    assert len({i['id'] for i in items}) == len(items)
    assert len({i['question_text'] for i in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert 2 <= len(item['solution'].splitlines()) <= 5
        assert 1 <= len(item['tests']) <= 2


def test_rerun_writes_identical_bytes():
    before = OUT.read_bytes()
    subprocess.run([sys.executable, '-m', 'bank.families.econ_numeric2.generate'], check=True)
    assert OUT.read_bytes() == before


def test_independent_keys_from_stems():
    items = json.loads('[' + ','.join(OUT.read_text(encoding='utf8').splitlines()) + ']')
    checked = 0
    for item in items:
        n = int(item['id'][-4:])
        q = item['question_text']
        if 1 <= n <= 9:
            a, b = map(int, re.search(r'P = (\d+) - (\d+)Q', q).groups())
            c, slope = re.search(r'MC_p = (\d+)(?: \+ (\d+)Q)?', q).groups()
            c, slope = int(c), int(slope or 0)
            e = int(re.search(r'MEC = (\d+)', q).group(1))
            market, social = F(a-c, b+slope), F(a-c-e, b+slope)
            if n == 1: key = market
            elif n in (2, 3): key = social
            elif n == 4: key = market-social
            elif n == 5: key = F(e)
            elif n == 6: key = e*social
            else: key = (market-social)*e/2
        elif 11 <= n <= 19:
            omega, alpha, beta = (F(v) for v in re.search(r'\\omega = ([\d.]+).*?\\alpha = ([\d.]+).*?\\beta = ([\d.]+)', q).groups())
            if n in (14, 15, 16): key = omega/(1-alpha-beta)
            else:
                shock = F(re.search(r'\\varepsilon_\{t-1\} = (\d+)', q).group(1))
                variance = F(re.search(r'(?:conditional variance was|\\sigma_\{t-1\}\^2 =) \$?(\d+)', q).group(1))
                key = omega + alpha*shock**2 + beta*variance
                if n >= 17: key = omega+(alpha+beta)*key
        elif 21 <= n <= 29:
            rows = [(int(a), int(b)) for a,b in re.findall(r'\| (-?\d+) \| (-?\d+) \|', q)]
            count = len(rows)
            sx, sy = sum(x for x,y in rows), sum(y for x,y in rows)
            slope = F(count*sum(x*y for x,y in rows)-sx*sy, count*sum(x*x for x,y in rows)-sx*sx)
            intercept = F(sy, count)-slope*F(sx,count)
            if n in (21,22): key = slope
            elif n in (23,26): key = intercept
            elif n in (24,25): key = intercept+slope*int(re.search(r'at \$x = (\d+)',q).group(1))
            else:
                x,y = map(int,re.search(r'\(x, y\) = \((\d+), (-?\d+)\)',q).groups())
                key = y-intercept-slope*x
        else: continue
        stored = item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])]
        assert F(stored) == key, item['id']
        checked += 1
    assert checked == 27
