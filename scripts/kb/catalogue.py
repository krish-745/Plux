"""Seed lecture notes, plus a private resource catalogue (.kb-work/, not shipped) that verify.py reads.

Usage: python scripts/kb/catalogue.py --ext-dir <dir> --out data/knowledge_base
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
from relevant import GRAPHS, ROOT, git_json, norm_url  # noqa: E402
from scrub import Scrubber  # noqa: E402

MAX = 40 * 2**20
COLS = ["resource_id", "graph", "name", "role", "url", "host", "licence", "nc", "attribution",
        "in_corpus", "corpus_status", "text_shipped", "rights_disposition"]


def jl(p: Path):
    if not p.exists():
        return
    for line in p.open(encoding="utf8"):
        if line.strip():
            try:
                yield json.loads(line)
            except ValueError:
                pass


def shipped_shas(out: Path) -> set[str]:
    s: set[str] = set()
    for f in (out / "learning_resources").rglob("*.jsonl"):
        for r in jl(f):
            if r.get("sha256"):
                s.add(r["sha256"])
    return s


def catalogue(ext: Path, seed_ref: str, out: Path, work: Path | None = None) -> Counter:
    by_sha, by_url = {}, {}
    for r in jl(ext / "manifest.jsonl"):
        by_sha[r.get("sha256")] = r.get("status")
        if r.get("url"):
            by_url[norm_url(r["url"])] = r.get("status")
    for f in (ext / "links").glob("*.jsonl"):
        for r in jl(f):
            if r.get("url"):
                by_url.setdefault(norm_url(r["url"]), "link")
    for r in jl(ext / "deep-goals-v6" / "manifest.jsonl"):
        if r.get("sha256"):
            by_sha.setdefault(r["sha256"], r.get("status") or "ship")
    try:
        rights = git_json(seed_ref, "kg/cs/ext/resource_rights.json")
    except Exception:
        rights = {}
    shipped = shipped_shas(out)
    sc = Scrubber()
    st: Counter = Counter()
    with ((work or out) / "resources_catalogue.csv").open("w", encoding="utf8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        for g in GRAPHS:
            for r in git_json(seed_ref, f"seed_data/kg/{g}/kg_resources.json"):
                status = by_sha.get(r.get("sha256")) or by_url.get(norm_url(r.get("url"))) or "not_in_corpus"
                st[status] += 1
                w.writerow({
                    "resource_id": r["id"], "graph": g, "name": sc.scrub(r.get("name") or ""), "role": r.get("role") or "",
                    "url": r.get("url") or "", "host": urlparse(r.get("url") or "").netloc, "licence": r.get("licence") or "",
                    "nc": bool(r.get("nc")), "attribution": sc.scrub(r.get("attribution") or ""),
                    "in_corpus": status != "not_in_corpus", "corpus_status": status,
                    "text_shipped": (r.get("sha256") in shipped) if shipped else "",
                    "rights_disposition": (rights.get(r["id"]) or {}).get("disposition", ""),
                })
    st["rows"] = sum(st.values())
    return st


def notes(seed_ref: str, out: Path) -> Counter:
    d = out / "learning_resources" / "lecture_notes"
    d.mkdir(parents=True, exist_ok=True)
    sc = Scrubber(internal=True)
    st: Counter = Counter()
    for g in GRAPHS:
        for fname, kind in (("kg_notes.json", "note"), ("kg_note_parts.json", "note_part")):
            try:
                data = git_json(seed_ref, f"seed_data/kg/{g}/{fname}")
            except Exception:
                continue
            if not data:
                continue
            n, size, fh = 0, 0, None
            for r in data:
                text = sc.scrub(r.get("note_text") or r.get("text") or "")
                if len(text.strip()) < 50:
                    st["skip_short"] += 1
                    continue
                row = {"doc_id": r["id"], "graph": g, "kind": kind, "title": sc.scrub(r.get("name") or ""),
                       "pages": r.get("pages"), "sha256": r.get("sha256"), "source": "internal-notes",
                       "licence_id": "not-published", "status": "internal", "nc": False, "url": None, "text": text}
                line = json.dumps(row, ensure_ascii=False) + "\n"
                if fh is None or size + len(line.encode()) > MAX:
                    if fh:
                        fh.close()
                    fh = open(d / f"seed_{kind}s-{g}-{n:03d}.jsonl", "w", encoding="utf8", newline="\n")
                    n += 1
                    size = 0
                fh.write(line)
                size += len(line.encode())
                st[f"{g}_{kind}"] += 1
            if fh:
                fh.close()
    for k, v in sc.counts.items():
        st["scrub_" + k] = v
    return st


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext-dir", required=True)
    ap.add_argument("--seed-ref", default="origin/v2-final")
    ap.add_argument("--out", required=True)
    ap.add_argument("--work", default=str(ROOT / ".kb-work"), help="private folder for the resource catalogue (checks only, not shipped)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    Path(a.work).mkdir(parents=True, exist_ok=True)
    print("notes", dict(notes(a.seed_ref, out)))
    print("catalogue (rerun after external text/pdf for text_shipped)", dict(catalogue(Path(a.ext_dir), a.seed_ref, out, Path(a.work))))
