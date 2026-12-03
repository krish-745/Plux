"""Check which bank assets the allowlisted API image ships."""

from pathlib import Path
from shlex import split


ROOT = Path(__file__).resolve().parents[3]


def bank_image_sources():
    dockerfile = (ROOT / "prototype/api/Dockerfile").read_text()
    sources = set()
    for instruction in dockerfile.splitlines():
        if instruction.startswith("COPY bank/"):
            for pattern in split(instruction)[1:-1]:
                sources.update(path.relative_to(ROOT).as_posix() for path in ROOT.glob(pattern))
    return sources


def test_mock_image_ships_the_framing_grader_and_cases():
    folder = "bank/scripts/framing_cases"
    cases = {path.relative_to(ROOT).as_posix() for path in (ROOT / folder).glob("cases_*.json")}
    assert cases
    assert {f"{folder}/check.py", *cases} <= bank_image_sources()
