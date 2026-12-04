"""Write the fake eval bundle and publish its location after all files exist."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evals/out/bundle"
SEAL = ROOT / "evals/students/HELDOUT.sha256"
SEALED_PARTS = {"hidden", ".heldout", "heldout"}


def _fixture_path(path: Path) -> Path:
    resolved = path.resolve()
    for candidate in (path, resolved):
        relative = candidate.relative_to(ROOT)
        if SEALED_PARTS.intersection(part.lower() for part in relative.parts):
            raise ValueError("sealed fixture paths are forbidden")
    return resolved


def fixture_hashes(patterns: tuple[str, ...]) -> list[dict]:
    """Hash declared inputs only. A missing literal path is visible as a null hash."""
    hashes = {}
    for pattern in patterns:
        _fixture_path(ROOT / pattern)
        paths = sorted(ROOT.glob(pattern)) if "*" in pattern else [ROOT / pattern]
        for path in paths:
            resolved = _fixture_path(path)
            name = path.relative_to(ROOT).as_posix()
            hashes[name] = hashlib.sha256(resolved.read_bytes()).hexdigest() if resolved.is_file() else None
    out, n = [], 0
    for name, sha in sorted(hashes.items()):
        if "/named/" in name:  # named profiles: the hash stays, the file name (a person's handle) does not
            n += 1
            name = f"{name.rsplit('/named/', 1)[0]}/named/<redacted-{n}>"
        out.append({"path": name, "sha256": sha})
    return out


def _git(*args: str) -> str | None:
    try:
        process = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False)
    except OSError:
        return None
    return process.stdout.strip() if process.returncode == 0 else None


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _scorecard(result: dict) -> str:
    lines = [
        "# Eval scorecard",
        "",
        f"Aggregate **{result['status']}** (exit {result['exit_code']})",
        "",
        "| Gate | Status | Required | Passed / labelled |",
        "| --- | --- | --- | --- |",
    ]
    non_green = []
    for gate in result["gates"]:
        counts = "—" if gate["numerator"] is None else f"{gate['numerator']}/{gate['denominator']}"
        lines.append(f"| {gate['id']} | {gate['status']} | {'yes' if gate['required'] else 'no'} | {counts} |")
        if gate["status"] != "PASS":
            summary = " ".join(gate["summary"].splitlines())
            non_green.append(f"- {gate['id']}: {gate['status']}. {summary}")
    return "\n".join([*lines, "", "Not green:", "", *(non_green or ["- None"]), ""])


def write_bundle(result: dict, out: Path = OUT) -> Path:
    head = _git("rev-parse", "HEAD")
    merge_base = _git("merge-base", "HEAD", "origin/wbs/6.4-unified-backend") if head else None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run_id = f"{stamp}-{head[:8] if head else 'unknown'}"
    directory = out / run_id
    try:
        directory.mkdir(parents=True)
    except FileExistsError:
        run_id = f"{run_id}-{uuid4().hex[:8]}"
        directory = out / run_id
        directory.mkdir()

    gates = result["gates"]
    # A suite's counters roll up its rows. Sum only independent measurements.
    counters = [gate for gate in gates if not gate.get("summarizes") and gate["numerator"] is not None]
    manifest = {
        "run_id": run_id,
        "base_sha": head,
        "merge_base": merge_base,
        "suite_ids": [gate["id"] for gate in gates],
        "selected_suite_ids": result["selected_suite_ids"],
        "fixture_hashes": {gate["id"]: gate["fixtures"] for gate in gates},
        "baseline_fixture_hashes": result["baseline_fixture_hashes"],
        "call_types": {gate["id"]: gate["call_type"] for gate in gates},
        "models": {gate["id"]: gate["model"] for gate in gates},
        "total_cost": sum((gate["cost"] for gate in gates), 0.0),
        "numerator": sum(gate["numerator"] for gate in counters) if counters else None,
        "denominator": sum(gate["denominator"] for gate in counters) if counters else None,
        "python_version": platform.python_version(),
        "fake_mode": True,
        "held_out": {"sha256": SEAL.read_text(encoding="utf-8").strip(), "opened": False},
    }
    _write_json(directory / "bundle.json", {"run_id": run_id, **result})
    _write_json(directory / "manifest.json", manifest)
    (directory / "scorecard.md").write_text(_scorecard(result), encoding="utf-8")

    # Use a sibling temporary file so readers can never see a partial pointer.
    pointer = {"run_id": run_id, "path": run_id, "bundle": f"{run_id}/bundle.json"}
    with NamedTemporaryFile(dir=out, delete=False) as temporary:
        pending = Path(temporary.name)
    try:
        _write_json(pending, pointer)
        os.replace(pending, out / "latest.json")
    finally:
        pending.unlink(missing_ok=True)
    return directory
