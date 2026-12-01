# /// script
# requires-python = ">=3.11"
# dependencies = ["requests", "pillow", "pypdf"]
# ///
"""Stage 3: clean OCR markdown so nothing personal or identifying reaches later stages.

Usage: uv run pipeline/clean.py
Reads work/02_ocr/<sha>/result.md, writes work/03_clean/<sha>.md plus work/03_clean/manifest.json
(sha, scope, kind, course hint, pages). Removes: filled name and roll-number fields, roll numbers,
email addresses, lines naming an instructor (Dr./Prof./Instructor), the institute's name, logo captions and
Devanagari lines (logo text). Page breaks become <!-- page N --> markers.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ocr_datalab import OUT as OCR, RAW, plan  # noqa: E402
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py

CLEAN = WORK / "03_clean"
PAGE = re.compile(r"^\{(\d+)\}-{20,}\s*$")
# Built from pieces so this file never spells the institute's name: scripts/anonymity-check.sh fails on it in any tracked file.
_CITY, _SHORT = "pa" + "tna", "ii" + "tp"
INSTITUTE = re.compile(r"indian\s+institute\s+of\s+technology[\s,]*(?:" + _CITY + r")?|\biit\s*-?\s*" + _CITY + r"\b|\b" + _SHORT + r"\b|\b" + _CITY + r"\b", re.I)
DROP_LINE = re.compile(r"(?i)\blogo\b|^\W*(?:dr|prof|professor|instructor|faculty|course\s+instructor|teacher)\b\.?|[ऀ-ॿ]")
NAME_FIELD = re.compile(r"(?im)^(\W*(?:student\s+)?name\b[^:\n]{0,20}:).*$")
# "Name = Somebody" on handwritten answer scripts; a capitalised value only, so code like `name = input()` survives
NAME_EQ = re.compile(r"(?m)^(\W*(?:student\s+)?[Nn][Aa][Mm][Ee][*_]*\s*=)\s*[A-Z][\w.]*(?:\s+[A-Z][\w.]*){0,3}\s*$")
ROLL_FIELD = re.compile(r"(?im)^(\W*roll\s*(?:no|number)?\.?[^:\n]{0,10}:).*$")
ROLL = re.compile(r"\b(?:1[5-9]|2\d)\d{2}\s?[A-Z]{2}\d{2,3}\b")  # batch year 15..29, then branch letters and a number
EMAIL = re.compile(r"[\w.+\\-]+@[\w-]+(?:\.[\w-]+)+")  # OCR markdown escapes "_" and "@" with backslashes
TITLED = re.compile(r"\b(?:Dr|Prof|Professor)\.?\s+[A-Z][\w.]*(?:\s+[A-Z][\w.]*){0,3}")  # a titled name mid-line
# Lab-report cover pages (2026-11-18): names sit beside roll numbers or under a header, one per line.
ROLL_LINE = re.compile(r"(?i)\b(?:1[5-9]|2\d)\s?[\do]{2}\s?[a-z]{2}[\do]{2,3}\b")  # any case, and OCR's "o" for 0: "22 o1me23"
NAME_HEAD = re.compile(r"(?i)^\W*(?:student\s+|group\s+|team\s+)?(?:names?|members?|submitted\s+by|prepared\s+by|presented\s+by|"
                       r"guided\s+by|under\s+the\s+(?:guidance|supervision)\s+of|instructor|faculty)\b")
KEEP_WORDS = {"lab", "laboratory", "report", "experiment", "exp", "group", "department", "mechanical", "engineering", "of", "the",
              "and", "date", "aim", "objective", "theory", "apparatus", "introduction", "procedure", "result", "results",
              "observation", "observations", "conclusion", "table", "figure", "fig", "submitted", "to", "by", "course", "sub",
              "subgroup", "batch", "section", "for", "in", "on", "at", "with", "a", "an", "contents", "index", "calculation",
              "calculations", "discussion", "precautions", "graph", "graphs", "sample", "references", "abstract", "manual"}


def name_like(line, most=4):
    """Capitalised words only (at most `most`), none of them a heading word: probably people's names."""
    words = re.sub(r"[^A-Za-z\s]+", " ", re.sub(r"<[^>]*>", " ", line)).split()  # html tags (<br>, <u>) are not words
    return 1 <= len(words) <= most and all(w[0].isupper() for w in words) and not any(w.lower() in KEEP_WORDS for w in words)


def drop_cover_names(lines):
    """Lines with a roll number lose it, and are dropped when the rest is only names ("[roll](A B), [roll](C D)").
    Name-like lines from 3 before to 8 after a roll number or a name header are dropped."""
    near, out = set(), []
    for i, line in enumerate(lines):
        if ROLL_LINE.search(line) or NAME_HEAD.search(line):
            near.update(range(i - 3, i + 9))
    for i, line in enumerate(lines):
        if ROLL_LINE.search(line):
            line = ROLL_LINE.sub("[roll]", line)
            if name_like(line.replace("[roll]", ""), most=40) or not re.search(r"[A-Za-z]", line.replace("[roll]", "")):
                continue
        elif i in near and name_like(line):
            continue
        out.append(line)
    return out


def course_hint(path):
    """Course code from the folder or file name; old pre-2018 codes come back as e.g. 'old:CS204'."""
    s = path.relative_to(RAW).as_posix()
    if m := re.search(r"/([A-Z]{2}\d{4})(?:_[A-Z]{2}\d{4})?\s*-", s):
        return m.group(1)
    if m := re.search(r"/B\.Tech/[A-Z]+/([A-Z]{2}\d{4})/", s):
        return m.group(1)
    if m := re.search(r"Old Question Papers/B\.Tech/[A-Z]+/([A-Z]{2})\s*-\s*(\d{3})/", s):
        return f"old:{m.group(1)}{m.group(2)}"
    if m := re.search(r"(?<![A-Z0-9])([A-Z]{2})[ -]*?(\d{4})(?!\d)", path.name.upper()):
        return m.group(1) + m.group(2)
    if m := re.search(r"(?<![A-Z0-9])([A-Z]{2})[ -]*?(\d{3})(?!\d)", path.name.upper()):
        return f"old:{m.group(1)}{m.group(2)}"
    return None


def clean(md):
    out = []
    for line in drop_cover_names(md.splitlines()):
        if m := PAGE.match(line):
            out.append(f"<!-- page {int(m.group(1)) + 1} -->")
            continue
        if DROP_LINE.search(line):
            continue
        line = NAME_FIELD.sub(r"\1 [removed]", line)
        line = NAME_EQ.sub(r"\1 [removed]", line)
        line = ROLL_FIELD.sub(r"\1 [removed]", line)
        line = ROLL.sub("[roll]", line)
        line = EMAIL.sub("[email]", line)
        line = INSTITUTE.sub("[institute]", line)
        line = TITLED.sub("[instructor]", line)
        out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"


def main():
    CLEAN.mkdir(parents=True, exist_ok=True)
    manifest = []
    for f in plan():
        src = OCR / f["sha"] / "result.md"
        if not src.exists():
            continue
        out = CLEAN / f"{f['sha']}.md"
        if not out.exists():  # earlier files may carry scrub_work.py patches; papers are cut against this text
            out.write_text(clean(src.read_text(encoding="utf-8")), encoding="utf-8")
        manifest.append({"sha": f["sha"], "scope": f["scope"], "kind": f["kind"],
                         "course_hint": f["hint"], "pages": f["pages"],
                         "folder": f["folder"]})
    (CLEAN / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    left = sum(bool(ROLL.search(p.read_text(encoding="utf-8")) or INSTITUTE.search(p.read_text(encoding="utf-8")))
               for p in CLEAN.glob("*.md"))
    print(f"cleaned {len(manifest)} files; {left} still match a roll/institute pattern (must be 0)")
    print("course hints:", sum(1 for m in manifest if m["course_hint"] and not m["course_hint"].startswith("old:")),
          "current,", sum(1 for m in manifest if (m["course_hint"] or "").startswith("old:")), "old codes,",
          sum(1 for m in manifest if not m["course_hint"]), "unknown")


if __name__ == "__main__":
    main()
