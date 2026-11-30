import json
from bank.common import check_item
from bank.families.design_mcq.gen import ITEMS, generate, contrast


def independent_ratio(a, b):
    def lum(h):
        values = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
        return sum(weight * (v / 12.92 if v <= 0.04045 else pow((v + 0.055) / 1.055, 2.4))
                   for weight, v in zip((0.2126, 0.7152, 0.0722), values))
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def test_items_and_sources():
    rows = generate(0)
    assert len(rows) == 106
    assert len({r['question_text'] for r in rows}) == 106
    for row in rows:
        assert not check_item(row), (row['id'], check_item(row))
        source = row['source']
        assert all(source[k] for k in ('title', 'url', 'licence', 'anchor', 'attribution'))
        assert isinstance(source['quote'], bool)


def test_numeric_keys_independently():
    for spec, row in zip(ITEMS, generate(0)):
        if 'numeric' not in spec:
            continue
        kind, a, b = spec['numeric']
        if kind == 'contrast':
            ratio = independent_ratio(a, b)
            assert abs(contrast(a, b) - ratio) < 1e-12
            expected = ratio >= 4.5
        else:
            expected = a >= 24 and b >= 24
        assert row['options']['ABCD'.index(row['answer'])].startswith('Yes:' if expected else 'No:')


def test_seed_is_deterministic():
    encode = lambda: json.dumps(generate(42), ensure_ascii=False, sort_keys=True).encode('utf-8')
    assert encode() == encode()
