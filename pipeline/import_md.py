# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf", "python-pptx", "python-docx"]
# ///
"""Bring text that needs no OCR into work/<graph>/02_ocr/, free: chandra .md files already in the raw folder,
and docx/pptx files read locally.

Usage: FUNDA_GRAPH=me uv run pipeline/import_md.py
For every plan() entry with an "md" text (an in-scope .md file, or an original whose .md the catalogue names
as its source_path), or a docx/pptx original, it writes 02_ocr/<sha>/result.md in Datalab's shape, a stub
result.json, and a ledger row with cost 0. Files already in 02_ocr/ are never touched, so it is safe to re-run.
"""
import json, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ocr_datalab import LOCAL, OUT, plan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kb" / "src"))
# the local readers live in kb/src/kb/ingest/read.py, shared with live uploads
from kb.ingest.read import MARK, docx_text, page, pptx_text, to_datalab  # noqa: E402,F401


def main():
    done, failed = 0, 0
    for f in plan():
        ext = f["path"].suffix.lower()
        if ("md" not in f and ext not in LOCAL) or (OUT / f["sha"] / "result.md").exists():
            continue
        try:
            if "md" in f:
                text, n, src = *to_datalab(f["md"].read_text(encoding="utf-8")), "chandra .md in the raw folder"
            else:
                text, n, src = *(pptx_text if ext == ".pptx" else docx_text)(f["path"]), f"{ext[1:]} read locally"
        except Exception as e:  # one damaged file must not stop the batch
            print(f"FAIL {f['sha'][:12]} {ext}: {e}")
            failed += 1
            continue
        d = OUT / f["sha"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "result.md").write_text(text, encoding="utf-8")
        (d / "result.json").write_text(json.dumps({"page_count": n, "source": src}), encoding="utf-8")
        with open(OUT / "ledger.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"sha": f["sha"], "scope": f["scope"], "kind": f["kind"], "mode": "import", "pages": n,
                                 "quality": None, "cost_usd": 0.0, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        done += 1
    print(f"imported {done} files, {failed} failed")


if __name__ == "__main__":
    main()
