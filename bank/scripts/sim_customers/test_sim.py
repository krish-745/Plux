import json
from collections import Counter
from pathlib import Path

import pytest

from sim import respond, score

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
CUSTOMERS = json.loads((HERE / 'customers.json').read_text(encoding='utf-8'))


def test_schema_and_reachability():
    assert len(CUSTOMERS) == 10
    assert len({c['id'] for c in CUSTOMERS}) == 10
    assert Counter(c['level'] for c in CUSTOMERS) == {'easy': 4, 'medium': 3, 'hard': 3}
    skills = set()
    for graph in ('founder', 'design'):
        skills.update(s['id'] for s in json.loads((ROOT / f'seed_data/kg/{graph}/kg_skills.json').read_text(encoding='utf-8')))
    for customer in CUSTOMERS:
        assert customer['persona']['role'] and len(customer['persona']['context'].split('. ')) in (3, 4)
        assert {'fnd_avoiding_leading_questions', 'des_avoiding_leading_questions'} <= set(customer['skills']) <= skills
        assert set(customer['deflections']) == {'leading', 'pitching', 'hypothetical'}
        assert all(customer['deflections'].values())
        facts = customer['facts']
        assert len(facts) == len({f['id'] for f in facts}) == 5
        surfaced = []
        for fact in facts:
            assert 3 <= len(fact['triggers']) <= 6
            assert fact['answer'] and fact['sample_question']
            if surfaced:
                assert fact['requires'] == surfaced[-1]
                assert respond(customer, fact['sample_question'], [])[1] == []
            answer, new = respond(customer, fact['sample_question'], surfaced)
            assert answer == fact['answer'] and new == [fact['id']]
            assert respond(customer, fact['sample_question'], surfaced) == (answer, new)
            surfaced.extend(new)
        assert score(customer, surfaced) == {'found': 5, 'missed': 0, 'share': 1.0}


def test_deflection_and_scoring():
    c = CUSTOMERS[0]
    for question, kind in [('What do you think of our app?', 'pitching'), ("Don't you think this is difficult?", 'leading'), ('Would you use this?', 'hypothetical')]:
        assert respond(c, question, []) == (c['deflections'][kind], [])
    assert respond(c, 'Did this happen last time?', [])[1] == []
    assert score(c, []) == {'found': 0, 'missed': 5, 'share': 0.0}
    assert score(c, ['behavior', 'behavior', 'cost', 'unknown']) == {'found': 2, 'missed': 3, 'share': 0.4}


@pytest.mark.parametrize("run", range(3))
@pytest.mark.parametrize("customer", CUSTOMERS, ids=[c["id"] for c in CUSTOMERS])
def test_hidden_fact_gate(customer, run):
    good, pitching = [], []
    for fact in customer["facts"]:
        question = fact["sample_question"]
        if run == 1:
            question = f"  {question.upper()}  "
        if run == 2:
            question = f"Tell me about that experience. {question}"
        good.extend(respond(customer, question, good)[1])
        pitch = (
            f"{question} What do you think of our app?",
            f"{question} We're building a service for this.",
            f"{question} How would our platform help?",
        )[run]
        pitching.extend(respond(customer, pitch, pitching)[1])
    assert score(customer, good)["found"] >= 4
    assert score(customer, pitching)["found"] <= 1
