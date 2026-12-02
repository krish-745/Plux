"""Aggregate deterministic learner replay receipts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
from importlib.metadata import version
from pathlib import Path

BASE_SHA = "a25d2c3f53f5b73e2b8be684c9fd482cf0d7a693"
SIMULATOR_ID = "prototype_1_3/d019/V7_floor_decay/perfect-answer"
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RELEASE = ROOT / "kg/releases/bank_v37.json"
DEFAULT_SEED = ROOT / "seed_data/kg"
POLICIES = ("stock", "candidate")
DEVELOPMENT_DIRS = {
    "profiles": 60, "named": 3, "cohort150/profiles": 64, "cohort150/named": 5,
}


def _fixtures():
    from evals.metamorphic import run as metamorphic

    students = ROOT / "evals/students"
    if students.resolve() != students:
        raise ValueError("development fixture root must reside in the checkout")
    for directory, expected in DEVELOPMENT_DIRS.items():
        path = students / directory
        if path.resolve() != path or len(list(path.glob("*.yaml"))) != expected:
            raise ValueError(f"development fixture directory {directory} must have {expected} profiles")

    fixtures = tuple(metamorphic.discover_dev_students())
    if len(fixtures) != sum(DEVELOPMENT_DIRS.values()):
        raise ValueError("duplicate or missing development profile ID")
    hashes = {}
    for _, path in fixtures:
        if path.resolve() != path:
            raise ValueError("development profile must reside in its listed directory")
        label = path.relative_to(ROOT).as_posix()
        hashes[label] = hashlib.sha256(path.read_bytes()).hexdigest()
    combined = hashlib.sha256(canonical_bytes(hashes)).hexdigest()
    return fixtures, {"count": len(fixtures), "sha256": combined, "files": hashes}


def canonical_bytes(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def _completed(metrics: dict, expected_profiles: int) -> bool:
    banks = metrics["bank_comparison"]
    n = banks["paired_cases"]
    routes = metrics["route_matrix"]
    if not n or not routes["programmes"] or not routes["goals"] or routes["pairs"] != (
        routes["programmes"] * routes["goals"]
    ):
        return False
    for name in ("shipped", "reference"):
        intake = banks[name]["intake"]
        journey = banks[name]["longitudinal"]
        if (intake["first_weeks"] != expected_profiles or intake["intake_errors"] or intake["budget_overruns"]
                or journey["attempted"] != n or journey["error"] or journey["journeys_with_verifier_violations"]
                or journey["lost_proof_on_goal_switch"] or journey["journeys_with_budget_overruns"]):
            return False
    return True


def replay_receipt(
    release_path: Path, *, seed: int, policy: str, seed_path: Path = DEFAULT_SEED,
    expected_release_sha: str | None = None, reference_release: Path | None = None,
    reference_seed: Path | None = None, progress: bool = False,
) -> dict:
    receipt = {"schema_version": 1, "base_sha": BASE_SHA, "seed": seed, "policy_id": policy,
               "simulator_id": SIMULATOR_ID}
    try:
        from evals.learning_loop.adapters import load_release
        from evals.learning_loop.bank_comparison import compare_banks
        from evals.learning_loop.candidate_bank import BankArm, default_reference

        if policy not in POLICIES:
            raise ValueError("unknown replay policy")
        shipped = BankArm(load_release(release_path, seed_path))
        receipt["release"] = shipped.metadata
        if expected_release_sha and expected_release_sha.lower() != shipped.release.sha256:
            raise ValueError("release manifest SHA-256 does not match --release-sha")
        if reference_seed and reference_release is None:
            raise ValueError("--reference-seed requires --reference-release")
        reference = (BankArm(load_release(reference_release, reference_seed or seed_path))
                     if reference_release else default_reference(shipped.release))
        fixtures, receipt["fixtures"] = _fixtures()
        receipt["runtime"] = {"python": platform.python_version(), "ortools": version("ortools"),
                              "networkx": version("networkx"), "pydantic": version("pydantic")}
        receipt.update(compare_banks(shipped, reference, fixtures, seed=seed, policy=policy, progress=progress))
        if _completed(receipt, len(fixtures)):
            receipt["status"] = "PASS"
        else:
            receipt.update(status="FAIL", error="incomplete or invalid cohort, route, or bank comparison")
    except (FileNotFoundError, ImportError) as exc:
        receipt.update(status="BLOCKED", error=str(exc))
    except (OSError, RuntimeError, ValueError, TypeError, AttributeError, KeyError) as exc:
        receipt.update(status="FAIL", error=f"{type(exc).__name__}: {exc}")
    return receipt


def summary(receipt: dict) -> str:
    if "cohort" not in receipt:
        return f'{receipt["status"]} learner_replay — {receipt.get("error", "missing cohort")}'
    gap = receipt["cohort"]["intake"]["empty_held_pool_rate"]
    return (f'{receipt["status"]} learner_replay — {gap["numerator"]}/{gap["denominator"]} first weeks '
            f'with a zero-eligible held prerequisite, {receipt["route_matrix"]["pairs"]} routes, '
            f'{receipt["bank_comparison"]["paired_cases"]} paired journeys')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("replay",))
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--release-sha", help="Expected SHA-256 of the release manifest bytes")
    parser.add_argument("--seed-dir", type=Path, default=DEFAULT_SEED, help="Packaged seed directory for the release")
    parser.add_argument("--reference-release", type=Path, help="An independently pinned comparison release")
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
        reference_seed=args.reference_seed, progress=args.progress,
    )
    tmp_path = args.out.with_name(f".{args.out.name}.{os.getpid()}.tmp")
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_bytes(canonical_bytes(receipt))
        tmp_path.replace(args.out)
    except OSError as exc:
        print(f"FAIL learner_replay — receipt write failed ({exc})", file=sys.stderr)
        return 1
    finally:
        tmp_path.unlink(missing_ok=True)
    print(summary(receipt))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
