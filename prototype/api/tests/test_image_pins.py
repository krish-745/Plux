"""T157 part a: the submitted API image installs only hashed wheels, LiteLLM is pinned, and tracing is off.
No database, no Docker. A changed wheel failing the build is shown by test_changed_wheel_fails_the_install,
which runs pip itself against a throwaway local wheel."""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest

API = Path(__file__).resolve().parent.parent
PROTO = API.parent
ROOT = PROTO.parent
LOCK = (API / "requirements.lock").read_text(encoding="utf-8")
DOCKERFILE = (API / "Dockerfile").read_text(encoding="utf-8")


def _name(raw: str) -> str:
    return re.sub(r"[-_.]+", "-", raw).lower()


def test_the_only_unconditional_install_is_the_hashed_lock():
    installs = [line.strip() for line in DOCKERFILE.splitlines() if re.match(r"\s*RUN\b.*\bpip install\b", line)]
    unconditional = [line for line in installs if not line.startswith("RUN if ")]
    assert unconditional == ["RUN pip install --require-hashes -r /tmp/requirements.lock"], unconditional
    assert "requirements.lock" in DOCKERFILE and "--no-deps" not in DOCKERFILE  # a lock with its deps resolved, not skipped


def test_image_turns_litellm_telemetry_off():
    assert re.search(r"LITELLM_TELEMETRY_GROUPS=(\s|$)", DOCKERFILE), "04g section 4: an empty LITELLM_TELEMETRY_GROUPS"
    assert "LITELLM_LOCAL_MODEL_COST_MAP=True" in DOCKERFILE


def test_langfuse_is_gated_and_absent_from_the_lock():
    assert "ARG TRACING=0" in DOCKERFILE
    gated = [line for line in DOCKERFILE.splitlines() if "langfuse" in line.lower() and not line.lstrip().startswith("#")]
    assert gated and all(line.startswith('RUN if [ "$TRACING" = "1" ]') for line in gated), gated
    assert not re.search(r"^(langfuse|opentelemetry-exporter-otlp)\b", LOCK, re.M | re.I), "the lock must not carry tracing"


def test_submitted_compose_has_tracing_off():
    compose = (PROTO / "compose.yaml").read_text(encoding="utf-8")
    assert "FUNDA_TRACING: ${FUNDA_TRACING:-off}" in compose
    assert not re.search(r"^\s*TRACING\s*:", compose, re.M), "compose.yaml must not set the TRACING build arg"
    assert "LANGFUSE" not in compose
    up = (PROTO / "up.sh").read_text(encoding="utf-8")
    assert "compose.tracing" not in up


def test_langfuse_is_an_extra_not_a_dependency():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert not any(_name(re.split(r"[<>=!~ \[;]", d)[0]) == "langfuse" for d in project["dependencies"])


def test_lock_covers_every_declared_dependency():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    declared = [*project["dependencies"],
                *(line.split("#")[0].strip() for line in (API / "requirements.txt").read_text(encoding="utf-8").splitlines())]
    locked = {_name(m) for m in re.findall(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==", LOCK, re.M)}
    wanted = {_name(re.split(r"[<>=!~ \[;]", d)[0]) for d in declared if d.strip()}
    assert wanted - locked == set(), f"in pyproject or requirements.txt but not in the lock: {sorted(wanted - locked)}"


def test_changed_wheel_fails_the_install(tmp_path):
    """The mechanism the Dockerfile relies on: pip --require-hashes refuses a wheel whose bytes differ from the lock."""
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    wheel = wheels / "funda_pin_probe-1.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as z:
        z.writestr("funda_pin_probe/__init__.py", "")
        z.writestr("funda_pin_probe-1.0.dist-info/METADATA", "Metadata-Version: 2.1\nName: funda-pin-probe\nVersion: 1.0\n")
        z.writestr("funda_pin_probe-1.0.dist-info/WHEEL",
                   "Wheel-Version: 1.0\nGenerator: probe\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
        z.writestr("funda_pin_probe-1.0.dist-info/RECORD", "")
    good = hashlib.sha256(wheel.read_bytes()).hexdigest()

    def install(digest: str) -> subprocess.CompletedProcess:
        lock = tmp_path / f"lock-{digest[:4]}.txt"
        lock.write_text(f"funda-pin-probe==1.0 --hash=sha256:{digest}\n", encoding="utf-8")
        return subprocess.run([sys.executable, "-m", "pip", "install", "--dry-run", "--no-index", "--no-deps",
                               "--find-links", str(wheels), "--require-hashes", "-r", str(lock)],
                              capture_output=True, text=True, timeout=120)

    ok = install(good)
    if ok.returncode != 0 and "No matching distribution" in ok.stderr:
        pytest.skip("pip in this environment cannot resolve the local probe wheel")
    assert ok.returncode == 0, ok.stderr
    bad = install("0" * 64)
    assert bad.returncode != 0 and "HASHES" in bad.stderr.upper(), bad.stderr
