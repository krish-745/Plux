# /// script
# requires-python = ">=3.11"
# dependencies = ["requests", "pillow", "pypdf"]
# ///
"""Score every OCR result in work/02_ocr/ and flag the ones a person should look at.

Usage: uv run pipeline/qc_ocr.py
Writes work/02_ocr/qc.json (one row per file) and prints the flagged files.
Flags: page count differs from the source, empty pages, garbled text, repeated lines
(a vision model stuck in a loop), papers with no question numbering, and personal data
(filled-in name fields or roll numbers) that the clean stage must remove.
"""
import json, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ocr_datalab import OUT, RAW, plan  # noqa: E402

PAGE_SPLIT = re.compile(r"^\{\d+\}-{20,}\s*$", re.M)  # Datalab's paginate delimiter
WORD = re.compile(r"[A-Za-z]{3,}")
REAL_WORD = re.compile(r"^[A-Za-z]*[aeiouyAEIOUY][A-Za-z]*$")
QNUM = re.compile(r"(?im)^[\s#*-]*(?:Q\.?\s*\(?[\dIVX]+|Question\s*\d+|\d{1,2}\s*[.)]|\(\s*(?:[a-h]|[ivx]+)\s*\))")
TABLE_RULE = re.compile(r"^[|:\-\s]+$")  # markdown table borders repeat legitimately
ROLL = re.compile(r"\b(?:1[5-9]|2\d)\d{2}\s?[A-Z]{2}\d{2,3}\b")  # batch year, branch letters, number
FILLED_NAME = re.compile(r"(?im)^\W*name\b[^:\n]*:\s*[A-Za-z]{2,}")


def score(f):
    d = OUT / f["sha"]
    md = (d / "result.md").read_text(encoding="utf-8")
    res = json.loads((d / "result.json").read_text(encoding="utf-8"))
    pages = [p for p in PAGE_SPLIT.split(md) if p is not None][1:] or [md]
    lens = [len(p.strip()) for p in pages]
    words = WORD.findall(md)
    lines = [l.strip() for l in md.splitlines() if len(l.strip()) > 20 and not TABLE_RULE.match(l.strip())
             and not l.strip().startswith("|")]
    top_repeat = Counter(lines).most_common(1)[0][1] if lines else 0
    flags = []
    if res.get("page_count") and f["pages"] and res["page_count"] != f["pages"]:
        flags.append(f"pages {res['page_count']} vs source {f['pages']}")
    empty = sum(n < 40 for n in lens)
    if empty and empty / len(lens) > 0.2:
        flags.append(f"{empty}/{len(lens)} pages nearly empty")
    real = sum(bool(REAL_WORD.match(w)) for w in words) / max(len(words), 1)
    if real < 0.85:
        flags.append(f"garbled ({real:.0%} real-looking words)")
    if top_repeat >= 8:
        flags.append(f"one line repeated {top_repeat}x")
    if f["kind"] == "assessment" and len(QNUM.findall(md)) < 2:
        flags.append("no question numbering found")
    q = res.get("parse_quality_score")
    if q is not None and q < 3:
        flags.append(f"Datalab quality {q}")
    pii = len(ROLL.findall(md)) + len(FILLED_NAME.findall(md))
    return {"sha": f["sha"], "where": f["path"].relative_to(RAW).parts[-2], "scope": f["scope"], "kind": f["kind"],
            "pages": res.get("page_count"), "chars_per_page": sum(lens) // max(len(lens), 1),
            "real_words": round(real, 3), "datalab_quality": q, "pii_hits": pii, "flags": flags}


def main():
    rows = [score(f) for f in plan() if (OUT / f["sha"] / "result.md").exists()]
    (OUT / "qc.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    flagged = [r for r in rows if r["flags"]]
    print(f"{len(rows)} files checked, {len(flagged)} flagged, {sum(r['pii_hits'] > 0 for r in rows)} with personal data hits")
    for r in sorted(flagged, key=lambda r: -len(r["flags"])):
        print(f"{r['sha'][:12]} {r['scope']:6} {r['kind']:10} {r['pages']:>4}p  {r['where'][:40]:40}  {'; '.join(r['flags'])}")


if __name__ == "__main__":
    main()
