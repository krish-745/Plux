"""Build or check data/knowledge_base/.

  python scripts/build_knowledge_base.py --check [--refs REF[:PREFIX] ...]
      No raw folders needed. Verifies the folder against the seed on each git ref, checks encoding,
      JSONL integrity, shard sizes, forbidden strings, and that finalize has nothing left to change.
  python scripts/build_knowledge_base.py --build --ext-dir DIR --int-dir DIR --rules-md FILE [--held-dir DIR]
      Rebuilds every part, in order, from the raw collection.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KB = ROOT / "data" / "knowledge_base"
K = ROOT / "scripts" / "kb"
DEFAULT_REFS = ["origin/v2-final", "origin/wbs/6.4-unified-backend"]
REQUIRED = ["README.md", "academic_rules.md","courses.csv"]
FORBIDDEN = [re.compile(p) for p in (r"/(?:Users|home)/", r"[A-Za-z0-9._+-]+@[A-Za-z][A-Za-z0-9-]*(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}",
                                     r"\b(?:1[5-9]|2[0-9])\d{2}[A-Z]{2}\d{2,3}\b", "�")]


def run(*cmd) -> int:
    print("$", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([sys.executable, *map(str, cmd)], cwd=ROOT).returncode


def check(refs: list[str]) -> int:
    bad = 0
    for f in REQUIRED:
        if not (KB / f).is_file():
            print("MISSING", f); bad += 1
    for f in KB.rglob("*"):
        if not f.is_file():
            continue
        if f.suffix not in (".jsonl", ".csv", ".md"):
            print("NOT TEXT", f.name); bad += 1; continue
        if f.stat().st_size > 40 * 2**20 and f.suffix == ".jsonl":
            print("SHARD OVER 40 MB", f.name); bad += 1
        t = f.read_text(encoding="utf8")
        for rx in FORBIDDEN:
            if rx.search(t):
                print("FORBIDDEN", rx.pattern[:20], f.name); bad += 1
    bad += run(K / "finalize.py", KB, "--check") != 0
    bad += run(K / "verify.py", KB, *refs) != 0
    print("KNOWLEDGE BASE CHECK:", "FAIL" if bad else "OK")
    return 1 if bad else 0


def build(a) -> int:
    LR = KB / "learning_resources"
    steps = [
        (K / "rules.py", "--rules-md", a.rules_md, "--out", KB),
        (K / "courses.py", "--out", KB),
        (K / "internal_ocr.py", "--int-dir", a.int_dir, "--out", LR / "internal_ocr", "--held-dir", a.held_dir),
        (K / "external_text.py", "--ext-dir", a.ext_dir, "--out", LR / "external"),
        (K / "external_pdf.py", "--ext-dir", a.ext_dir, "--out", LR / "external"),
        (K / "catalogue.py", "--ext-dir", a.ext_dir, "--out", KB),
        (K / "finalize.py", KB),
        (K / "catalogue.py", "--ext-dir", a.ext_dir, "--out", KB),
        (K / "finalize.py", KB),
    ]
    for s in steps:
        if run(*s):
            return 1
    print("Recovered-text step (recover.py) needs the original archives; run it by hand if you have them.")
    return check(a.refs)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--build", action="store_true")
    ap.add_argument("--refs", nargs="*", default=DEFAULT_REFS)
    ap.add_argument("--ext-dir"); ap.add_argument("--int-dir"); ap.add_argument("--rules-md")
    ap.add_argument("--held-dir", default=str(ROOT / ".kb-held"))
    a = ap.parse_args()
    if a.build and not (a.ext_dir and a.int_dir and a.rules_md):
        ap.error("--build needs --ext-dir, --int-dir and --rules-md")
    sys.exit(check(a.refs) if a.check else build(a))
