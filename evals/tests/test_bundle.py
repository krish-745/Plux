import json
from pathlib import Path

import pytest

from evals import bundle, registry
from evals.baseline import freeze


def test_manifest_and_seal(monkeypatch, tmp_path):
    read_text, read_bytes = Path.read_text, Path.read_bytes
    seal = bundle.SEAL.read_text(encoding="utf-8").strip()

    def check(path):
        assert not bundle.SEALED_PARTS.intersection(part.lower() for part in path.parts)

    def guarded_text(path, *args, **kwargs):
        check(path)
        return read_text(path, *args, **kwargs)

    def guarded_bytes(path, *args, **kwargs):
        check(path)
        return read_bytes(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", guarded_text)
    monkeypatch.setattr(Path, "read_bytes", guarded_bytes)
    monkeypatch.setattr(bundle, "_git", lambda *args: "1234567890" if args[0] == "rev-parse" else "ba5e")
    parent = registry.Gate("mechanisms", lambda: {
        "status": "PASS",
        "rows": [{"row": "example", "status": "PASS", "pass^3": 1.0, "cases": 2,
                  "transcript": "should never be bundled"}],
    }, True, "scripted", ("evals/metamorphic/relations.yaml",), "code")
    child = registry.Gate("mechanisms/example", parent.run, True, "scripted", (), "code", parent=parent.id)
    monkeypatch.setattr(registry, "REGISTRY", {gate.id: gate for gate in (parent, child)})
    assert registry.run(command="mechanisms", selected=None, out=tmp_path) == 0
    pointer = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    run_dir = tmp_path / pointer["path"]
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert pointer["run_id"] == run_dir.name == manifest["run_id"]
    assert manifest["base_sha"] == "1234567890"
    assert manifest["merge_base"] == "ba5e"
    assert manifest["suite_ids"] == ["mechanisms", "mechanisms/example"]
    assert len(manifest["fixture_hashes"]["mechanisms"][0]["sha256"]) == 64
    assert manifest["call_types"]["mechanisms"] == "scripted"
    assert manifest["models"]["mechanisms"] == "fake"
    assert manifest["total_cost"] == 0.0
    assert manifest["numerator"] == manifest["denominator"] == 2
    assert manifest["python_version"]
    assert manifest["fake_mode"] is True
    assert manifest["held_out"] == {"sha256": seal, "opened": False}
    result = (tmp_path / pointer["bundle"]).read_text(encoding="utf-8")
    assert "should never be bundled" not in result
    assert "Aggregate **PASS**" in (run_dir / "scorecard.md").read_text(encoding="utf-8")
    assert set(json.loads(result)["columns"]) == {"ours", "plain_model", "no_model", "rule_aware"}


def test_fixture_guard_and_frozen_input(monkeypatch):
    with pytest.raises(ValueError, match="sealed fixture"):
        bundle.fixture_hashes(("evals/students/hidden/*.yaml",))
    assert freeze.main(["--check"]) == 0
    frozen = freeze.snapshot()
    monkeypatch.setattr(freeze, "snapshot", lambda: {**frozen, freeze.CASES: "changed"})
    assert freeze.main(["--check"]) == 1


def test_named_profile_file_names_are_redacted(monkeypatch, tmp_path):
    from evals import bundle

    d = tmp_path / "evals" / "students" / "named"
    d.mkdir(parents=True)
    (d / "someone.yaml").write_text("x: 1", encoding="utf-8")
    monkeypatch.setattr(bundle, "ROOT", tmp_path)
    out = bundle.fixture_hashes(("evals/students/named/*.yaml",))
    assert "someone" not in str(out) and out[0]["sha256"]
