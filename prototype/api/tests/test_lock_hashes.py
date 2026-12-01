"""requirements.lock must pin every package by exact version and by sha256 hash (R-004, PRD v2 04g section 4, 08 K8)."""

import re
from pathlib import Path

LOCK = Path(__file__).resolve().parent.parent / "requirements.lock"
PIN = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)==(\S+)")
HASH = re.compile(r"--hash=sha256:[0-9a-f]{64}")


def _requirements():
    """Yield (line_no, spec, hashes) per requirement, joining backslash continuations."""
    buf, start = [], 0
    for no, raw in enumerate(LOCK.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not buf and (not line or line.startswith("#")):
            continue
        if not buf:
            start = no
        if line.endswith("\\"):
            buf.append(line[:-1].strip())
            continue
        buf.append(line)
        text = " ".join(buf)
        buf = []
        yield start, text.split()[0], HASH.findall(text)
    assert not buf, "lock ends in a dangling line continuation"


def test_every_requirement_has_exact_pin_and_sha256_hashes():
    missing, count = [], 0
    for line_no, spec, hashes in _requirements():
        count += 1
        if not PIN.fullmatch(spec):
            missing.append(f"line {line_no}: {spec!r} is not an exact name==version pin")
        elif not hashes:
            missing.append(f"line {line_no}: {spec} has no --hash=sha256:")
    assert count > 0, "no requirements found"
    assert not missing, "\n".join(missing)


def test_litellm_is_pinned_exactly():
    specs = {spec for _, spec, _ in _requirements()}
    assert "litellm==1.109.1" in specs, "litellm must stay ==1.109.1"
