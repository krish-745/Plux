from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parents[1]
if str(EXP_DIR) not in sys.path:
    sys.path.insert(0, str(EXP_DIR))

import verify_code as vc


def _ref(**overrides):
    ref = {
        "url": "https://example.test/exam/questions/1",
        "source": "public source",
        "licence": "open",
        "licence_class": "open",
        "attribution": "public source",
        "relation": "inspired_by",
        "qno": 1,
    }
    ref.update(overrides)
    return ref


def test_citation_is_unverified_without_quote_and_date():
    status, flags = vc.reference_citation_status(_ref())
    assert status == "unverified"
    assert flags == []


def test_citation_requires_both_verified_quote_and_verified_on():
    assert vc.reference_citation_status(_ref(verified_quote=True))[0] == "unverified"
    assert vc.reference_citation_status(_ref(verified_on="2026-12-04"))[0] == "unverified"
    assert vc.reference_citation_status(_ref(verified_quote=True, verified_on="2026-12-04"))[0] == "verified"


def test_exam_homepage_is_flagged_weak_without_blocking_reference_check():
    ref = _ref(url="https://example.test/", verified_quote=True, verified_on="2026-12-04")
    status, flags = vc.reference_citation_status(ref)
    assert status == "verified"
    assert flags == ["weak"]
    assert "weak_reference" not in vc.check_reference(ref)


def test_cli_report_counts_unverified_and_weak(tmp_path: Path):
    item = {
        "type": "numeric", "stem": "Compute two plus two.", "options": [],
        "key": {"value": 4, "unit": "units"}, "solution_steps": ["2 + 2 = 4"],
        "source_spans": [], "bloom": "apply", "target_band": "easy",
        "check_expr": "2 + 2", "reference": _ref(url="https://example.test/"),
    }
    src = tmp_path / "items.json"
    src.write_text(json.dumps([item]), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(Path(vc.__file__)), "--input", str(src)],
        check=True, capture_output=True, text=True,
    )
    report = json.loads(proc.stdout)
    assert report["citation"] == {"unverified": 1, "weak": 1}
