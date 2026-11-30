import json
from fractions import Fraction
from pathlib import Path

from bank.common import check_item
from bank.families.proof_problems.gen import TOPICS, generate, problem


def test_items_and_independent_checks():
    items = generate(0)
    assert len(items) == 30
    assert len({item['question_text'] for item in items}) == 30
    assert len({item['difficulty_raw'] for item in items}) >= 3
    for i, item in enumerate(items):
        stem, value, check, solution, rubric, _, _ = problem(TOPICS[i // 5], i % 5)
        assert value == check == Fraction(item['answer'])
        assert item['question_text'] == stem and item['solution'] == solution
        assert 3 <= len(item['rubric']) <= 5
        assert sum(step['marks'] for step in item['rubric']) == 10
        assert not check_item(item)


def test_deterministic_published_output():
    lines = lambda rows: ''.join(json.dumps(i, ensure_ascii=False, sort_keys=True) + '\n' for i in sorted(rows, key=lambda x: x['id'])).encode()
    assert lines(generate(0)) == lines(generate(0))
    assert lines(generate(0)) == Path('bank/out/proof_problems.jsonl').read_bytes()


def test_known_answers():
    assert problem('records', 0)[1] == Fraction(25, 12)
    assert problem('ballot', 0)[1] == 14
    assert problem('derangements', 0)[1] == 9
    assert problem('ruin', 0)[1] == Fraction(1, 2)
