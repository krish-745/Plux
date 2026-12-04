import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from evals import adobe, proof_quality
from prototype.api.config import get_p1_settings


@pytest.mark.parametrize("requested", [None, "d017", "d019"])
def test_adobe_selects_proof_preset(monkeypatch, capsys, requested):
    monkeypatch.delenv("P1_PRESET", raising=False)
    monkeypatch.chdir(Path.cwd())  # restore the caller's working directory
    expected = requested or get_p1_settings().preset
    monkeypatch.setattr(pytest, "main", lambda *args, **kwargs: 0)
    with monkeypatch.context() as env:
        env.setattr(adobe.os, "environ", adobe.os.environ.copy())
        adobe.main(["--json", *(["--preset", requested] if requested else [])])
        assert adobe.os.environ["P1_PRESET"] == expected
    assert json.loads(capsys.readouterr().out)["preset"] == expected


@pytest.mark.parametrize("requested", [None, "d017", "d019"])
def test_replay_selects_proof_preset(monkeypatch, requested):
    monkeypatch.delenv("P1_PRESET", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/funda_test_proof_preset")
    expected = requested or get_p1_settings().preset
    monkeypatch.setattr(proof_quality, "discover_dev_students", lambda: [])
    monkeypatch.setattr(proof_quality, "build_world", SimpleNamespace)

    def rows(*args, preset, **kwargs):
        assert proof_quality.os.environ["P1_PRESET"] == preset == expected
        return iter(())

    monkeypatch.setattr(proof_quality, "dev_rows", rows)
    with monkeypatch.context() as env:
        env.setattr(proof_quality.os, "environ", proof_quality.os.environ.copy())
        proof_quality.main(["--compare-repeat-weight", *(["--preset", requested] if requested else [])])


def test_replay_report_rejects_mixed_presets():
    with pytest.raises(ValueError, match="one proof preset"):
        proof_quality.summarize([{"weeks": 8, "preset": "confident"}, {"weeks": 8, "preset": "d017"}])
