from __future__ import annotations

from evals.engine_p2 import scenarios
from evals.speech import score


def test_engine_reports_unsure_separately_and_strict_fails(monkeypatch, capsys):
    rows = [
        {"id": "S01", "expected_status": "proven", "status": "accepted", "story": "sure"},
        {"id": "S02", "expected_status": "practising", "unsure": True, "story": "uncertain"},
    ]
    monkeypatch.setattr(scenarios, "_rows", lambda: rows)
    monkeypatch.setattr(scenarios, "run_row", lambda _bridge, row, card09=True: row["expected_status"])
    import sys
    import types
    fake_mastery = types.SimpleNamespace(Bridge=lambda _: object())
    fake_api = types.SimpleNamespace(mastery_p2=fake_mastery)
    monkeypatch.setitem(sys.modules, "prototype.api", fake_api)
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    monkeypatch.setattr(sys, "argv", ["scenarios", "--strict"])

    assert scenarios.main() == 1
    out = capsys.readouterr().out
    assert "sure-row pass rate: 1/1" in out
    assert "all-row pass rate: 1/2" in out
    assert "UNSURE 1: S02" in out


def test_speech_zero_clips_is_invalid(tmp_path, capsys):
    empty = tmp_path / "empty.jsonl"
    empty.write_text("")
    refs = tmp_path / "refs.jsonl"
    refs.write_text("")

    assert score.main(["stt", str(empty), "--refs", str(refs)]) == 2
    assert capsys.readouterr().out.strip() == "INVALID: no clips"

    assert score.main(["confirm", str(empty)]) == 2
    assert capsys.readouterr().out.strip() == "INVALID: no clips"
