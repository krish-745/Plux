"""R-051 held-out seal: sha256 over the sorted held-out student files.

The 30 held-out students live in `evals/students/cohort150/.heldout/` (git-ignored, built on demand by
`cohort150.py --heldout`). The committed seal lives in `evals/students/HELDOUT.sha256`.

Held-out content and student IDs are never printed: only file/student counts and the sha256 digest.

Usage:
    python -m evals.invariants.seal --write   # compute hash and write evals/students/HELDOUT.sha256
    python -m evals.invariants.seal --check   # verify files match evals/students/HELDOUT.sha256 (default)
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COHORT_SCRIPT = ROOT / "evals" / "students" / "cohort150.py"
HELDOUT_DIR = ROOT / "evals" / "students" / "cohort150" / ".heldout"
SEAL_PATH = ROOT / "evals" / "students" / "HELDOUT.sha256"
SEAL_LABEL = "cohort150/.heldout"


def ensure_heldout(heldout_dir: Path = HELDOUT_DIR) -> bool:
    """Materialize the git-ignored held-out set if it does not exist yet. Never overwrites existing files."""
    if heldout_dir.is_dir() and any(heldout_dir.glob("*.yaml")):
        return False
    if heldout_dir != HELDOUT_DIR:
        return False
    subprocess.run(
        [sys.executable, "-B", str(COHORT_SCRIPT), "--heldout"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return True


def _sorted_yaml_files(heldout_dir: Path) -> list[Path]:
    if not heldout_dir.is_dir():
        return []
    return sorted(
        (p for p in heldout_dir.rglob("*.yaml") if p.is_file()),
        key=lambda p: p.relative_to(heldout_dir).as_posix(),
    )


def compute_hash(heldout_dir: Path = HELDOUT_DIR) -> tuple[str, int, int]:
    """Return (sha256_hex, student_count, file_count) over sorted held-out YAML files."""
    files = _sorted_yaml_files(heldout_dir)
    if not files:
        raise FileNotFoundError(f"no held-out YAML files found in {heldout_dir}")
    h = hashlib.sha256()
    for p in files:
        rel = p.relative_to(heldout_dir).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    student_count = sum(1 for p in files if p.parent == heldout_dir)
    return h.hexdigest(), student_count, len(files)


def read_seal(seal_path: Path = SEAL_PATH) -> str | None:
    if not seal_path.is_file():
        return None
    for line in seal_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            return s.split()[0].lower()
    return None


def write_seal(heldout_dir: Path = HELDOUT_DIR, seal_path: Path = SEAL_PATH) -> dict:
    """Ensure held-out files exist, compute their sha256, and write the seal file."""
    ensure_heldout(heldout_dir)
    digest, students, files = compute_hash(heldout_dir)
    seal_path.parent.mkdir(parents=True, exist_ok=True)
    seal_path.write_text(f"{digest}  {SEAL_LABEL}\n", encoding="utf-8", newline="\n")
    return {"sha256": digest, "students": students, "files": files, "seal_path": str(seal_path.relative_to(ROOT).as_posix()) if seal_path.is_relative_to(ROOT) else str(seal_path)}


def verify_seal(
    heldout_dir: Path = HELDOUT_DIR,
    seal_path: Path = SEAL_PATH,
    generate_if_missing: bool = True,
) -> dict:
    """Verify held-out files against the committed sha256 seal. Never returns or prints held-out content."""
    expected = read_seal(seal_path)
    if expected is None:
        return {
            "ok": False,
            "expected": None,
            "actual": None,
            "students": 0,
            "files": 0,
            "reason": "seal file missing or empty",
        }
    if generate_if_missing:
        ensure_heldout(heldout_dir)
    try:
        actual, students, files = compute_hash(heldout_dir)
    except FileNotFoundError:
        return {
            "ok": False,
            "expected": expected,
            "actual": None,
            "students": 0,
            "files": 0,
            "reason": "held-out files missing",
        }
    ok = actual == expected
    return {
        "ok": ok,
        "expected": expected,
        "actual": actual,
        "students": students,
        "files": files,
        "reason": "ok" if ok else "held-out files changed without updating HELDOUT.sha256",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m evals.invariants.seal", description="R-051 held-out sha256 seal")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true", help="compute sha256 and write evals/students/HELDOUT.sha256")
    g.add_argument("--check", action="store_true", help="verify held-out files match HELDOUT.sha256 (default)")
    args = ap.parse_args(argv)
    if args.write:
        res = write_seal()
        print(f"SEALED  students={res['students']} files={res['files']} sha256={res['sha256']}")
        return 0
    res = verify_seal()
    status = "PASS" if res["ok"] else "FAIL"
    print(f"{status}  students={res['students']} files={res['files']} sha256={res['actual']} ({res['reason']})")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
