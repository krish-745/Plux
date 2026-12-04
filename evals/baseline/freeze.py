"""Freeze the baseline's synthetic labels and sample catalogue inputs."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = "evals/baseline/cases.json"
FIXTURES = (
    CASES,
    "seed/course.csv",
    "seed/course_prereq.csv",
    "seed/course_skill.csv",
    "seed/goal_skill.csv",
    "seed/offering.csv",
    "seed/rule.csv",
)
FROZEN = ROOT / "evals/baseline/fixtures.freeze.json"


def snapshot() -> dict:
    # Git may check out these text fixtures with CRLF on Windows.
    return {
        path: hashlib.sha256((ROOT / path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for path in FIXTURES
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare current inputs with the frozen hashes")
    args = parser.parse_args(argv)
    try:
        current = snapshot()
        if not args.check:
            FROZEN.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8", newline="\n")
            print(f"Froze {len(current)} baseline fixtures")
            return 0
        expected = json.loads(FROZEN.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"Baseline freeze unavailable ({type(error).__name__})")
        return 1
    changed = sorted(path for path in current.keys() | expected.keys() if current.get(path) != expected.get(path))
    if changed:
        print("Baseline fixture drift: " + ", ".join(changed))
        return 1
    print(f"Verified {len(current)} frozen baseline fixtures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
