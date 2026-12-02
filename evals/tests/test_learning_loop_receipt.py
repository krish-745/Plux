"""A missing or empty release cannot produce a green receipt."""

import json
import subprocess
import sys

import pytest

from evals.learning_loop.__main__ import DEFAULT_RELEASE, DEFAULT_SEED, ROOT
from kg import release as releases


@pytest.mark.parametrize("planted", ["missing", "empty", "hash-mismatch"])
def test_cli_fails_closed(tmp_path, planted):
    manifest = tmp_path / "bank.json"
    output = tmp_path / "receipt.json"
    seed = DEFAULT_SEED
    if planted == "empty":
        seed = tmp_path / "seed"
        graphs = sorted(json.loads(DEFAULT_RELEASE.read_bytes())["counts"])
        for graph in graphs:
            folder = seed / graph
            folder.mkdir(parents=True)
            for table in releases.BANK_FILES:
                (folder / f"{table}.json").write_text("[]\n", encoding="utf-8")
        manifest.write_text(json.dumps({
            "version": "bank v99", "bank_sha": releases.bank_sha(graphs, seed), "counts": {g: [] for g in graphs},
        }), encoding="utf-8")
    elif planted == "hash-mismatch":
        manifest.write_text(json.dumps({"version": "bank v99", "bank_sha": "0" * 64}), encoding="utf-8")

    output.write_text('{"status":"PASS"}', encoding="utf-8")
    cmd = [sys.executable, "-m", "evals.learning_loop", "replay", "--release", str(manifest),
           "--seed-dir", str(seed), "--seed", "0", "--policy", "candidate", "--out", str(output)]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    receipt = json.loads(output.read_bytes())
    assert receipt["status"] == ("BLOCKED" if planted == "missing" else "FAIL")
    assert "cohort" not in receipt
    if planted == "empty":
        assert "bank is empty" in receipt["error"]
    elif planted == "hash-mismatch":
        assert "bank SHA mismatch" in receipt["error"]
