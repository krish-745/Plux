# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf", "python-pptx"]
# ///
"""Inventory every raw file: which course it is from, judged by its content, not its name.

Usage: uv run pipeline/inventory.py   ->  work/inventory.csv (gitignored: paths hold people's names)

For each file it reads the text (PDF or PPTX text layer, else the Datalab OCR in work/02_ocr/<sha>/),
finds course codes and course titles in it, and compares them with the code in the path.
`status`: agree, mismatch, text_only (no code in the path), path_only (text names no course),
no_text (scanned and not OCR'd yet: needs a look at the page), unreadable.
`branch` comes from the programme files: me, cse, aids, cse+aids, common (semesters 1-2), other.
"""
import csv, functools, hashlib, json, re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from codes import to_real  # noqa: E402
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
RAW = REPO / "Internal Scrapped Data"
OCR = WORK / "02_ocr"
OUT = WORK / "inventory.csv"
ME_SYLLABUS = RAW / "curriculum/ME/b-tech-in-mechanical-engineering.pdf"
CODE = re.compile(r"\b([A-Z]{2})\s?[-–]?\s?(\d{3,4})\b")
SKIP = {".DS_Store"}


def me_courses():
    """ME programme codes and titles from the syllabus tables (text layer, no OCR needed)."""
    from pypdf import PdfReader
    r = PdfReader(ME_SYLLABUS)
    text = "\n".join(r.pages[i].extract_text() for i in range(6))
    out = {}
    for m in re.finditer(r"([A-Z]{2}\d{4}(?:/[A-Z]{2}\d{4})?)\s+(.+?)\s+\d\s+\d\s+\d", text):
        for code in m.group(1).split("/"):
            out.setdefault(code, m.group(2).strip(" *"))
    return out


def catalogue():
    """code -> (title, branch). Semester 1-2 courses of any programme are 'common'."""
    names, progs = {}, {}
    for p in REPO.glob("kg/*/*/courses/*.json"):
        c = json.loads(to_real(p.read_text(encoding="utf-8")))  # kg/ holds aliases; raw data real codes
        names[c["course_id"].split("_")[0]] = c["course_name"]
    common = set()
    for p in REPO.glob("kg/*/*/program.json"):
        prog = json.loads(to_real(p.read_text(encoding="utf-8")))
        for sem, cs in prog["semesters"].items():
            for c in cs:
                c = c.split("_")[0]
                (common.add(c) if sem in ("1", "2") else progs.setdefault(c, set()).add(prog["program_id"]))
        for cs in prog.get("electives", {}).values():
            for c in cs:
                progs.setdefault(c.split("_")[0], set()).add(prog["program_id"])
    me = me_courses()
    for code, title in me.items():
        names.setdefault(code, title)
        if code[2] == "1":
            common.add(code)  # semester 1-2 rows, including the alternate codes (PH1201, ME1102, IK1201)
        else:
            progs.setdefault(code, set()).add("me")
    cat = {}
    for code, title in names.items():
        if code in common:
            cat[code] = (title, "common")
        else:
            cat[code] = (title, "+".join(sorted(progs.get(code, {"other"}))))
    return cat


def branch_of(code, cat):
    if code in cat:
        return cat[code][1]
    pre, num = code[:2], code[2:]
    if len(num) == 3:  # pre-2019 code or PG
        if num[0] in "5678":
            return "pg"
        return {"CS": "cse+aids(old)", "ME": "me(old)"}.get(pre, "other(old)")
    if num[0] in "56789":
        return "pg"
    return "other"


def text_of(path, sha):
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            from pypdf import PdfReader
            r = PdfReader(path)
            t = "\n".join((pg.extract_text() or "") for pg in r.pages[:4])
            if len(t.strip()) > 80:
                return t, "pdf", len(r.pages)
            pages = len(r.pages)
        elif ext == ".pptx":
            from pptx import Presentation
            pr = Presentation(path)
            t = "\n".join(sh.text_frame.text for s in list(pr.slides)[:8] for sh in s.shapes if sh.has_text_frame)
            return t, "pptx", len(pr.slides)
        elif ext == ".md":  # OCR text already in the raw folder (catalog type ocr)
            return path.read_text(encoding="utf-8", errors="ignore")[:20000], "md", 1
        elif ext == ".docx":
            from inventory_prep import zip_text
            return zip_text(path, r"word/document\.xml"), "docx", 1
        else:
            pages = 1
    except Exception:
        pages = 0
    md = OCR / sha / "result.md"
    if md.exists():
        return md.read_text(encoding="utf-8", errors="ignore")[:20000], "ocr", pages
    return "", ("no_text" if pages else "unreadable"), pages


@functools.cache
def misc_shas():
    with (RAW / "catalog.csv").open(encoding="utf-8") as f:
        return {r["sha256_12"] for r in csv.DictReader(f) if "misc" in (r["type"], r.get("ocr_kind"))}


def agrees(row):
    """The file's own text names its folder's course, counting old codes (confirmed map) and first-year pairs
    as the same course. Option 2 of T015 part 7: these keep the catalogue's course and kind without a model check."""
    if row.get("catalog_sha12") in misc_shas():  # its folder says only "Other": the kind needs a model's look
        return False
    if row["status"] == "agree":
        return True
    if row["status"] != "mismatch":
        return False
    from ocr_datalab import PAIRED, old_code_map
    old = {k.removeprefix("old:"): v for k, v in old_code_map().items()}
    same = lambda c: PAIRED.get(old.get(c, c), old.get(c, c))
    return same(row["course"]) in {same(c) for c in row["path_codes"].split()}


def codes_in(s):
    return [a + b for a, b in CODE.findall(s.upper())]


def main():
    cat = catalogue()
    titles = {code: t.lower() for code, (t, _) in cat.items() if len(t) > 8}
    # the catalogue's own hash: for repaired files it differs from a fresh one, and plan() joins on it (never recompute it)
    cat_sha = {r["path"]: r["sha256_12"] for r in csv.DictReader((RAW / "catalog.csv").open(encoding="utf-8"))}
    rows = []
    from paths import GRAPH
    if GRAPH == "cs":  # the CSE inventory was made from every raw file
        files = sorted(p for p in RAW.rglob("*") if p.is_file() and p.name not in SKIP)
    else:  # other graphs: only the catalogue rows the graph needs (ocr_datalab.in_scope), from the cleaned catalogue
        from ocr_datalab import GRAPHS, in_scope
        cat_rows = csv.DictReader((RAW / "catalog.csv").open(encoding="utf-8"))
        files = sorted(RAW / r["path"] for r in cat_rows if in_scope(r, GRAPHS[GRAPH]["dept"]) and (RAW / r["path"]).exists())
    for i, p in enumerate(files):
        rel = p.relative_to(RAW).as_posix()
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        text, src, pages = text_of(p, sha)
        path_codes = list(dict.fromkeys(codes_in(rel)))
        tc = Counter(codes_in(text))
        low = text.lower()
        title_hits = [c for c, t in titles.items() if t in low]
        text_best = tc.most_common(1)[0][0] if tc else (title_hits[0] if len(title_hits) == 1 else "")
        if src in ("no_text", "unreadable"):
            status = src
        elif text_best and path_codes:
            status = "agree" if text_best in path_codes or tc.keys() & set(path_codes) else "mismatch"
        elif text_best:
            status = "text_only"
        elif path_codes:
            status = "path_only"
        else:
            status = "unknown"
        best = text_best or (path_codes[0] if path_codes else "")
        rows.append({
            "path": rel, "sha256": sha, "catalog_sha12": cat_sha.get(rel, ""), "ext": p.suffix.lower(), "pages": pages, "text_src": src,
            "path_codes": " ".join(path_codes), "text_codes": " ".join(f"{c}:{n}" for c, n in tc.most_common(4)),
            "title_hits": " ".join(title_hits[:4]), "status": status, "course": best,
            "branch": branch_of(best, cat) if best else "",
        })
        if i % 100 == 0:
            print(f"{i}/{len(files)}", file=sys.stderr)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(Counter(r["status"] for r in rows))
    print(Counter(r["branch"] for r in rows))


if __name__ == "__main__":
    main()
