import json
from collections import Counter
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.design_mcq.gen import ITEMS, generate, contrast, contrast_subset_label


def encoded(items):
    return ''.join(
        json.dumps(x, ensure_ascii=False, sort_keys=True) + '\n'
        for x in sorted(items, key=lambda x: x['id'])
    ).encode('utf-8')


def independent_ratio(a, b):
    def lum(h):
        values = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
        return sum(weight * (v / 12.92 if v <= 0.04045 else pow((v + 0.055) / 1.055, 2.4))
                   for weight, v in zip((0.2126, 0.7152, 0.0722), values))
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def test_items_and_sources():
    rows = generate(0)
    assert len(rows) == len(ITEMS) == 209
    assert len({r['question_text'] for r in rows}) == len(rows)
    for row in rows:
        assert not check_item(row), (row['id'], check_item(row))
        source = row['source']
        assert all(source[k] for k in ('title', 'url', 'licence', 'anchor', 'attribution'))
        assert isinstance(source['quote'], bool)


def test_numeric_keys_independently():
    for spec, row in zip(ITEMS, generate(0)):
        if 'numeric' not in spec:
            continue
        selected = row['options']['ABCD'.index(row['answer'])]
        kind = spec['numeric'][0]
        if kind == 'contrast':
            _, a, b = spec['numeric']
            ratio = independent_ratio(a, b)
            assert abs(contrast(a, b) - ratio) < 1e-12
            expected = ratio >= 4.5
            assert selected.startswith('Yes:' if expected else 'No:')
        elif kind == 'contrast_multi':
            pairs = spec['numeric'][1]
            failing = []
            for label, fg, bg, thresh in pairs:
                ratio = independent_ratio(fg, bg)
                assert abs(contrast(fg, bg) - ratio) < 1e-12
                if ratio < thresh:
                    failing.append(label)
            assert selected == contrast_subset_label(failing, len(pairs))
        else:
            _, a, b = spec['numeric']
            expected = a >= 24 and b >= 24
            assert selected.startswith('Yes:' if expected else 'No:')


def test_spread_for_skills_with_six_or_more_items():
    rows = generate(0)
    counts = Counter(t['skill'] for row in rows for t in row['tests'])
    popular = {skill for skill, total in counts.items() if total >= 6}
    assert len(popular) >= 12
    errors = [err for err in check_spread(rows) if err.split(':')[0] in popular]
    assert errors == [], errors


def test_difficulty_distribution():
    rows = generate(0)
    counts = Counter(row['difficulty_raw'] for row in rows)
    for lo, hi in ((4, 7), (8, 11), (12, 16)):
        in_band = {raw: c for raw, c in counts.items() if lo <= raw <= hi}
        assert len(in_band) >= 3, f'Band {lo}-{hi}: {in_band}'
    assert max(counts.values()) <= 0.4 * len(rows), counts


def test_seed_is_deterministic_and_matches_written_bytes():
    encode = lambda: json.dumps(generate(42), ensure_ascii=False, sort_keys=True).encode('utf-8')
    assert encode() == encode()
    out_path = Path(__file__).parents[2] / 'out' / 'design_mcq.jsonl'
    assert encoded(generate(0)) == out_path.read_bytes()

