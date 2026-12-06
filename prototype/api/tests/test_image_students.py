"""The API image seeds the same visible students a local run does, and never the hidden truth."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOCKERFILE = ROOT / "prototype" / "api" / "Dockerfile"
IGNORE = ROOT / "prototype" / "api" / "Dockerfile.dockerignore"


def _copied() -> set[str]:
    out = set()
    for line in DOCKERFILE.read_text().splitlines():
        m = re.match(r"COPY\s+(evals/students/\S+)\s", line)
        if m:
            out.add(m.group(1).rstrip("/"))
    return out


def test_image_copies_every_visible_student_folder():
    copied = _copied()
    students = ROOT / "evals" / "students"
    for cohort in (students, students / "cohort150"):  # the roots realdata.student_ids reads
        for sub in ("profiles", "named"):
            rel = str((cohort / sub).relative_to(ROOT))
            if any((cohort / sub).glob("*.yaml")):
                assert rel in copied, f"{rel} holds seed students but the image never copies it"
                assert f"!{rel}/**" in IGNORE.read_text(), f"{rel} is not in the docker context allow-list"


def test_image_never_copies_hidden_truth():
    assert not any("hidden" in c for c in _copied())
    ignore = IGNORE.read_text().splitlines()
    assert not any(l.startswith("!") and "hidden" in l for l in ignore)


def test_image_keeps_idle_sockets_open_long_enough():
    """The Next /api rewrite reuses sockets: uvicorn's 5 s keep-alive closed them under it (ECONNRESET -> 500)."""
    cmd = next(line for line in (ROOT / "prototype" / "api" / "Dockerfile").read_text().splitlines()
               if line.startswith("CMD ["))
    assert '"--timeout-keep-alive", "75"' in cmd
