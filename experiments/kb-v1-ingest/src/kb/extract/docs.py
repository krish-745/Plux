"""Whole-document OCR through Datalab in page chunks, with figure descriptions and a .md export.

Instead of rendering each page to PNG and sending it alone, a PDF goes up as-is with a page range
(up to KB_OCR_CHUNK pages), `paginate=True` and synthetic image captions. The reply is split back
into pages and saved as <work>/ocr/<sha>/<page>.json, so resume and `kb load` work as before.
Images and slide decks go up whole. `export_md` writes one readable .md per document.
"""
import json
import re
from pathlib import Path

import pandas as pd

from .ocr import _src_path, sha_departments

PDF_EXT = {".pdf"}
WHOLE_EXT = {".jpg", ".jpeg", ".png", ".pptx", ".ppt", ".docx", ".doc"}
EXTRACTOR = "chandra-{mode}-v2"

_SEP = re.compile(r"^\{(\d+)\}-{8,}[ \t]*$", re.M)
_CAP = re.compile(r"<!-- BEGIN IMAGE CAPTION -->\s*(.*?)\s*<!-- END IMAGE CAPTION -->", re.S)
_IMG = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_B64 = re.compile(r"data:image/[a-z]+;base64,[A-Za-z0-9+/=]+")


# -- pages and chunks ----------------------------------------------------------
def chunks(n_pages: int, size: int) -> list[tuple[int, int]]:
    """1-indexed inclusive page ranges."""
    return [(a, min(a + size - 1, n_pages)) for a in range(1, n_pages + 1, size)]


def split_pages(md: str, first: int, last: int) -> dict[int, str] | None:
    """Split Datalab's paginated markdown ({N}----- separators, N 0-indexed) into {page: text}.
    Handles absolute or chunk-relative numbering. None if the pages can't be matched."""
    parts = _SEP.split(md)
    if len(parts) == 1:
        return {first: md.strip()} if first == last else None
    nums = [int(x) for x in parts[1::2]]
    texts = [t.strip() for t in parts[2::2]]
    want = list(range(first - 1, last))
    if set(nums) <= set(want):
        pages = [n + 1 for n in nums]
    elif nums == list(range(len(nums))) and len(nums) <= last - first + 1:
        pages = [first + n for n in nums]
    else:
        return None
    return dict(zip(pages, texts))


def _whole_pages(md: str) -> dict[int, str]:
    parts = _SEP.split(md)
    if len(parts) == 1:
        return {1: md.strip()}
    return {int(n) + 1: t.strip() for n, t in zip(parts[1::2], parts[2::2])}


# -- figures -------------------------------------------------------------------
def _quote(text: str) -> str:
    lines = [ln.rstrip() for ln in text.strip().splitlines()]
    return "\n".join(["> **Figure:** " + lines[0]] + [("> " + ln) if ln else ">" for ln in lines[1:]])


def format_figures(md: str) -> str:
    """Datalab's fenced synthetic captions -> `> **Figure:** ...` blocks. Image links are dropped
    when a caption already says the same thing, otherwise their alt text becomes the figure block."""
    captions = [m.group(1) for m in _CAP.finditer(md)]
    md = _CAP.sub(lambda m: "\n" + _quote(m.group(1)) + "\n" if m.group(1).strip() else "", md)

    def img(m):
        alt = m.group(1).strip()
        if not alt or alt.startswith("data:") or any(alt in c for c in captions):
            return ""
        return "\n" + _quote(alt) + "\n"
    md = _IMG.sub(img, md)
    md = _B64.sub("", md)
    return re.sub(r"\n{3,}", "\n\n", md).strip()


# -- saving and done-checks ----------------------------------------------------
def save_page(work_dir: Path, sha: str, page: int, text: str, extractor: str, cents: float, raw: str,
              **extra) -> None:
    d = work_dir / "ocr" / sha
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f"{page}.tmp"
    tmp.write_text(json.dumps({"text": text, "extractor": extractor, "cost_cents": cents, "raw": raw, **extra},
                              ensure_ascii=False), encoding="utf-8")
    tmp.replace(d / f"{page}.json")


def job_done(work_dir: Path, job) -> bool:
    sha, _, rng = job[:3]
    d = work_dir / "ocr" / sha
    if rng is None:
        return (d / "_done").exists()
    return all((d / f"{p}.json").exists() for p in range(rng[0], rng[1] + 1))


# -- planning ------------------------------------------------------------------
def _selected(inv: pd.DataFrame, depts: set[str] | None, include_books: bool = False):
    sha_dept = sha_departments(inv, depts)
    sel = inv[inv.canonical & inv.exclude_reason.isna() & inv.error.isna()]
    for r in sel.itertuples(index=False):
        if r.doc_type == "BOOK" and not include_books:
            continue
        d = sha_dept.get(r.sha256, "")
        if depts is not None and d not in depts:
            continue
        if r.ext in PDF_EXT or r.ext in WHOLE_EXT:
            yield r, d


def plan_docs(inv: pd.DataFrame, data_root: Path, work_dir: Path, depts: set[str] | None,
              chunk: int = 25, report: dict | None = None, include_books: bool = False):
    """Returns (jobs, pending_pages). Job = (sha, path, (first, last) or None for a whole file)."""
    rep = report if report is not None else {}
    rep.setdefault("pages", {})
    rep.setdefault("pdf_without_meta", 0)
    jobs, total = [], 0
    for r, d in _selected(inv, depts, include_books):
        path = str(_src_path(r, data_root, work_dir))
        if r.ext in PDF_EXT:
            meta = work_dir / "extracted" / f"{r.sha256}.meta.json"
            if not meta.exists():
                rep["pdf_without_meta"] += 1
                continue
            n = json.loads(meta.read_text())["pages"]
            new = [(r.sha256, path, c) for c in chunks(n, chunk)]
        else:
            new = [(r.sha256, path, None)]
        new = [j for j in new if not job_done(work_dir, j)]
        pages = sum((j[2][1] - j[2][0] + 1) if j[2] else 1 for j in new)
        if new:
            jobs += new
            total += pages
            rep["pages"][d or "?"] = rep["pages"].get(d or "?", 0) + pages
    return jobs, total


# -- the unit of work ----------------------------------------------------------
def datalab_convert(mode: str = "fast", extras: str | None = None):
    async def convert(client, path: str, page_range: str | None):
        from datalab_sdk import ConvertOptions
        r = await client.convert(path, options=ConvertOptions(
            output_format="markdown", paginate=True, mode=mode, fence_synthetic_captions=True,
            page_range=page_range, extras=extras or None))
        return r.markdown or "", (r.cost_breakdown or {}).get("final_cost_cents", 0) or 0
    return convert


def make_process(convert, mode: str = "fast"):
    extractor = EXTRACTOR.format(mode=mode)

    async def process(job, client, work_dir: Path):
        sha, path, rng = job[:3]
        page_range = f"{rng[0] - 1}-{rng[1] - 1}" if rng else None
        md, cents = await convert(client, path, page_range)
        if rng:
            pages = split_pages(md, *rng)
            if pages is None:  # numbering didn't match: keep the chunk whole on its first page
                pages = {rng[0]: md.strip()}
                for p in range(rng[0] + 1, rng[1] + 1):
                    save_page(work_dir, sha, p, "", extractor, 0, "", merged_into=rng[0])
        else:
            pages = _whole_pages(md)
        each = cents / max(len(pages), 1)
        for p, raw in pages.items():
            save_page(work_dir, sha, p, format_figures(raw), extractor, each, raw)
        if rng is None:
            (work_dir / "ocr" / sha / "_done").write_text("")
        return len(pages), cents
    return process


# -- readable export -----------------------------------------------------------
def _to_txt(md: str) -> str:
    md = md.replace("> **Figure:** ", "Figure: ")
    md = re.sub(r"^>\s?", "", md, flags=re.M)
    md = re.sub(r"\*\*(.*?)\*\*", r"\1", md)
    md = re.sub(r"^#{1,6}\s+", "", md, flags=re.M)
    return md


TYPE_LABELS = {"BOOK": "Books", "LECTURES": "Lectures", "NOTES": "Lectures", "LECTURE_SLIDE": "Slides",
               "SLIDES": "Slides", "PYQ": "PYQs"}


def export_md(inv: pd.DataFrame, work_dir: Path, out_dir: Path, depts: set[str] | None,
              txt: bool = False, dest=None, include_books: bool = False) -> int:
    """One .md (or .txt) per document that has OCR output, mirroring the source folder tree.
    `dest(row, dept) -> relative Path` (with the source file name) overrides the mirrored path."""
    written = 0
    items = list(_selected(inv, depts, include_books))

    def target(r, d) -> Path:
        return Path(dest(r, d)) if dest else Path(r.rel_path.replace("!/", "/"))
    # two files can share a name but not an extension (deck.pdf and deck.pptx): keep the extension then
    stems = {}
    for r, d in items:
        k = str(target(r, d).with_suffix(""))
        stems[k] = stems.get(k, 0) + 1
    for r, d in items:
        src = work_dir / "ocr" / r.sha256
        files = sorted(src.glob("*.json"), key=lambda p: int(p.stem)) if src.exists() else []
        if not files:
            continue
        n_total = None
        meta = work_dir / "extracted" / f"{r.sha256}.meta.json"
        if r.ext in PDF_EXT and meta.exists():
            n_total = json.loads(meta.read_text())["pages"]
        pages = {int(f.stem): json.loads(f.read_text(encoding="utf-8")) for f in files}
        extractor = sorted({p["extractor"] for p in pages.values()})
        name = Path(r.rel_path.replace("!/", "/")).name
        done = f"pages {len(pages)} of {n_total}" if n_total else f"pages {len(pages)}"
        kind = f" · Type: {TYPE_LABELS.get(r.doc_type, 'Other')}" if dest else ""
        body = [f"# {name}", "",
                f"Source: `{r.rel_path}` · Department: {d or '?'}{kind} · {done} · OCR: {', '.join(extractor)}", ""]
        for p in sorted(pages):
            if pages[p].get("merged_into"):
                continue
            body += [f"<!-- page {p} -->", "", pages[p]["text"], ""]
        text = "\n".join(body).rstrip() + "\n"
        rel = target(r, d)
        ext = ".txt" if txt else ".md"
        clash = stems[str(rel.with_suffix(""))] > 1
        f = out_dir / (rel.parent / (rel.name + ext) if clash else rel.with_suffix(ext))
        if txt:
            text = _to_txt(text)
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists() or f.read_text(encoding="utf-8") != text:
            f.write_text(text, encoding="utf-8")
        written += 1
    return written
