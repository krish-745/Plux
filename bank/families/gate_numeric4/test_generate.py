import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from bank.common import check_item, check_spread
from bank.families.gate_numeric4.generate import FAMILY, PAIRS, generate, write_items


def test_contract_and_spread():
    items = generate(0)
    assert len(items) == 48
    assert len(PAIRS) == 8 and len({s for pair in PAIRS for s in pair}) == 16
    assert not check_spread(items)
    assert all(not check_item(i) for i in items)
    assert len({i['question_text'] for i in items}) == len(items)
    assert all(2 <= len(i['solution'].splitlines()) <= 5 for i in items)


def test_rerun_writes_identical_bytes():
    path = Path('bank/out/gate_numeric4.jsonl')
    before = path.read_bytes()
    assert write_items(FAMILY, generate(0)).read_bytes() == before


def test_c_programs_independently_compiled_and_run():
    # Execute all 26 C programs with a conforming C compiler, independently of
    # the Python arithmetic used to generate their keys.
    with TemporaryDirectory(dir='bank/families/gate_numeric4') as tmp:
        src = Path(tmp) / 'check.c'
        exe = Path(tmp) / 'check.exe'
        items = generate(0)[:24] + generate(0)[34:36]
        assert len(items) >= 20
        for item in items:
            code = re.search(r'```c\n(.*?)\n```', item['question_text'], re.S).group(1)
            src.write_text(code, encoding='utf-8')
            subprocess.run(['gcc', '-std=c11', '-pedantic-errors', str(src), '-o', str(exe)], check=True, capture_output=True)
            actual = subprocess.check_output([str(exe)], text=True)
            expected = item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])]
            assert int(actual) == int(expected), item['id']
