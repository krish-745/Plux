"""Add sha256 hashes to prototype/api/requirements.lock without changing any version.

Build-time step (not run in the image). For each `name==version` line it asks the PyPI JSON API
for every file that version ships (all wheels and the sdist, every platform) and writes:

    name==version \
        --hash=sha256:<digest> \
        --hash=sha256:<digest>

Comment and blank lines are kept as they are. Usage:
    python prototype/api/scripts/lock_hashes.py [path/to/requirements.lock]
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

PYPI = "https://pypi.org/pypi/{name}/{version}/json"
PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s\#;]+)\s*$")
DEFAULT = Path(__file__).resolve().parent.parent / "requirements.lock"


def digests(name: str, version: str) -> list[str]:
    req = urllib.request.Request(PYPI.format(name=name, version=version), headers={"User-Agent": "lock-hashes"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)
    files = data.get("urls") or []
    if not files:
        raise SystemExit(f"{name}=={version}: PyPI lists no files")
    return sorted({f["digests"]["sha256"] for f in files})


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    out: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            out.append(raw)
            continue
        m = PIN.match(line)
        if not m:
            raise SystemExit(f"unexpected line (expected name==version): {raw!r}")
        name, version = m.group(1), m.group(2)
        hashes = digests(name, version)
        out.append(f"{name}=={version} \\")
        for i, h in enumerate(hashes):
            tail = " \\" if i < len(hashes) - 1 else ""
            out.append(f"    --hash=sha256:{h}{tail}")
        print(f"{name}=={version}: {len(hashes)} files", file=sys.stderr)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
