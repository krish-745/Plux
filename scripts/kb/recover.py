"""Add text for seed items that the scrape folders lack but the original archives hold.

Usage: python scripts/kb/recover.py --zip <archive.zip> --hits <json sha->member> [--zip ... --hits ...] --out <external dir>
Member names are used only to read the file. They are never written (they can hold slugs and paths).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from relevant import GRAPHS, git_json  # noqa: E402
from scrub import Scrubber  # noqa: E402

MAX = 40 * 2**20


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(); self.o, self.skip = [], 0
    def handle_starttag(self, t, a):
        self.skip += t in ("script", "style", "nav")
    def handle_endtag(self, t):
        self.skip -= (t in ("script", "style", "nav") and self.skip > 0)
    def handle_data(self, d):
        if not self.skip: self.o.append(d)


def to_text(name: str, data: bytes) -> str:
    ext = name.rsplit(".", 1)[-1].lower()
    if ext == "pdf":
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as t:
            t.write(data); p = t.name
        try:
            r = subprocess.run(["pdftotext", "-q", "-enc", "UTF-8", p, "-"], capture_output=True, timeout=120)
            s = r.stdout.decode("utf8", "replace")
        except Exception:
            s = ""
        finally:
            Path(p).unlink(missing_ok=True)
        s = re.sub(r"(\w)-\n(\w)", r"\1\2", s)
    elif ext in ("html", "htm"):
        h = _Text(); h.feed(data.decode("utf8", "replace")); s = html.unescape(" ".join(h.o))
    else:
        s = data.decode("utf8", "replace")
    s = s.replace(chr(0xFFFD), "")
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", s)).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", action="append", required=True)
    ap.add_argument("--hits", action="append", required=True)
    ap.add_argument("--seed-ref", default="origin/v2-final")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    meta = {}
    for g in GRAPHS:
        for d in git_json(a.seed_ref, f"seed_data/kg/{g}/documents.json"):
            meta[d["sha256"]] = {"title": d["title"], "doc_type": d["doc_type"], "licence": None, "nc": None, "url": None}
        for r in git_json(a.seed_ref, f"seed_data/kg/{g}/kg_resources.json"):
            m = meta.setdefault(r.get("sha256"), {"title": r["name"], "doc_type": r["role"]})
            m.update({"licence": r.get("licence"), "nc": bool(r.get("nc")), "url": r.get("url")})
    sc = Scrubber()
    a.out.mkdir(parents=True, exist_ok=True)
    st: Counter = Counter()
    n, size, fh = 0, 0, None
    for zpath, hpath in zip(a.zip, a.hits):
        zf = zipfile.ZipFile(zpath)
        for sha, member in sorted(json.load(open(hpath)).items()):
            text = to_text(member, zf.read(member))
            text = sc.scrub(text)
            if len(text) < 200:
                st["skip_short_or_scan"] += 1; continue
            m = meta.get(sha, {})
            lic = m.get("licence")
            row = {"doc_id": sha[:16], "source": "recovered", "title": sc.scrub(m.get("title") or ""), "kind": "text",
                   "doc_type": m.get("doc_type"), "licence_id": lic or "unverified", "nc": bool(m.get("nc")),
                   "status": "ship_nc" if m.get("nc") else ("ship" if lic else "unverified"),
                   "url": m.get("url"), "sha256": sha, "text": text}
            line = json.dumps(row, ensure_ascii=False) + "\n"
            if fh is None or size + len(line.encode()) > MAX:
                if fh: fh.close()
                fh = open(a.out / f"recovered-{n:03d}.jsonl", "w", encoding="utf8", newline="\n"); n += 1; size = 0
            fh.write(line); size += len(line.encode()); st[row["status"]] += 1
    if fh: fh.close()
    print(dict(st), dict(sc.counts))


if __name__ == "__main__":
    main()
