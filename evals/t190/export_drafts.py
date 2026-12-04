"""Reproduce the T190 scale-wave inputs from the pinned learning-loop branch."""

from __future__ import annotations

import argparse
import json
import runpy
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = "1d3e1a6f6973fd7585f2dc210e58dbb4ef986caa"
PREFIX = "evals/learning_loop"
SEED = 0
EXPECTED_COUNT = 494
# Match the scale arm of the pinned question_wave.generate_wave, in order.
GENERATORS = (
    ("scale_discrete", "generate"),
    ("scale_math", "generate"),
    ("scale_mechanics", "generate_by_graph"),
    ("scale_ml", "generate"),
    ("scale_next_ml", "generate"),
    ("scale_next_physics", "generate"),
    ("scale_next_systems", "generate_by_graph"),
    ("scale_systems", "generate_distinct_cases"),
)


def source_blob(repo: Path, path: str) -> bytes:
    return subprocess.check_output(
        ["git", "-C", str(repo), "show", f"{SOURCE}:{PREFIX}/{path}"]
    )


def export(repo: Path, out: Path) -> None:
    groups: dict[str, list[dict]] = {}
    with TemporaryDirectory(prefix="t190-generators-") as directory:
        for name, entry in GENERATORS:
            path = Path(directory) / f"{name}.py"
            path.write_bytes(source_blob(repo, path.name))
            for graph, rows in runpy.run_path(str(path))[entry](SEED).items():
                groups.setdefault(graph, []).extend(rows)
    drafts = [
        {"graph": graph, "draft": draft}
        for graph, rows in groups.items()
        for draft in rows
    ]
    if len(drafts) != EXPECTED_COUNT:
        raise ValueError(f"expected {EXPECTED_COUNT} scale drafts, found {len(drafts)}")
    manifest = source_blob(repo, "fixtures/scale_sources.json")
    out.mkdir(parents=True, exist_ok=True)
    (out / "sources.json").write_bytes(manifest)
    (out / "drafts.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in drafts),
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    export(args.repo, args.out)
