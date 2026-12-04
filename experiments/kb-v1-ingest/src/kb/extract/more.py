"""OCR for extra B.Tech material dropped into a folder (KB_MORE_ROOT), with a watch mode.

Each pass scans the folder, OCRs every document not done yet (whole-document chunks through
Datalab, see docs.py) and writes one readable .md per document under
    <out>/More Data/B.Tech/<DEPT>/<course>/<Books|Lectures|Slides|PYQs|Other>/<file>.md
Zips are ignored (they are unzipped by hand next to the zip). Files changed in the last
`min_age` seconds are left for the next pass, in case they are still being copied.
`manifests/more_inventory.csv` caches path, size and mtime -> sha, so a rescan only hashes new
or changed files. Finished pages live in <work>/ocr/<sha>/ and are never sent twice.
"""
import json
import os
import re
import time
from pathlib import Path, PurePosixPath

import pandas as pd

from ..inventory.scan import sha256_file
from . import docs
from .ocr import DEPT_ALIASES

DOC_EXT = docs.PDF_EXT | docs.WHOLE_EXT
SKIP_DIRS = {"site-packages", "venv", ".venv", "env", "__pycache__", ".git", "node_modules", "__MACOSX",
             ".ipynb_checkpoints"}
OUT_PREFIX = Path("More Data") / "B.Tech"
DEPT_CODES = {"CS", "CSE", "AI", "EE", "EC", "ECE", "ME", "CE", "CH", "MM", "MT", "MA", "PH", "HS", "HSS", "EP",
              "CB", "MC", "MS"}


def zip_departments(names: list[str]) -> dict[str, str]:
    """Folder -> department from the zips beside the unzipped folders, when the zip name adds a
    department to the folder name: "sem5 CSE.zip" -> sem5: CS, "Sem_3-HS.zip" -> Sem_3: HS."""
    folders = sorted((n for n in names if not n.lower().endswith(".zip")), key=len, reverse=True)
    out = {}
    for z in (n for n in names if n.lower().endswith(".zip")):
        stem = z[:-4]
        f = next((f for f in folders if stem.lower().startswith(f.lower()) and len(stem) > len(f)), None)
        if f is None:
            continue
        for tok in re.split(r"[\s_-]+", stem[len(f):]):
            if tok.upper() in DEPT_CODES:
                out.setdefault(f.lower(), DEPT_ALIASES.get(tok.upper(), tok.upper()))
                break
    return out

_CODE = re.compile(r"(?<![A-Za-z])([A-Za-z]{2})\s?-?\s?(\d{3,4})(?!\d)")
_SEMESTER = re.compile(r"(sem(ester)?[\s_-]?\d|\d(st|nd|rd|th)[\s_-]+sem)", re.I)
_DUP = re.compile(r" \d$")  # "me3105 2": a second copy of an unzipped folder
_BOOK = re.compile(r"(\bbooks?\b|reference|textbook|libgen|\bedition\b|\(\d{4},)", re.I)
_OTHER_NAME = re.compile(r"(tutorial|\btut|assignment|exercise)", re.I)
_PYQ = re.compile(r"(pyq|mid ?sem|end ?sem|quiz|question paper|\bexam|paper)", re.I)
_SLIDES = re.compile(r"(slide|\bppt)", re.I)
_LECTURES = re.compile(r"(lecture|class ?notes|notes|\blec\b|lec[ _-]?\d)", re.I)


# -- classification (pure, path only) -----------------------------------------
def _clean(seg: str) -> str:
    return _DUP.sub("", seg).strip()


def classify_more(rel: str, folder_depts: dict[str, str] | None = None) -> dict:
    """rel: path relative to the more-data folder. Returns department, course folder and doc_type
    (BOOK, PYQ, SLIDES, LECTURES or OTHER)."""
    p = PurePosixPath(rel)
    folders, name = [_clean(s) for s in p.parts[:-1]], p.name
    dept, course = "", ""
    for seg in folders:
        m = _CODE.search(seg)
        if m:
            dept, course = m.group(1).upper(), seg
            break
    if not course:
        if not folders:
            course = "_General"
        elif _SEMESTER.search(folders[0]) and len(folders) > 1:
            course = folders[1]
        else:
            course = folders[0]
    if not dept and folders:
        dept = (folder_depts or {}).get(folders[0].lower(), "")
    if not dept:
        m = _CODE.search(name)
        dept = m.group(1).upper() if m and m.group(1).upper() in DEPT_CODES else ""
    if not dept and re.search(r"\bcse?\b", rel, re.I):
        dept = "CS"
    dept = DEPT_ALIASES.get(dept, dept)

    low = rel.lower()
    ext = p.suffix.lower()
    if _BOOK.search(low):
        t = "BOOK"
    elif _OTHER_NAME.search(name):
        t = "OTHER"
    elif _LECTURES.search(name):
        t = "LECTURES"
    elif _PYQ.search(low):
        t = "PYQ"
    elif ext in {".pptx", ".ppt"} or _SLIDES.search(low):
        t = "SLIDES"
    elif _LECTURES.search(low):
        t = "LECTURES"
    else:
        t = "OTHER"
    m = _CODE.search(course)
    code = f"{m.group(1).upper()}{m.group(2)}" if m else ""
    return {"department": dept or None, "course": course, "course_code": code or None, "doc_type": t}


def more_dest(r, dept: str) -> Path:
    """Where a document's .md goes, relative to the md folder (file name keeps its extension;
    export_md swaps it)."""
    label = docs.TYPE_LABELS.get(r.doc_type, "Other")
    return OUT_PREFIX / (dept or "_Unknown") / r.course_raw / label / PurePosixPath(r.rel_path).name


# -- scanning ------------------------------------------------------------------
def _pdf_pages(path: Path) -> int:
    import pymupdf
    with pymupdf.open(path) as d:
        return d.page_count


def _walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for f in sorted(filenames):
            if f.startswith((".", "~$")):
                continue
            p = Path(dirpath) / f
            if p.suffix.lower() in DOC_EXT:
                yield p


def scan_more(more_root: Path, work_dir: Path, min_age: float = 60, now: float | None = None,
              hasher=sha256_file, pager=_pdf_pages) -> pd.DataFrame:
    """Inventory-shaped rows for every document in the folder. rel_path starts with the folder's
    name, so the source is <more_root.parent>/<rel_path>."""
    more_root = Path(more_root)
    now = time.time() if now is None else now
    cache_file = work_dir / "manifests" / "more_inventory.csv"
    cache = {}
    if cache_file.exists():
        for r in pd.read_csv(cache_file).itertuples(index=False):
            cache[r.rel_path] = r
    rows, fresh = [], 0
    folder_depts = zip_departments([c.name for c in more_root.iterdir()]) if more_root.exists() else {}
    for p in _walk(more_root):
        st = p.stat()
        if now - st.st_mtime < min_age:
            fresh += 1
            continue
        rel = p.relative_to(more_root).as_posix()
        full = f"{more_root.name}/{rel}"
        c = cache.get(full)
        if c is not None and c.size == st.st_size and abs(c.mtime - st.st_mtime) < 1e-3:
            sha, pages, err = c.sha256, c.pages, (None if pd.isna(c.error) else c.error)
        else:
            sha, pages, err = hasher(p), None, None
            if p.suffix.lower() in docs.PDF_EXT:
                try:
                    pages = pager(p)
                except Exception as e:  # noqa: BLE001  (a broken PDF is data, not a crash)
                    err = f"{type(e).__name__}: {str(e)[:100]}"
        row = {"rel_path": full, "size": st.st_size, "mtime": st.st_mtime, "sha256": sha,
               "pages": pages, "error": err, "ext": p.suffix.lower(), "parent_sha256": None,
               "exclude_reason": None}
        cls = classify_more(rel, folder_depts)
        row.update(department=cls["department"], course_raw=cls["course"], course_code=cls["course_code"],
                   doc_type=cls["doc_type"])
        rows.append(row)
    # one folder per course: "ME312" and "ME312 SDC ... Sir" go under the longer name
    longest = {}
    for r in rows:
        if r["course_code"] and len(r["course_raw"]) > len(longest.get(r["course_code"], "")):
            longest[r["course_code"]] = r["course_raw"]
    for r in rows:
        if r["course_code"]:
            r["course_raw"] = longest[r["course_code"]]
    cols = ["rel_path", "size", "mtime", "sha256", "pages", "error", "ext", "parent_sha256",
            "exclude_reason", "course_code", "department", "course_raw", "doc_type"]
    df = pd.DataFrame(rows, columns=cols)
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    df[["rel_path", "size", "mtime", "sha256", "pages", "error"]].to_csv(cache_file, index=False)
    # one canonical copy per file: prefer a path without a " 2" duplicate folder, then the shortest
    df["_dup"] = df.rel_path.map(lambda s: any(_DUP.search(x) for x in PurePosixPath(s).parts[:-1]))
    df["_len"] = df.rel_path.str.len()
    df = df.sort_values(["_dup", "_len", "rel_path"], kind="stable")
    df["canonical"] = ~df.sha256.duplicated(keep="first")
    df = df.drop(columns=["_dup", "_len"]).reset_index(drop=True)
    df.attrs["fresh_skipped"] = fresh
    # page counts for the chunk planner
    ex = work_dir / "extracted"
    ex.mkdir(parents=True, exist_ok=True)
    for r in df[df.canonical & df.pages.notna()].itertuples(index=False):
        meta = ex / f"{r.sha256}.meta.json"
        if not meta.exists():
            meta.write_text(json.dumps({"pages": int(r.pages), "scanned_pages": [], "source": "more"}))
    return df


# -- one pass and the watch loop -----------------------------------------------
def run_more_once(more_root: Path, work_dir: Path, out_dir: Path, ring, process, chunk: int = 25,
                  concurrency: int = 8, limit: int | None = None, min_age: float = 60,
                  force_export: bool = False, cost_per_page: float = 0.00133, make_client=None,
                  plan_only: bool = False) -> dict:
    from .ocr import run_chandra
    more_root = Path(more_root)
    inv = scan_more(more_root, work_dir, min_age)
    rep = {}
    jobs, total = docs.plan_docs(inv, more_root.parent, work_dir, None, chunk, rep, include_books=True)
    if limit:
        keep = list(dict.fromkeys(j[0] for j in jobs))[:limit]
        jobs = [j for j in jobs if j[0] in keep]
        total = sum((j[2][1] - j[2][0] + 1) if j[2] else 1 for j in jobs)
    canon = inv[inv.canonical]
    out = {"documents": int(len(canon)), "duplicates": int((~inv.canonical).sum()),
           "still_copying": inv.attrs.get("fresh_skipped", 0), "requests": len(jobs), "pages": total,
           "by_type": canon.doc_type.value_counts().to_dict(), "cost_usd_est": round(total * cost_per_page, 2)}
    if jobs or plan_only:
        print(f"[more] {out}", flush=True)
    if plan_only:
        return out
    stats = {}
    if jobs:
        kw = {"make_client": make_client} if make_client else {}
        stats = run_chandra(jobs, work_dir, ring, concurrency=concurrency, process=process,
                            is_done=docs.job_done, total_pages=total, **kw)
        print(f"[more] {stats}", flush=True)
    if jobs or force_export:
        n = docs.export_md(inv, work_dir, out_dir, None, dest=more_dest, include_books=True)
        print(f"[more] wrote {n} readable documents to {out_dir / OUT_PREFIX}", flush=True)
        out["exported"] = n
    out["stopped"] = bool(stats.get("stopped"))
    return out


def watch_more(interval: float = 60, **kw) -> None:
    """Run passes forever. New non-zip files get OCR'd on the next pass. Ctrl-C stops."""
    print(f"[more] watching {kw['more_root']} every {interval:.0f}s (Ctrl-C to stop)", flush=True)
    first = True
    try:
        while True:
            res = run_more_once(force_export=first, **kw)
            first = False
            if res.get("stopped"):
                return
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n[more] Stopped watching. Finished pages are saved.", flush=True)
