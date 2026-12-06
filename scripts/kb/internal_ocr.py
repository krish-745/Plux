"""Internal OCR text, trimmed to courses in the KG, scrubbed, written as JSONL shards.

Usage: python scripts/kb/internal_ocr.py --int-dir <dir> --out data/knowledge_base/learning_resources/internal_ocr --held-dir <dir>
Past-paper text (pyq, solutions) goes to --held-dir, outside the submission, until the owner decides.
No path, filename or original path is ever written.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from relevant import GRAPHS, git_json  # noqa: E402
from scrub import Scrubber, load_code_map  # noqa: E402

DEPTS = {"CS", "ME", "HS", "MA", "PH", "CH", "CE", "EE"}
HOLD = {"pyq", "solutions", "books"}  # books: third-party copyright, never ship
MAX = 40 * 2**20


def read(p: str) -> str:
    p = os.path.abspath(p)
    try:
        return open(p, encoding="utf8", errors="replace").read()
    except OSError:
        return open("\\\\?\\" + p, encoding="utf8", errors="replace").read()


class Shards:
    def __init__(self, d: Path, prefix: str):
        d.mkdir(parents=True, exist_ok=True)
        self.d, self.prefix, self.n, self.size, self.fh = d, prefix, 0, 0, None

    def write(self, obj: dict):
        line = json.dumps(obj, ensure_ascii=False) + "\n"
        if self.fh is None or self.size + len(line.encode()) > MAX:
            if self.fh:
                self.fh.close()
            self.fh = open(self.d / f"{self.prefix}-{self.n:03d}.jsonl", "w", encoding="utf8", newline="\n")
            self.n += 1
            self.size = 0
        self.fh.write(line)
        self.size += len(line.encode())

    def close(self):
        if self.fh:
            self.fh.close()


def run(int_dir: Path, seed_ref: str, out: Path, held: Path) -> Counter:
    cmap = load_code_map()
    kg_codes = {c.get("course_code") or c["id"] for g in GRAPHS for c in git_json(seed_ref, f"seed_data/kg/{g}/kg_courses.json")}
    sc = Scrubber(internal=True, code_map=cmap)
    rows = list(csv.DictReader((int_dir / "catalog.csv").open(encoding="utf8", newline="")))
    st: Counter = Counter()
    keep: dict[str, Shards] = {}
    hold: dict[str, Shards] = {}
    covered = set()
    for r in rows:
        if r["type"] != "ocr":
            continue
        if r["dept"] not in DEPTS:
            st["skip_dept"] += 1; continue
        pl = (r["path"] + r["original_path"]).lower()
        if "student-work" in pl or "class-notes" in pl:
            st["skip_student"] += 1; continue
        if r["course_code"] == "ME3101" and r["ocr_kind"] == "misc":
            st["skip_dataset_ocr"] += 1; continue
        x = cmap.get(r["course_code"].replace(" ", "").upper())
        if not x or x not in kg_codes:
            st["skip_unmapped"] += 1; continue
        text = sc.scrub(read(str(int_dir / r["path"])))
        if len(text.strip()) < 80:
            st["skip_short"] += 1; continue
        kind = r["ocr_kind"] or "misc"
        row = {"doc_id": r["sha256_12"], "course_code": x, "dept": r["dept"], "course_name": sc.scrub(r["course_name"]),
               "ocr_kind": kind, "source": "internal", "licence_id": "not-published", "status": "internal",
               "nc": False, "url": None, "sha256": r["sha256_12"], "text": text}
        if kind in HOLD:
            hold.setdefault(kind, Shards(held, f"held-{kind}")).write(row); st["held_" + kind] += 1
        else:
            keep.setdefault(kind, Shards(out, f"internal_ocr-{kind}")).write(row); st["kept_" + kind] += 1
            covered.add(x)
    for s in [*keep.values(), *hold.values()]:
        s.close()
    st["courses_covered"] = len(covered)
    for k, v in sc.counts.items():
        st["scrub_" + k] = v
    return st


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--int-dir", required=True)
    ap.add_argument("--seed-ref", default="origin/v2-final")
    ap.add_argument("--out", required=True)
    ap.add_argument("--held-dir", required=True)
    a = ap.parse_args()
    print(dict(run(Path(a.int_dir), a.seed_ref, Path(a.out), Path(a.held_dir))))
