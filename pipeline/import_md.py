# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf"]
# ///
"""Bring OCR text that already sits in the raw folder (chandra .md files) into work/<graph>/02_ocr/, free.

Usage: FUNDA_GRAPH=me uv run pipeline/import_md.py
For every plan() entry with an "md" text (an in-scope .md file, or an original whose .md the catalogue names
as its source_path) it writes 02_ocr/<sha>/result.md in Datalab's shape, a stub result.json, and a ledger row
with cost 0. Files already in 02_ocr/ are never touched, so it is safe to re-run.
"""
import json, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ocr_datalab import OUT, plan  # noqa: E402

MARK = re.compile(r"^<!-- page (\d+) -->\s*$", re.M)


def to_datalab(md):
    """Drop the header before the first page marker (title and Source: line, which hold original paths)
    and turn <!-- page N --> into Datalab's 0-based {N-1}---- delimiter, so clean.py and qc_ocr.py read it as is."""
    m = MARK.search(md)
    body = md[m.start():] if m else md
    return MARK.sub(lambda m: "{%d}" % (int(m.group(1)) - 1) + "-" * 48, body), len(MARK.findall(body))


def main():
    done = 0
    for f in plan():
        if "md" not in f or (OUT / f["sha"] / "result.md").exists():
            continue
        text, n = to_datalab(f["md"].read_text(encoding="utf-8"))
        d = OUT / f["sha"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "result.md").write_text(text, encoding="utf-8")
        (d / "result.json").write_text(json.dumps({"page_count": n, "source": "chandra .md in the raw folder"}), encoding="utf-8")
        with open(OUT / "ledger.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"sha": f["sha"], "scope": f["scope"], "kind": f["kind"], "mode": "import", "pages": n,
                                 "quality": None, "cost_usd": 0.0, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        done += 1
    print(f"imported {done} files")


if __name__ == "__main__":
    main()
