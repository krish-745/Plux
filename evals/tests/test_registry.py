from dataclasses import replace
import json
import sys

import pytest

from evals import __main__, registry


def _gate(result, *, name="planted", required=True):
    def run():
        if isinstance(result, Exception):
            raise result
        return result

    return registry.Gate(name, run, required, "code", (), "code")


def _bundle(out):
    pointer = json.loads((out / "latest.json").read_text(encoding="utf-8"))
    return json.loads((out / pointer["bundle"]).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("result", "remaining_status"),
    [
        ({"status": "NOT_IMPLEMENTED"}, "NOT_IMPLEMENTED"),
        ({"status": "FAIL"}, "FAIL"),
        ({"status": "NOT_BUILT"}, "NOT_BUILT"),
        ({"status": "SKIP"}, "SKIPPED"),
        ({"status": "SKIPPED"}, "SKIPPED"),
        ({"status": "LIVE_ONLY"}, "NOT_BUILT"),
        ({"status": "NO_CASES"}, "MISSING_LABELS"),
        ({"status": "PASS", "numerator": 1}, "MISSING_LABELS"),
        ({"status": "PASS", "denominator": 1}, "MISSING_LABELS"),
        ({"status": "PASS", "numerator": 0, "denominator": 0}, "MISSING_LABELS"),
        (RuntimeError("untrusted data in exception"), "FAIL"),
    ],
)
def test_required_non_green_still_writes_bundle(monkeypatch, tmp_path, result, remaining_status):
    monkeypatch.setattr(registry, "REGISTRY", {"planted": _gate(result)})
    monkeypatch.setattr(sys, "argv", ["evals", "lab", "--suite", "planted", "--out", str(tmp_path)])
    with pytest.raises(SystemExit) as error:
        __main__.main()
    actual = _bundle(tmp_path)
    assert error.value.code == actual["exit_code"] == 1
    assert actual["gates"][0]["status"] == remaining_status
    assert "untrusted data in exception" not in str(actual)


def test_all_required_pass(monkeypatch, tmp_path):
    good = _gate({"status": "PASS", "numerator": 1, "denominator": 1}, name="good")
    optional = _gate({"status": "SKIP"}, name="optional", required=False)
    monkeypatch.setattr(registry, "REGISTRY", {"good": good, "optional": optional})
    assert registry.run(command="lab", selected=None, out=tmp_path) == 0
    rows = _bundle(tmp_path)["gates"]
    assert registry.aggregate(rows)
    assert rows[1]["status"] == "SKIPPED"


def test_blocking_mechanism_exit(monkeypatch, tmp_path):
    gate = _gate({"status": "FAIL", "verdict": "BLOCKED"}, name="mechanisms")
    monkeypatch.setattr(registry, "REGISTRY", {gate.id: gate})
    assert registry.run(command="mechanisms", selected=None, out=tmp_path) == 2
    assert _bundle(tmp_path)["status"] == "BLOCKED"


def test_metamorphic_lever_overrides_parent_pass():
    gate = _gate({}, name="metamorphic")
    rows = registry._with_children(gate, {
        "status": "PASS",
        "levers": {"lever": {
            "status": "PASS", "lever": "Example", "passed": 1, "applicable": 1,
            "not_implemented": 1, "skipped": 0,
        }},
    }, {})
    assert [row["status"] for row in rows] == ["NOT_IMPLEMENTED", "NOT_IMPLEMENTED"]
    assert [row["raw_status"] for row in rows] == ["PASS", "PASS"]


def test_missing_environment_dependency_is_optional(monkeypatch, tmp_path):
    good = _gate({"status": "PASS", "numerator": 1, "denominator": 1}, name="good")
    missing = _gate(ModuleNotFoundError(name="unavailable_dependency"), required=False)
    monkeypatch.setattr(registry, "REGISTRY", {good.id: good, missing.id: missing})
    assert registry.run(command="lab", selected=None, out=tmp_path) == 0
    row = _bundle(tmp_path)["gates"][1]
    assert row["status"] == "SKIPPED"
    assert row["required"] is False


def test_both_commands_use_shared_runner(monkeypatch, tmp_path):
    calls = []

    def run(**kwargs):
        calls.append(kwargs)
        return 0

    monkeypatch.setattr(registry, "run", run)
    for command in ("lab", "mechanisms"):
        monkeypatch.setattr(sys, "argv", ["evals", command, "--out", str(tmp_path)])
        with pytest.raises(SystemExit) as error:
            __main__.main()
        assert error.value.code == 0
    assert calls == [
        {"command": "lab", "selected": None, "out": tmp_path},
        {"command": "mechanisms", "selected": None, "out": tmp_path},
    ]


def test_required_gate_with_missing_dependency_is_red(monkeypatch, tmp_path):
    good = _gate({"status": "PASS", "numerator": 1, "denominator": 1}, name="good")
    missing = _gate(ModuleNotFoundError(name="unavailable_dependency"))
    monkeypatch.setattr(registry, "REGISTRY", {good.id: good, missing.id: missing})
    assert registry.run(command="lab", selected=None, out=tmp_path) == 1
    assert _bundle(tmp_path)["gates"][1]["required"] is True


def test_planted_not_implemented_turns_the_command_red(monkeypatch, tmp_path):
    good = _gate({"status": "PASS", "numerator": 1, "denominator": 1}, name="good")
    planted = _gate({"status": "NOT_IMPLEMENTED", "numerator": 0, "denominator": 1})
    monkeypatch.setattr(registry, "REGISTRY", {good.id: good, planted.id: planted})
    assert registry.run(command="lab", selected=None, out=tmp_path) == 1
    assert (tmp_path / "latest.json").exists() or list(tmp_path.rglob("bundle.json"))
    assert registry.aggregate(_bundle(tmp_path)["gates"]) is False


def test_real_metamorphic_not_implemented_lever_turns_lab_red(monkeypatch, tmp_path):
    real = registry.REGISTRY["metamorphic"]
    fake = {"status": "PASS", "levers": {"lever": {
        "status": "PASS", "lever": "Example", "passed": 1, "applicable": 1, "not_implemented": 1, "skipped": 0}}}
    monkeypatch.setitem(registry.REGISTRY, "metamorphic", replace(real, run=lambda: fake))
    assert registry.run(command="lab", selected=["metamorphic"], out=tmp_path) == 1
