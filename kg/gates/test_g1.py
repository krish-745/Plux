import json
from pathlib import Path

import g1_shape
from g1_shape import audit, check


def test_planted_faults_and_determinism(tmp_path, monkeypatch):
    folder = tmp_path / 'cs'
    folder.mkdir()
    questions, answers, expected = [], [], {}
    def add(item_id, fmt='mcq', text='Choose one.', options=None, answer='A', fault=None):
        questions.append({'id': item_id, 'kind': 'question', 'format': fmt, 'question_text': text, 'source': 'fixture', 'stem_id': None})
        answers.append({'question_id': item_id, 'options': options if options is not None else ['one', 'two', 'three', 'four'], 'answer': answer})
        if fault:
            expected[item_id] = fault
    for i in range(10):
        add(f'figure_{i}', text='Use the figure below.', fault='needs_figure')
        add(f'duplicate_{i}', options=['one', 'two', 'three', 'one'], fault='mcq_options')
        add(f'clean_{i}')
    for i in range(5):
        add(f'key_{i}', answer='A,B', fault='mcq_key')
        add(f'numeric_{i}', fmt='numeric', answer='unknown', fault='numeric_answer')
    for name, data in [('questions', questions), ('answers', answers), ('answer_grading', [])]:
        (folder / f'kg_{name}.json').write_text(json.dumps(data), encoding='utf-8')
    report = audit(tmp_path)
    assert report == audit(tmp_path)
    group = report['cs']['fixture']
    assert group['total'] == 40
    assert group['passing'] == 10
    assert group['failing'] == 30
    found = {item: rule for rule, data in group['rules'].items() for item in data['ids']}
    assert found == expected
    assert group['rules']['needs_figure']['count'] == 10
    monkeypatch.setattr(g1_shape, 'HERE', tmp_path)
    monkeypatch.setattr(g1_shape, 'audit', lambda _: report)
    g1_shape.main()
    outputs = [(tmp_path / name).read_bytes() for name in ('g1_report.json', 'G1_REPORT.md')]
    g1_shape.main()
    assert outputs == [(tmp_path / name).read_bytes() for name in ('g1_report.json', 'G1_REPORT.md')]


def test_shape_edge_cases():
    q = {'kind': 'question', 'format': 'msq', 'question_text': 'Choose.'}
    assert check(q, {'answer': '{A,C}'}) == []
    assert check(q, {'answer': '{A,A}'}) == ['msq_key']
    assert check(q, {'answer': '{A,E}'}) == ['msq_key']
    q.update(format='short', question_text='See table below.\n| A | B |\n|---|---|\n| 1 | 2 |')
    assert check(q, None) == []
    q['question_text'] = 'See part (a).'
    assert check(q, None) == ['needs_figure']
    assert check(q, None, {'question_text': 'A complete setup.'}) == []
    q['question_text'] = 'See figure. ![plot](plot.png)'
    assert check(q, None) == []
    q.update(format='numeric', question_text='Calculate.')
    assert check(q, {'answer': 'nan'}) == ['numeric_answer']
    assert check(q, {'answer': '1.25'}) == []
    assert check(q, {'answer': '3/2'}) == []
    assert check(q, {'answer': '1/0'}) == ['numeric_answer']
    assert 'schema' in check({'kind': 'question', 'format': None, 'question_text': ''}, None)


def test_answer_in_text():
    q = {'kind': 'question', 'format': 'mcq', 'question_text': 'Pick one. (a) 1 (b) 2 (c) 3 (d) 4\n\nAns: (b)'}
    a = {'options': ['1', '2', '3', '4'], 'answer': 'B'}
    assert check(q, a) == ['answer_in_text']
    assert check(dict(q, question_text='Pick one and justify your answer.'), a) == []
    assert check(dict(q, question_text='Pick one.\n- ✓ b) 2'), a) == ['answer_in_text']
