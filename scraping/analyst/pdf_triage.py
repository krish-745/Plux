"""Sort PDFs into 'good text' vs 'needs OCR'. No network. Read-only on the PDFs.

Usage: python3 -I analyst/pdf_triage.py <pdf_folder> <out.csv> [manifest.csv]

Per page:  text_ok  = enough real text, not garbled
           garbled  = text exists but is junk (bad font mapping, cid codes, private-use chars)
           scanned  = almost no text but the page holds an image (needs OCR)
           empty    = almost no text and no image (blank, or vector-drawn text)
Per file:  GOOD        no page needs OCR
           MOSTLY_GOOD up to 20% of pages need OCR (OCR just those pages)
           RAW         more than 20% of pages need OCR (OCR the whole file)
           ERROR       could not be opened (encrypted or corrupt)
"""
import csv, os, re, sys
from pypdf import PdfReader

MIN_CHARS = 50          # fewer non-space characters than this = no real text
BAD_RE = re.compile(r"\(cid:\d+\)|[�-\x00-\x08\x0b\x0c\x0e-\x1f]")

def page_class(page):
    try:
        text = page.extract_text() or ""
    except Exception:
        return "error", 0
    flat = re.sub(r"\s+", "", text)
    n = len(flat)
    if n < MIN_CHARS:
        try:
            has_img = len(page.images) > 0
        except Exception:
            has_img = False
        return ("scanned" if has_img else "empty"), n
    bad = sum(len(m) for m in BAD_RE.findall(text))
    good = sum(c.isalnum() or c in ".,;:()-%/&+'\"" for c in flat)
    if bad / n > 0.05 or good / n < 0.6:
        return "garbled", n
    return "text_ok", n

def triage(path):
    r = PdfReader(path)
    if r.is_encrypted:
        try:
            r.decrypt("")
        except Exception:
            pass
    counts = {"text_ok": 0, "garbled": 0, "scanned": 0, "empty": 0, "error": 0}
    ocr_pages, empty_pages, chars = [], [], 0
    for i, pg in enumerate(r.pages, start=1):
        c, n = page_class(pg)
        counts[c] += 1
        chars += n
        if c in ("garbled", "scanned"):
            ocr_pages.append(i)
        if c == "empty":
            empty_pages.append(i)
    pages = len(r.pages)
    pct = 100.0 * len(ocr_pages) / pages if pages else 0.0
    cls = "GOOD" if not ocr_pages else ("MOSTLY_GOOD" if pct <= 20 else "RAW")
    return pages, counts, ocr_pages, chars, pct, cls, empty_pages

def work(args):
    path, rel = args
    try:
        pages, c, ocr, chars, pct, cls, emp = triage(path)
        err = ""
    except Exception as e:
        pages, c, ocr, chars, pct, cls, emp, err = 0, {}, [], 0, 0.0, "ERROR", [], str(e)[:80]
    return {
        "file": rel, "size_bytes": os.path.getsize(path),
        "pages": pages, "text_ok": c.get("text_ok", 0), "garbled": c.get("garbled", 0),
        "scanned": c.get("scanned", 0), "empty": c.get("empty", 0),
        "pct_needing_ocr": round(pct, 1), "total_chars": chars, "class": cls,
        "ocr_pages": " ".join(map(str, ocr[:60])) + (" ..." if len(ocr) > 60 else ""),
        "empty_pages": " ".join(map(str, emp[:60])) + (" ..." if len(emp) > 60 else ""),
        "error": err}

def main():
    from concurrent.futures import ProcessPoolExecutor
    from collections import Counter
    folder, out = sys.argv[1], sys.argv[2]
    src = {}
    if len(sys.argv) > 3:
        with open(sys.argv[3], newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                src[row.get("file", "")] = row.get("url", "")
    jobs = []
    for root, _, files in os.walk(folder):
        for fn in sorted(files):
            if fn.lower().endswith(".pdf"):
                path = os.path.join(root, fn)
                jobs.append((path, os.path.relpath(path, os.path.dirname(os.path.abspath(folder)))))
    rows = []
    with ProcessPoolExecutor() as ex:
        for r in ex.map(work, jobs):
            r["source_url"] = src.get(r["file"], "")
            rows.append(r)
            print(r["class"], r["pages"], r["file"], flush=True)
    cols = ["file", "source_url"] + [k for k in rows[0] if k not in ("file", "source_url")]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader(); w.writerows(rows)
    print("SUMMARY files:", dict(Counter(r["class"] for r in rows)),
          "pages:", sum(r["pages"] for r in rows),
          "pages needing OCR:", sum(r["garbled"] + r["scanned"] for r in rows))

if __name__ == "__main__":
    main()
