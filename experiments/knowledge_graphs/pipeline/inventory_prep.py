# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf"]
# ///
"""Batches for the content check of every raw file (see INVENTORY_CHECK.md).

Usage: uv run pipeline/inventory_prep.py [--doubtful]   (after pipeline/inventory.py; --doubtful skips files whose text confirms their folder)
Writes work/inventory/catalogue.txt, work/inventory/img/<sha12>.png (first page of scans) and
work/inventory/batches/bNN.json: [{"id", "path", "ext", "pages", "text"} | {..., "image"}].
One entry per unique sha256; duplicates take the first path.
"""
import csv, json, re, shutil, subprocess, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from codes import to_real  # noqa: E402
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
RAW = REPO / "Internal Scrapped Data"
W = WORK / "inventory"
BATCH = 40
TEXT_CHARS = 1500


def zip_text(p, pattern):
    try:
        with zipfile.ZipFile(p) as z:
            names = sorted(n for n in z.namelist() if re.match(pattern, n))[:10]
            xml = " ".join(z.read(n).decode("utf-8", "ignore") for n in names)
            runs = re.findall(r"<a:t>([^<]*)</a:t>|<w:t[^>]*>([^<]*)</w:t>", xml)
            return re.sub(r"\s+", " ", " ".join(a or b for a, b in runs))
    except Exception:
        return ""


def snippet(row):
    p = RAW / row["path"]
    ext = row["ext"]
    if row["status"] not in ("no_text", "unreadable"):
        from pypdf import PdfReader
        if ext == ".pdf":
            r = PdfReader(p)
            return "\n".join((pg.extract_text() or "") for pg in r.pages[:3])
        if ext == ".pptx":
            return zip_text(p, r"ppt/slides/slide\d+\.xml")
        if ext in (".md", ".docx"):  # OCR text already in the raw folder; Word files
            return p.read_text(encoding="utf-8", errors="ignore") if ext == ".md" else zip_text(p, r"word/document\.xml")
        ocr = WORK / "02_ocr" / row["sha256"] / "result.md"
        return ocr.read_text(encoding="utf-8", errors="ignore") if ocr.exists() else ""
    if ext == ".pptx":
        return zip_text(p, r"ppt/slides/slide\d+\.xml")
    if ext == ".docx":
        return zip_text(p, r"word/document\.xml")
    if ext == ".zip":
        try:
            return "ZIP CONTENTS: " + ", ".join(zipfile.ZipFile(p).namelist()[:60])
        except Exception:
            return ""
    if ext in (".ppt", ".json"):
        raw = p.read_bytes()[:400000]
        return b" ".join(re.findall(rb"[ -~]{6,}", raw)[:300]).decode() if ext == ".ppt" else raw[:3000].decode("utf-8", "ignore")
    return ""


def image(row):
    p = RAW / row["path"]
    out = W / "img" / (row["sha256"][:12] + ".png")
    if out.exists():
        return out
    if row["ext"] == ".pdf":
        subprocess.run(["pdftoppm", "-png", "-r", "70", "-f", "1", "-l", "1", "-singlefile", str(p), str(out.with_suffix(""))],
                       capture_output=True)
    elif row["ext"] in (".jpg", ".jpeg", ".png"):
        shutil.copy(p, out.with_suffix(row["ext"]))
        return out.with_suffix(row["ext"])
    return out if out.exists() else None


def catalogue():
    """Every known code and title: kg courses, the ME syllabus, and the scraped folder names."""
    seen = {}
    for p in REPO.glob("kg/*/*/courses/*.json"):
        c = json.loads(to_real(p.read_text(encoding="utf-8")))  # kg/ holds aliases; raw data real codes
        seen[c["course_id"].split("_")[0]] = c["course_name"]
    import importlib.util
    spec = importlib.util.spec_from_file_location("inv", REPO / "pipeline/inventory.py")
    inv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inv)
    for k, v in inv.me_courses().items():
        seen.setdefault(k, v)
    for d in (RAW / "academic_Structured_Scraped_Data/B.Tech").glob("*/*"):
        m = re.match(r"([A-Z]{2}\d{3,4})(?:_[A-Z]{2}\d{4})?\s*-\s*(.+)", d.name)
        if m:
            seen.setdefault(m.group(1), m.group(2))
    return "\n".join(f"{k}  {v}" for k, v in sorted(seen.items()))


def main():
    (W / "img").mkdir(parents=True, exist_ok=True)
    (W / "batches").mkdir(parents=True, exist_ok=True)
    (W / "catalogue.txt").write_text(catalogue(), encoding="utf-8")
    rows = list(csv.DictReader((WORK / "inventory.csv").open(encoding="utf-8")))
    if "--doubtful" in sys.argv:  # T015 option 2: only files whose own text does not confirm their folder
        from inventory import agrees
        rows = [r for r in rows if not agrees(r)]
    items, seen = [], set()
    for r in rows:
        if r["sha256"] in seen:
            continue
        seen.add(r["sha256"])
        it = {"id": r["sha256"][:12], "path": r["path"], "ext": r["ext"], "pages": r["pages"]}
        try:
            t = snippet(r)
        except Exception:  # damaged files still get an image or a path-only entry
            t = ""
        t = re.sub(r"[ \t]+", " ", t or "").strip().encode("utf-8", "replace").decode("utf-8")  # some PDFs give lone surrogates
        if len(t) > 80:
            it["text"] = t[:TEXT_CHARS]
        else:
            img = image(r)
            if img:
                it["image"] = img.relative_to(REPO).as_posix()
            else:
                it["text"] = t or "(no text and no image could be made: judge from the path)"
        items.append(it)
    # text and image items in separate batches: image batches are slower, so keep them smaller
    txt = [i for i in items if "text" in i]
    img = [i for i in items if "image" in i]
    batches = [txt[i:i + BATCH] for i in range(0, len(txt), BATCH)] + [img[i:i + 30] for i in range(0, len(img), 30)]
    for n, b in enumerate(batches):
        (W / "batches" / f"b{n:02d}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} unique files: {len(txt)} text, {len(img)} image; {len(batches)} batches")


if __name__ == "__main__":
    main()
