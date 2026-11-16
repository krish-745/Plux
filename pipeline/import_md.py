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

MARK = re.compile(r"^<!-- page (\d+) -->\s*$", re.M)


def page(n):
    """Datalab's 0-based paginate delimiter, which clean.py and qc_ocr.py split on."""
    return "{%d}" % n + "-" * 48


def to_datalab(md):
    """Drop the header before the first page marker (title and Source: line, which hold original paths)
    and turn <!-- page N --> into Datalab's 0-based {N-1}---- delimiter, so clean.py and qc_ocr.py read it as is."""
    m = MARK.search(md)
    body = md[m.start():] if m else md
    return MARK.sub(lambda m: page(int(m.group(1)) - 1), body), len(MARK.findall(body))


def pptx_text(path):
    """One page per slide: the text of every text frame and table cell."""
    from pptx import Presentation
    out = []
    for n, s in enumerate(Presentation(path).slides):
        lines = []
        for sh in s.shapes:
            if sh.has_text_frame:
                lines.append(sh.text_frame.text)
            if getattr(sh, "has_table", False) and sh.has_table:
                lines += [" | ".join(c.text for c in row.cells) for row in sh.table.rows]
        out.append(page(n) + "\n\n" + "\n".join(lines))
    return "\n\n".join(out), len(out)


def docx_text(path):
    """One page: paragraphs, then tables as | rows (docx has no fixed pages)."""
    from docx import Document
    d = Document(path)
    lines = [p.text for p in d.paragraphs] + [" | ".join(c.text for c in row.cells) for t in d.tables for row in t.rows]
    return page(0) + "\n\n" + "\n".join(lines), 1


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
