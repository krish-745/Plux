import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sample
from stats import kappa, wilson


def test_sample_is_deterministic_and_valid(tmp_path, monkeypatch):
    monkeypatch.setattr(sample, 'HERE', tmp_path)
    sample.build()
    before = (sample.HERE / 'sheet.csv').read_bytes()
    sample.build()
    assert (sample.HERE / 'sheet.csv').read_bytes() == before
    assert b'\r\n' not in before
    groups = sample.populations()
    sizes = sample.allocate(groups)
    with (sample.HERE / 'sheet.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    assert sum(r['kind'] in ('course_skill', 'goal_skill') for r in rows) == 150
    candidates = [r for r in rows if r['kind'] == 'journey_skill_candidate']
    assert len({r['dst_id'] for r in candidates}) == len(candidates) == 37
    assert all(r['src_id'] and r['dst_name'] and not r['label'] and not r['label_b'] for r in candidates)
    for key, population in groups.items():
        chosen = [r for r in rows if r['stratum'] == key]
        assert len(chosen) == sizes[key] >= min(3, len(population))
        candidates = {(r['src_id'], r['dst_id'], str(r['weight']), r['context']) for r in population}
        assert all((r['src_id'], r['dst_id'], r['weight'], r['context']) in candidates for r in chosen)


def test_wilson_and_kappa():
    assert wilson(0, 10) == pytest.approx((0, .27754), abs=1e-4)
    assert wilson(5, 10) == pytest.approx((.23659, .76341), abs=1e-4)
    assert wilson(10, 10) == pytest.approx((.72246, 1), abs=1e-4)
    assert kappa([('a', 'a'), ('b', 'b')]) == 1
    assert kappa([('a', 'a'), ('a', 'b'), ('b', 'a'), ('b', 'b')]) == 0
    assert kappa([]) is None


def test_unlabelled_report(tmp_path, monkeypatch):
    import shutil
    for name in ('report.py', 'stats.py'):
        shutil.copy(sample.HERE / name, tmp_path / name)
    monkeypatch.setattr(sample, 'HERE', tmp_path)
    sample.build()
    result = subprocess.run([sys.executable, str(tmp_path / 'report.py')], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert 'unavailable' in result.stdout
    assert '37 journey cards are listed for review' in result.stdout
