"""Check which bank assets the allowlisted API image ships."""

import json
from pathlib import Path
from shlex import split
from shutil import copyfile


ROOT = Path(__file__).resolve().parents[3]


def bank_image_sources():
    dockerfile = (ROOT / "prototype/api/Dockerfile").read_text()
    sources = set()
    for instruction in dockerfile.splitlines():
        if instruction.startswith("COPY bank/"):
            for pattern in split(instruction)[1:-1]:
                for path in ROOT.glob(pattern):
                    files = path.rglob("*") if path.is_dir() else (path,)
                    sources.update(file.relative_to(ROOT).as_posix() for file in files if file.is_file())
    return sources


def test_mock_image_ships_the_framing_grader_and_cases():
    folder = "bank/scripts/framing_cases"
    cases = {path.relative_to(ROOT).as_posix() for path in (ROOT / folder).glob("cases_*.json")}
    assert cases
    assert {f"{folder}/check.py", *cases} <= bank_image_sources()


def test_mock_image_ships_only_the_canvas_runtime_assets():
    folder = "bank/scripts/design_ranges/"
    assert {path for path in bank_image_sources() if path.startswith(folder)} == {
        f"{folder}check.py", f"{folder}schema.json", f"{folder}tasks.json",
    }


def test_image_studio_assets_reproduce_the_packaged_release_sha(tmp_path, monkeypatch):
    from kg import release

    _, path = release.latest()
    expected = json.loads(path.read_text())["bank_sha"]
    sources = bank_image_sources()
    for pattern in release.STUDIO_ASSESSMENTS:
        for source in ROOT.glob(pattern):
            relative = source.relative_to(ROOT)
            if relative.as_posix() in sources:
                target = tmp_path / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                copyfile(source, target)
    monkeypatch.setattr(release, "ROOT", tmp_path)
    graphs = sorted(path.name for path in release.SEED.iterdir() if path.is_dir())
    assert release.bank_sha(graphs) == expected
