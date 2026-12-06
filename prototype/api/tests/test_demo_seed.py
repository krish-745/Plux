"""The walk-through students (N01, C011, S037) as seeded: transcripts that add up, nothing dated after the demo date,
and C011 in the odd semester in October. Reads the seed files only (no database)."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3] / "evals" / "students"
FILES = {"N01": ROOT / "named" / "N01.yaml", "C011": ROOT / "cohort150" / "profiles" / "C011.yaml",
         "S037": ROOT / "profiles" / "S037.yaml"}


def _profile(sid):
    return yaml.safe_load(FILES[sid].read_text(encoding="utf-8"))


def _compose_demo_date() -> str:
    from prototype.api.tests.test_demo_date import _compose_default

    return _compose_default().isoformat()  # FUNDA_DEMO_DATE as shipped


def _dates(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "as_of":
                yield v
            else:
                yield from _dates(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _dates(v)


def _spi(rows):
    return sum(r["grade_point"] * r["credits"] for r in rows) / sum(r["credits"] for r in rows)


def test_weighted_mean_of_the_transcript_matches_the_cgpa():
    for sid in FILES:
        p = _profile(sid)
        graded = [r for r in p["courses_completed"] if r.get("grade_point") is not None]
        assert abs(_spi(graded) - p["cgpa"]["value"]) <= 0.05, sid
        # every past semester has its graded rows
        assert {r["semester"] for r in graded} == set(range(1, p["semester"])), sid


def test_semesters_on_the_record_move_by_half_a_point_at_most():
    p = _profile("C011")
    graded = [r for r in p["courses_completed"] if r.get("grade_point") is not None]
    spis = [_spi([r for r in graded if r["semester"] == s]) for s in range(1, p["semester"])]
    assert all(abs(b - a) <= 0.5 for a, b in zip(spis[1:], spis[2:])), spis


def test_c011_is_in_semester_five_in_october():
    p = _profile("C011")
    assert (p["year"], p["semester"]) == (3, 5)
    assert p["courses_outside_kb"] == 0


def test_no_seeded_evidence_is_dated_after_the_demo_date():
    demo = _compose_demo_date()
    for sid in FILES:
        late = [d for d in _dates(_profile(sid)) if d and str(d) > demo]
        assert not late, (sid, late)


def test_demo_diagnostics_are_onboarding_diagnostics():
    for sid in ("N01", "S037"):
        diag = _profile(sid)["diagnostic"]
        assert len(diag) == 3, sid
        assert all(set(d) == {"card", "score_pct", "source", "strength", "as_of"} for d in diag), sid
