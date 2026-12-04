import json
import subprocess
import sys
from fractions import Fraction as F
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.founder_numeric.generate import generate

SKILLS = {
    'fnd_pre_post_money_valuation', 'fnd_cap_tables', 'fnd_term_sheets_dilution',
    'fnd_term_sheets_safes', 'fnd_convertible_notes', 'fnd_term_sheets_vesting',
    'fnd_top_down_sizing', 'fnd_sanity_checking_an_estimate', 'fnd_referral_loops',
    'fnd_van_westendorp_survey', 'fnd_pricing_models_freemium_subscription_usage',
    'fnd_fake_door_tests', 'fnd_north_star_metric', 'fnd_vanity_vs_actionable_metrics',
}


def answer(item):
    return item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])]


def test_every_item_and_skill_spread():
    items = generate()
    assert all(not check_item(item) for item in items)
    assert not check_spread(items)
    assert {test['skill'] for item in items for test in item['tests']} == SKILLS
    assert all(2 <= len(item['solution'].splitlines()) <= 5 for item in items)
    assert len({item['question_text'] for item in items}) == len(items)
    assert {item['format'] for item in items} == {'numeric', 'mcq'}


def test_independent_resolutions():
    # Calculate from the quantities stated in the stems, without generator helpers.
    expected = []
    for variant in (1, 2):
        a = 2 * variant
        principal = 100 * a
        population = 1000 * a
        price = 10 * a
        grant = 4800 * a
        expected.extend([
            4*a+a, F(a, 4*a+a)*100, F(2*a, F(1,5)) / (4*a) - F(2*a, 4*a),
            F(80, 125)*100, F(80, 150)*100, F(80, 200)*100,
            F(principal, 2), F(principal * 110, 100 * 2),
            F(principal * 110, 100 * 2) / (principal + F(principal * 110, 100 * 2) + F(principal, 2)) * 100,
            0, F(grant * 18, 48), F(grant * 42, 48),
            population * 100, population * 100 * F(40,100), population * 100 * F(40,100) * F(10,100),
            F(4*variant * 25, 100*variant), 100*a * (F(4,4) ** 2),
            100*a * (1 + F(3,2) + F(9,4)),
            price, 3*price-price, 2*price-price,
            100*a*F(10,100)*20, 10*a*20+5*a*40, 10*a*(20+(30-10)*2),
            F(100*a,1000*a)*100, F(150*a,1000*a)*100, F(200*a,1000*a)*100-15,
            'Weekly users completing a project', 'Weekly users completing a project', 'Weekly users completing a project',
        ])
    for variant in (1, 2):
        principal = 200 * variant
        expected.extend([F(principal, 2), F(principal, 2), F(100, 4)])
    expected += ['Population', 'Social impressions'] * 6
    expected += ['Population', 'No: k = 0.6, below 1', 'Social impressions']
    actual = [answer(item) for item in generate()]
    assert len(actual) == len(expected) >= 20
    for item_answer, independent in zip(actual, expected):
        if isinstance(independent, str):
            assert item_answer == independent
        else:
            assert F(item_answer) == independent


def test_rerun_writes_identical_bytes():
    path = Path('bank/out/founder_numeric.jsonl')
    before = path.read_bytes()
    subprocess.run([sys.executable, '-m', 'bank.families.founder_numeric.generate'], check=True)
    assert path.read_bytes() == before
    assert [json.loads(line) for line in before.splitlines()] == generate()
