"""Tests for bank/families/design_cases/gen.py."""
import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import check_item, check_spread, band
from bank.families.design_cases.gen import (
    generate,
    contrast_ratio,
    on_8px_grid,
    luminance,
    type_scale_ratio,
)


def encoded(items):
    return ''.join(
        json.dumps(x, ensure_ascii=False, sort_keys=True) + '\n'
        for x in sorted(items, key=lambda x: x['id'])
    ).encode('utf-8')


def test_all_items_pass_check_item():
    items = generate(0)
    for item in items:
        errors = check_item(item)
        assert errors == [], f"{item['id']}: {errors}"


def test_source_complete():
    items = generate(0)
    for item in items:
        s = item['source']
        assert s.get('anchor'), f"{item['id']} has empty anchor"
        assert s.get('title'), f"{item['id']} has empty title"
        assert s.get('url'), f"{item['id']} has empty url"


def test_computed_keys_match_second_implementation():
    """For anchor+code items, verify contrast ratio and grid checks independently."""
    items = generate(0)

    def _lum2(h):
        h = h.lstrip('#')
        vals = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
        lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    def _cr2(fg, bg):
        l1, l2 = _lum2(fg), _lum2(bg)
        return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)

    for item in items:
        if item['checked_by'] != 'anchor+code':
            continue
        hexes = re.findall(r'#[0-9A-Fa-f]{6}', item['question_text'])
        if len(hexes) >= 2:
            cr_gen = contrast_ratio(hexes[0], hexes[1])
            cr_ref = _cr2(hexes[0], hexes[1])
            assert abs(cr_gen - cr_ref) < 1e-9, (
                f"{item['id']}: contrast mismatch gen={cr_gen} ref={cr_ref}"
            )
        # Spacing grid check — verify on_8px_grid agrees with direct modulo
        spacings = re.findall(r'(\d+)\s*px', item['question_text'])
        for sp in spacings:
            px = int(sp)
            assert on_8px_grid(px) == (px % 8 == 0), (
                f"{item['id']}: on_8px_grid({px}) mismatch"
            )
        # Type-scale ratio check — verify type_scale_ratio agrees with Fraction
        pairs = re.findall(r'(\d+)\s*/\s*(\d+)', item['question_text'] + ' ' + item['options'][0])
        for num_s, den_s in pairs:
            num, den = int(num_s), int(den_s)
            if den > 0 and num > den:
                assert abs(type_scale_ratio(num, den) - float(Fraction(num, den))) < 1e-12, (
                    f"{item['id']}: type_scale_ratio({num}, {den}) mismatch"
                )


def test_byte_identical_rerun():
    assert encoded(generate(0)) == encoded(generate(0))


def test_spread():
    items = generate(0)
    errors = check_spread(items)
    assert errors == [], f"Spread failures: {errors}"


def test_difficulty_distribution():
    items = generate(0)
    counts = Counter(x['difficulty_raw'] for x in items)
    n = len(items)
    for lo, hi in ((4, 7), (8, 11), (12, 16)):
        in_band = {raw: c for raw, c in counts.items() if lo <= raw <= hi}
        assert len(in_band) >= 3, (
            f"Band {lo}-{hi} needs 3+ distinct raw values, got {in_band}"
        )
    assert max(counts.values()) <= 0.4 * n, f"One raw value over 40%: {counts}"


def test_keys_balanced_and_skill_bounds():
    items = generate(0)
    keys = Counter(x['answer'] for x in items)
    assert set(keys) == {'A', 'B', 'C', 'D'}
    assert max(keys.values()) - min(keys.values()) <= 1
    for item in items:
        assert 1 <= len(item['tests']) <= 3, f"{item['id']}: skill count out of range"


def test_seed_and_written_bytes():
    items = generate(0)
    out_path = Path(__file__).parents[2] / 'out' / 'design_cases.jsonl'
    assert encoded(items) == out_path.read_bytes()
