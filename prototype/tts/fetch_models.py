"""Build-time only (the tts service, §5.20; copied from voice/): fetch every file in models.lock at its pinned revision and check its SHA-256. A mismatch fails
the build (v2 test 9). The running container never downloads anything (HF_HUB_OFFLINE=1)."""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path


def main(lock: str, dest: str) -> int:
    out = Path(dest)
    for line in Path(lock).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        repo, rev, path, sha = line.split()
        target = out / repo / path  # two repos here, so each keeps its own folder
        target.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://huggingface.co/{repo}/resolve/{rev}/{path}"
        h = hashlib.sha256()
        with urllib.request.urlopen(url) as r, open(target, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                h.update(chunk)
                f.write(chunk)
        if h.hexdigest() != sha:
            print(f"SHA-256 mismatch for {path}: {h.hexdigest()} != {sha}", file=sys.stderr)
            return 1
        print(f"ok {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
