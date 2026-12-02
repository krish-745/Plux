"""Aggregate deterministic learner replay receipts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sqlite3
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from evals.learning_loop import PRESET_LABEL, REPLAY_LABEL, RUNTIME_LABEL
from evals.learning_loop.receipt import DEVELOPMENT_DIRS, SCHEMA_VERSION, SIMULATOR_ID, ReplayReceipt, canonical_bytes

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RELEASE = ROOT / "kg/releases/bank_v37.json"
DEFAULT_SEED = ROOT / "seed_data/kg"
POLICIES = ("stock", "candidate")
MODES = ("v37-membership", "determinism", "comparison")


def _fixtures():
    from evals.metamorphic import run as metamorphic

    students = ROOT / "evals/students"
    if students.resolve() != students:
        raise ValueError("development fixture root must reside in the checkout")
    directory_counts = {}
    for directory, expected in DEVELOPMENT_DIRS.items():
        path = students / directory
        directory_counts[directory] = len(list(path.glob("*.yaml")))
        if path.resolve() != path or directory_counts[directory] != expected:
            raise ValueError(f"development fixture directory {directory} must have {expected} profiles")

    fixtures = tuple(metamorphic.discover_dev_students())
    if len(fixtures) != sum(DEVELOPMENT_DIRS.values()):
        raise ValueError("duplicate or missing development profile ID")
    hashes = []
    for _, path in fixtures:
        if path.resolve() != path:
            raise ValueError("development profile must reside in its listed directory")
        hashes.append(_file_hash(path))
    inventory = {"count": len(fixtures), "directory_counts": directory_counts, "content_sha256": sorted(hashes)}
    return fixtures, {**inventory, "sha256": hashlib.sha256(canonical_bytes(inventory)).hexdigest()}


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _optional_hash(path: Path) -> str:
    try:
        return _file_hash(path)
    except FileNotFoundError:
        return "absent"


def _directory_hash(directory: Path, *patterns: str) -> str:
    files = sorted({path for pattern in patterns for path in directory.glob(pattern)})
    if not files:
        raise FileNotFoundError(f"missing replay inputs under {directory.relative_to(ROOT)}")
    return hashlib.sha256(canonical_bytes({path.name: _file_hash(path) for path in files})).hexdigest()


def _ancillary_inputs() -> dict:
    from experiments.prototype_1_3 import realdata
    from prototype.api import goal_graphs, pg_graph

    goals = {}
    for graph, root in (("cs", pg_graph.ROOT / "kg" / "cs"),
                        *((graph, goal_graphs.ROOT / graph) for graph in goal_graphs.GOAL_GRAPHS)):
        patterns = ("area_*.json", "x_l1_*.json") if graph == "cs" else ("*.json",)
        goals[graph] = {
            "goals": _file_hash(root / "goals.json"),
            "courses": _directory_hash(root / "ext" / "courses", *patterns),
            "resources": _directory_hash(root / "ext" / "resources", "*.json"),
        }
    return {"cards": _file_hash(realdata.CARDS_SAMPLE), "journey_cards": _optional_hash(realdata.STUDENTS_DIR / "cards.yaml"),
            "course_aliases": _optional_hash(realdata.ALIAS_FILE), "goals": goals}


def _replay_revision() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--verify", "HEAD"], cwd=ROOT, text=True).strip()
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("cannot resolve the checked-out replay revision") from exc


def replay_receipt(
    release_path: Path, *, seed: int, policy: str, seed_path: Path = DEFAULT_SEED,
    expected_release_sha: str | None = None, reference_release: Path | None = None,
    reference_seed: Path | None = None, expected_reference_sha: str | None = None,
    mode: str | None = None, progress: bool = False,
) -> dict:
    receipt = {"schema_version": SCHEMA_VERSION, "seed": seed, "policy_id": policy,
               "simulator_id": SIMULATOR_ID, "preset": PRESET_LABEL}
    try:
        from evals.learning_loop.adapters import load_release
        from evals.learning_loop.bank_comparison import compare_banks
        from evals.learning_loop.candidate_bank import BankArm, default_reference

        if policy not in POLICIES:
            raise ValueError("unknown replay policy")
        mode = mode or ("comparison" if reference_release is not None else "v37-membership")
        if mode not in MODES:
            raise ValueError("unknown replay mode")
        if mode == "comparison":
            if not (expected_release_sha and reference_release and expected_reference_sha):
                raise ValueError("comparison requires --release-sha, --reference-release and --reference-release-sha")
        elif any(value is not None for value in (reference_release, reference_seed, expected_reference_sha)):
            raise ValueError("reference options require comparison mode")
        receipt["replay_revision"] = _replay_revision()
        shipped = BankArm(load_release(release_path, seed_path))
        receipt["release"] = shipped.metadata
        if expected_release_sha is not None and expected_release_sha.lower() != shipped.release.sha256:
            raise ValueError("release manifest SHA-256 does not match --release-sha")
        if mode == "comparison":
            reference = BankArm(load_release(reference_release, reference_seed or seed_path))
            if expected_reference_sha.lower() != reference.release.sha256:
                raise ValueError("reference manifest SHA-256 does not match --reference-release-sha")
            if shipped.release.sha256 == reference.release.sha256:
                raise ValueError("comparison requires distinct manifests; use --mode determinism for one release")
        elif mode == "determinism":
            reference = shipped
        else:
            reference = default_reference(shipped.release)
        fixtures, receipt["fixtures"] = _fixtures()
        receipt["ancillary_inputs"] = _ancillary_inputs()
        receipt["runtime"] = {"adapter": RUNTIME_LABEL, "python": platform.python_version(),
                              "sqlite": sqlite3.sqlite_version, "ortools": version("ortools"),
                              "networkx": version("networkx"), "pydantic": version("pydantic")}
        receipt.update(compare_banks(shipped, reference, fixtures, seed=seed, policy=policy, progress=progress))
        receipt["status"] = "PASS"
        ReplayReceipt.model_validate(receipt).check_completion()
    except (FileNotFoundError, ImportError) as exc:
        receipt.update(status="BLOCKED", error=str(exc))
    except (OSError, RuntimeError, ValueError, TypeError, AttributeError, KeyError) as exc:
        receipt.update(status="FAIL", error=f"{type(exc).__name__}: {exc}")
    return receipt


def summary(receipt: dict) -> str:
    prefix = f'{receipt["status"]} learner_replay ({REPLAY_LABEL})'
    if receipt["status"] != "PASS":
        error = " ".join(receipt.get("error", "missing cohort").split())
        return f"{prefix} — {error}"
    return ReplayReceipt.model_validate(receipt).summary()


def main(argv: list[str] | None = None) -> int:
    args_in = sys.argv[1:] if argv is None else argv
    if args_in[:1] == ["held-prereqs"]:
        from evals.learning_loop import held_prereqs

        return held_prereqs.main(args_in[1:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("replay",))
    parser.add_argument("--mode", choices=MODES, help="Defaults to comparison with a reference, otherwise v37-membership")
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--release-sha", help="Expected SHA-256 of the release manifest bytes")
    parser.add_argument("--seed-dir", type=Path, default=DEFAULT_SEED, help="Packaged seed directory for the release")
    parser.add_argument("--reference-release", type=Path, help="An independently pinned comparison release")
    parser.add_argument("--reference-release-sha", help="Expected SHA-256 of the reference manifest bytes")
    parser.add_argument("--reference-seed", type=Path, help="Packaged seed directory for the comparison release")
    parser.add_argument("--seed", type=int, required=True, help="Seed for ordering the fixed paired cases")
    parser.add_argument("--policy", choices=POLICIES, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--progress", action="store_true", help="Print progress counts to stderr")
    args = parser.parse_args(argv)
    os.environ.update(LLM_FAKE="1", FUNDA_TRACING="off", LITELLM_LOCAL_MODEL_COST_MAP="True")
    receipt = replay_receipt(
        args.release, seed=args.seed, policy=args.policy, seed_path=args.seed_dir,
        expected_release_sha=args.release_sha, reference_release=args.reference_release,
        reference_seed=args.reference_seed, expected_reference_sha=args.reference_release_sha,
        mode=args.mode, progress=args.progress,
    )
    tmp_path = args.out.with_name(f".{args.out.name}.{os.getpid()}.tmp")
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_bytes(canonical_bytes(receipt))
        tmp_path.replace(args.out)
    except OSError as exc:
        print(f"FAIL learner_replay ({REPLAY_LABEL}) — receipt write failed ({exc})", file=sys.stderr)
        return 1
    finally:
        tmp_path.unlink(missing_ok=True)
    print(summary(receipt))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
