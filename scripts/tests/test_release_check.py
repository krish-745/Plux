import json
import io
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import zipfile
import zlib

import pytest


CHECK = Path(__file__).resolve().parents[1] / "release-check.sh"
TEAM = "fixture-team"
REPORT = f"report/{TEAM}_endterm_report.pdf"
SURVEY = "data/survey_summary.pdf"
UX = f"product/{TEAM}_ux_design.pdf"


def pdf(path, author="Fixture Publisher", text="Fixture document"):
    stream = f"BT /F1 10 Tf 20 50 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 500 100] /Contents 5 0 R "
        b"/Resources << /Font << /F1 6 0 R >> >> >>",
        f"<< /Author ({author}) >>".encode(),
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    data = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    start = len(data)
    data.extend(b"xref\n0 7\n0000000000 65535 f \n")
    for offset in offsets:
        data.extend(f"{offset:010} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size 7 /Root 1 0 R /Info 4 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    path.write_bytes(data)


@pytest.fixture
def pack(tmp_path):
    root = tmp_path / "pack"
    tools = tmp_path / "bin"
    tools.mkdir()
    fake = {
        "docker": (
            'if test "$1" = info; then printf "linux/aarch64\\n"; exit; fi\n'
            'printf "%s\\n" "$*" >> "$RELEASE_FIXTURE_TRACE"\n'
            'case " $* " in *" config "*) printf "%s\\n" \'{"services":{"api":{"image":"fixture"}}}\';; esac'
        ),
        "ffprobe": "printf '230\\n'",
    }
    for name, command in fake.items():
        executable = tools / name
        executable.write_text(f"#!/bin/sh\n{command}\n")
        executable.chmod(0o755)

    model = "LLM_MODEL=example/gpt-5-fixture\n"
    files = {
        "prototype/docker-compose.yml": "services: {api: {image: fixture}}\n",
        "prototype/.env.example": model,
        "prototype/README.md": (
            model + f"\n[Report](../{REPORT})\n[UX](../{UX})\n[Survey](../{SURVEY})\n"
            "[Data quality](../data/data_quality_report.md)\n\n## Credits\n- Fixture source\n"
        ),
        "prototype/seed_data/seed.json": "{}\n",
        "prototype/sources.csv": "title,license\nFixture source,CC0\n",
        f"demo/{TEAM}_demo.mp4": "synthetic media probe input\n",
        "data/knowledge_base/seed.json": "{}\n",
        "data/schema.md": "# Fixture schema\n",
        "data/sources.csv": "license,title\nCC0,Fixture source\n",
        "data/data_quality_report.md": "# Quality\n\n## Credits\n- Fixture source\n",
        "data/student_profiles.json": json.dumps([{"id": f"fixture-{index}"} for index in range(50)]),
    }
    for path, data in files.items():
        destination = root / path
        destination.parent.mkdir(exist_ok=True, parents=True)
        destination.write_text(data)
    for path in [REPORT, SURVEY, UX]:
        destination = root / path
        destination.parent.mkdir(exist_ok=True, parents=True)
        pdf(destination, text=model.strip() if path == REPORT else "Fixture document")
    report_source = tmp_path / "report.md"
    report_source.write_text(model)
    terms = tmp_path / "terms"
    terms.mkdir()
    (terms / "team.yaml").write_text('team:\n  - name: Fixture Private Term\n')
    (terms / ".anonymity-local").write_text("fixture-private-locator\n")
    env = {
        **os.environ, "PATH": f"{tools}{os.pathsep}{os.environ['PATH']}",
        "RELEASE_FIXTURE_TRACE": str(tmp_path / "docker.trace"),
    }
    return root, terms, report_source, env


def archive(pack, tmp_path, name=None, comment=b"", encrypted=True):
    root, *_ = pack
    name = name or f"{TEAM}_endterm_submission.zip"
    path = tmp_path / name
    if encrypted:
        if not shutil.which("zip"):
            pytest.skip("local zip tool required to generate a password-protected fixture")
        subprocess.run(["zip", "-q", "-r", "-P", "fixture-only", path, "."], cwd=root, check=True)
        pack[3]["SUBMISSION_ZIP_PASSWORD"] = "fixture-only"
        if comment:
            with zipfile.ZipFile(path, "a") as bundle:
                bundle.comment = comment
    else:
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            for source in root.rglob("*"):
                if source.is_file():
                    bundle.write(source, source.relative_to(root))
    return path


def run(pack, artifact, *options):
    _, terms, source, env = pack
    return subprocess.run(
        ["bash", CHECK, artifact, "--team-code", TEAM, "--terms-root", terms,
         "--report-source", source, *options],
        capture_output=True, text=True, env=env, check=False,
    )


def test_good_zip_passes(pack, tmp_path):
    result = run(pack, archive(pack, tmp_path))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "| Result | PASS |" in result.stdout
    assert " up " not in (tmp_path / "docker.trace").read_text()


def test_explicit_boot_starts_and_cleans_up_scratch_project(pack, tmp_path):
    result = run(pack, archive(pack, tmp_path), "--boot")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "| Cold boot | PASS |" in result.stdout
    config, up, down = (tmp_path / "docker.trace").read_text().splitlines()
    assert " config " in config
    assert " up --build --pull never --wait " in up
    assert " down --volumes --remove-orphans" in down
    assert config.split("--project-name ")[1].split()[0] == up.split("--project-name ")[1].split()[0]


def test_docker_save_layers_use_the_same_anonymity_terms(pack, tmp_path):
    _, _, _, env = pack
    layer_bytes = io.BytesIO()
    with tarfile.open(fileobj=layer_bytes, mode="w") as layer:
        file = tarfile.TarInfo("fixture.txt")
        data = b"fixture-private-locator\n"
        file.size = len(data)
        layer.addfile(file, io.BytesIO(data))
    image_tar = tmp_path / "image.tar"
    with tarfile.open(image_tar, mode="w") as image:
        for path, content in {
            "manifest.json": b'[{"Config":"config.json","Layers":["layer.tar"]}]',
            "config.json": b"{}",
            "layer.tar": layer_bytes.getvalue(),
        }.items():
            file = tarfile.TarInfo(path)
            file.size = len(content)
            image.addfile(file, io.BytesIO(content))
    env["RELEASE_FIXTURE_IMAGE"] = str(image_tar)
    docker = Path(env["PATH"].split(os.pathsep)[0]) / "docker"
    docker.write_text(docker.read_text().replace(
        "#!/bin/sh\n",
        '#!/bin/sh\n'
        'case "$1" in\n'
        'image) printf "%s\\n" \'[{"Id":"fixture","Size":4096,"Os":"linux","Architecture":"arm64"}]\'; exit;;\n'
        'save) cp "$RELEASE_FIXTURE_IMAGE" "$3"; exit;;\n'
        'esac\n',
        1,
    ))
    result = run(pack, archive(pack, tmp_path), "--image", "fixture")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "| Image layers | FAIL | image layer: private term or path |" in result.stdout
    assert "fixture-private-locator" not in result.stdout


@pytest.mark.parametrize(
    ("fault", "reason"),
    [
        ("archive-name", "wrong archive filename"),
        ("file-name", "missing required file"),
        ("extra", "unexpected file"),
        ("pdf-email", "metadata: email address"),
        ("home-path", "file content: private term or path"),
        ("missing", "missing required file"),
        ("zip-comment", "metadata: email address"),
        ("docx", "metadata: email address"),
        ("png", "metadata: email address"),
        ("private-name", "file content: private term or path"),
        ("profiles", "student profile extract has 0 rows"),
        ("model", "LLM_MODEL differs"),
        ("sources", "sources lists differ"),
        ("credits", "credits lists differ"),
        ("plaintext", "archive contents must be password protected"),
    ],
)
def test_release_errors_are_named(pack, tmp_path, fault, reason):
    root, *_ = pack
    email = "fixture@example.invalid"
    if fault == "file-name":
        (root / UX).rename(root / "product/design.pdf")
    elif fault == "extra":
        (root / "data/extra.txt").write_text("extra\n")
    elif fault == "pdf-email":
        pdf(root / SURVEY, author=email)
    elif fault == "home-path":
        with (root / "prototype/README.md").open("a") as handle:
            handle.write("\n/" + "Users/fixture/project\n")
    elif fault == "missing":
        (root / "data/sources.csv").unlink()
    elif fault == "model":
        pdf(root / REPORT, text="LLM_MODEL=example/gpt-5-other")
    elif fault == "sources":
        (root / "data/sources.csv").write_text("title,license\nOther,CC0\n")
    elif fault == "credits":
        (root / "data/data_quality_report.md").write_text("## Credits\n- Other\n")
    elif fault == "docx":
        with zipfile.ZipFile(root / "data/knowledge_base/fixture.docx", "w") as document:
            document.writestr("docProps/core.xml", f"<props><author>{email}</author></props>")
    elif fault == "png":
        compressed = b"Author\0\0" + zlib.compress(email.encode())
        chunks = [(b"zTXt", compressed), (b"IEND", b"")]
        with (root / "data/knowledge_base/fixture.png").open("wb") as image:
            image.write(b"\x89PNG\r\n\x1a\n")
            for kind, payload in chunks:
                image.write(len(payload).to_bytes(4, "big") + kind + payload)
                image.write(zlib.crc32(kind + payload).to_bytes(4, "big"))
    elif fault == "profiles":
        (root / "data/student_profiles.json").write_text("[]")
    elif fault == "private-name":
        (root / "data/knowledge_base/fixture.txt").write_text("Fixture Private Term\n")
    artifact = archive(pack, tmp_path, "wrong.zip" if fault == "archive-name" else None,
                       email.encode() if fault == "zip-comment" else b"", encrypted=fault != "plaintext")
    result = run(pack, artifact)
    assert result.returncode == 1, result.stdout + result.stderr
    assert reason in result.stdout, result.stdout
    assert email not in result.stdout
