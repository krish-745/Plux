"""One command for T190: export the scale drafts, check them, build the blinded review pack."""

from __future__ import annotations

import argparse
from pathlib import Path

from evals.labels.schema import ROLES, encode

from .draft_quality import run as check
from .export_drafts import export
from .review_pack import build

DEFAULT_OUT = Path(__file__).parent / "out"


def run(repo: Path, out: Path, rater_handles: list[str]) -> dict:
    export(repo, out)  # drafts.jsonl, sources.json
    summary = check(out, out, repo)  # verdicts.jsonl, summary.json
    pack = build(out, out / "pack", rater_handles)  # PASS drafts only
    return {"verdict_counts": summary["verdict_counts"], "pack": pack}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--rater-handle", choices=sorted(ROLES), action="append", default=[])
    args = parser.parse_args()
    try:
        print(encode(run(args.repo, args.out, args.rater_handle)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"T190 failed closed: {exc}\n")
