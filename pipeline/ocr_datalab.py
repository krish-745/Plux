# /// script
# requires-python = ">=3.11"
# dependencies = ["requests", "pillow", "pypdf", "python-pptx"]
# ///
"""OCR the CSE programme's papers and notes through the Datalab API.

Usage:
  uv run pipeline/ocr_datalab.py                      # dry run: pages and cost, uploads nothing
  uv run pipeline/ocr_datalab.py --run --limit 5      # upload the first 5 files in priority order
  uv run pipeline/ocr_datalab.py --run --files a.pdf b.pdf --mode accurate
Options: --mode lite|fast|balanced|accurate (default accurate), --budget dollars (default 9.50).

Reads DATALAB_API_KEY from .env. Writes work/02_ocr/<sha>/ (result.md, result.json, images/)
and appends the real cost of every request to work/02_ocr/ledger.jsonl. Files already done are
skipped, and it stops before a file would push total spend past --budget. Results are deleted
from Datalab's servers after download.
"""
import argparse, base64, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from codes import to_alias  # noqa: E402  kg/ program files hold course-code aliases
from paths import KG, WORK  # noqa: E402  kg/<graph>/ and work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
RAW = REPO / "Internal Scrapped Data"
OUT = WORK / "02_ocr"
API = "https://www.datalab.to/api/v1/convert"
PRICE_PER_PAGE = {"lite": 0.0005, "fast": 0.004, "balanced": 0.004, "accurate": 0.01}  # pricing page, 2026-11-11
MIME = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}  # API rejects octet-stream
EXTS = set(MIME)  # uploaded to Datalab
LOCAL = {".pptx", ".docx"}  # text read locally for free by import_md.py, never uploaded


def pages(path):
    if path.suffix.lower() == ".md":  # chandra OCR text from the raw folder: one marker per page
        return len(re.findall(r"(?m)^<!-- page \d+ -->", path.read_text(encoding="utf-8", errors="ignore")))
    if path.suffix.lower() == ".pptx":
        try:
            from pptx import Presentation
            return len(Presentation(path).slides)
        except Exception:  # a damaged deck: import_md.py reports it
            return 0
    if path.suffix.lower() != ".pdf":  # images, and docx (one page: shortcut, docx has no fixed pages)
        return 1
    out = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, errors="ignore").stdout
    m = re.search(r"Pages:\s+(\d+)", out)
    if m:
        return int(m.group(1))
    try:  # pdfinfo fails on some damaged PDFs; a 0 here once let an 801-page file past the budget check
        from pypdf import PdfReader
        return len(PdfReader(path).pages)
    except Exception:
        return 0


INVENTORY = WORK / "inventory_final.csv"
# Semester 1-2 pairs: the inventory writes the code printed on the page; the graph has a tree for one of each pair.
PAIRED = {"CH1101": "CH1201", "PH1201": "PH1101", "EE1201": "EE1101", "CE1201": "CE1101", "ME1102": "ME1202",
          "ME1101": "ME1201",
          "old:CS102": "CS1201"}  # old code: its one new file is slides on trees (Data Structure)
ASSESS_KINDS = {"pyq", "solution", "tutorial", "assignment", "lab"}
# Per graph: department code prefix, inventory branches that belong to it, kinds left out, kinds read as notes.
# ME labs (manuals and reports) are notes since 2026-11-18 (the user's call), not papers: they explain experiments.
GRAPHS = {"cs": {"dept": "CS", "branch": r"cse|aids", "skip": {"book"}, "as_notes": {"lab"}},  # new labs only: done files keep their kind
          "me": {"dept": "ME", "branch": r"\bme\b", "skip": {"book"}, "as_notes": {"lab"}},
          # econ: only its own HS courses; the HSS/IDE pool and old 3-digit codes stay out (user, 2026-11-18)
          "econ": {"dept": "HS", "branch": r"^econ$", "skip": {"book"}, "as_notes": set(), "own_only": True}}
# Catalogue types that must reach the OCR plan when the inventory is new-style (has catalog_sha12).
SCOPE_TYPES = {"pyq", "notes", "tutorials", "assignments", "solutions", "slides", "misc"}  # misc: a model sorts it
# OCR of dataset images (ME3101 casting-defect set) and students' own reports (names inside): never course material
JUNK = re.compile(r"/(?:cast_def_\d+_\d+|img_\d+|student-work_\d+)[^/]*\.md$")


def old_code_map():
    """Old pre-2018 code -> current code, from rows a person confirmed in WORK/old_code_mapping.csv."""
    import csv
    f = WORK / "old_code_mapping.csv"
    if not f.exists():
        return {}
    return {f"old:{r['old_code']}": r["mapped_to"] for r in csv.DictReader(f.open(encoding="utf-8-sig"))
            if r.get("confirmed_by", "").strip() and r.get("mapped_to", "").strip()}


def in_scope(r, dept):
    """A catalogue row the graph needs: this department's B.Tech course, an original of a kept type
    or an OCR text file of a kept kind (ocr_kind). A graph marked own_only keeps only the codes of its own course files."""
    kind = r.get("ocr_kind", "") if r["type"] == "ocr" else r["type"]
    own = own_codes(dept)
    return (r["dept"] == dept and r["course_code"][2:3] in ("1", "2", "3", "4") and kind in SCOPE_TYPES
            and not JUNK.search(r["path"]) and (own is None or r["course_code"] in own))


def own_codes(dept):
    """Real codes of the active graph's own course files when its GRAPHS entry (for this dept) is own_only, else None."""
    from paths import GRAPH
    cfg = GRAPHS.get(GRAPH, {})
    if cfg.get("dept") != dept or not cfg.get("own_only"):
        return None
    from codes import to_real
    return {to_real(json.loads(f.read_text(encoding="utf-8"))["course_id"]) for f in KG.glob("*/courses/*.json")}


def unjoined(catalog_rows, by12, dept):
    """In-scope catalogue rows of this department that no inventory row joins to."""
    return [r["path"] for r in catalog_rows if in_scope(r, dept) and r["sha256_12"] not in by12]


def plan():
    """Unique in-scope files of the active graph (FUNDA_GRAPH) in priority order: department assessments,
    department notes, common assessments, common notes.

    The raw folder was reorganised on 2026-11-12, so scope comes from the content-checked inventory
    (joined by hash through catalog.csv), not from paths. Files OCR'd before keep their ledger scope and kind,
    and their course hint and folder from the path they had then, so earlier tags still line up.

    The join key is the catalogue's own sha256_12, copied into the inventory as catalog_sha12: for repaired
    files it differs from a fresh hash. The CSE inventory predates that column and joins on sha256[:12].
    """
    import csv
    sys.path.insert(0, str(Path(__file__).parent))
    from paths import GRAPH
    cfg = GRAPHS[GRAPH]
    inv = {r["sha256"]: r for r in csv.DictReader(INVENTORY.open(encoding="utf-8"))}
    new_style = any("catalog_sha12" in r for r in inv.values())
    by12 = {(r.get("catalog_sha12") or s[:12]): s for s, r in inv.items()}
    catalog_rows = list(csv.DictReader((RAW / "catalog.csv").open(encoding="utf-8")))
    if new_style and (miss := unjoined(catalog_rows, by12, cfg["dept"])):
        raise SystemExit(f"{len(miss)} in-scope catalogue rows join no inventory row, e.g. {miss[:3]}")
    old = old_code_map()
    ledger = OUT / "ledger.jsonl"
    done = {r["sha"]: r for r in map(json.loads, ledger.read_text(encoding="utf-8").splitlines() if ledger.exists() else [])}
    # frozen copy of the manifest from before the raw folder was reorganised (clean.py rewrites manifest.json)
    man = WORK / "03_clean" / "manifest_before_reorg.json"
    prior = {m["sha"]: m for m in json.loads(man.read_text(encoding="utf-8"))} if man.exists() else {}
    progs = set()
    for f in sorted(KG.glob("*/program.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        progs |= {c for cs in [*p["semesters"].values(), *p.get("electives", {}).values()] for c in cs}
    # OCR text already in the raw folder (.md, chandra). source_path names the original it was made from:
    # that original takes the text (f["md"]) and the .md itself is not listed again. Originals come first.
    md_of = {r["source_path"]: RAW / r["path"] for r in catalog_rows if r["path"].endswith(".md") and r.get("source_path")}
    seen, files, listed = set(), [], set()
    for row in sorted(catalog_rows, key=lambda r: r["path"].endswith(".md")):
        p = RAW / row["path"]
        sha = by12.get(row["sha256_12"])
        if not sha or sha in seen or p.suffix.lower() not in EXTS | LOCAL | {".md"}:
            continue
        if p.suffix == ".md" and row.get("source_path") in listed:
            continue
        r = inv[sha]
        if sha in done:
            sc, kind = done[sha]["scope"], done[sha]["kind"]
            # files were renamed after the first clean: keep the hint and folder it saw
            hint, folder = (prior[sha]["course_hint"], prior[sha]["folder"]) if sha in prior else (PAIRED.get(r["course"], r["course"]), p.parent.name)
            hint = old.get(hint, hint)
        else:
            code = PAIRED.get(r["course"], r["course"])
            code = old.get(code, code)
            dept = code.startswith((cfg["dept"], "old:" + cfg["dept"])) and re.search(cfg["branch"], r["branch"])
            if r["kind"] in cfg["skip"] or not (dept or to_alias(code) in progs) or not re.search(cfg["branch"] + "|common", r["branch"]) \
                    or (cfg.get("own_only") and not dept):  # own_only: first-year and pool files belong to cs's run
                continue
            sc, kind, folder, hint = (GRAPH if dept else "common"), ("assessment" if r["kind"] in ASSESS_KINDS - cfg["as_notes"] else "notes"), p.parent.name, code
        seen.add(sha)
        listed.add(row["path"])
        f = {"path": p, "folder": folder, "hint": hint, "sha": sha, "scope": sc, "kind": kind, "pages": pages(p)}
        if md := (p if p.suffix == ".md" else md_of.get(row["path"])):
            f["md"] = md  # text exists: import_md.py brings it in, never uploaded
        files.append(f)
    order = {(GRAPH, "assessment"): 0, (GRAPH, "notes"): 1, ("common", "assessment"): 2, ("common", "notes"): 3}
    return sorted(files, key=lambda f: (order[f["scope"], f["kind"]], f["path"].as_posix()))


def spent():
    ledger = OUT / "ledger.jsonl"
    if not ledger.exists():
        return 0.0
    return sum(json.loads(l)["cost_usd"] for l in ledger.read_text(encoding="utf-8").splitlines() if l.strip())


def api_key():
    for line in (REPO / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("DATALAB_API_KEY="):
            return line.split("=", 1)[1].strip()
    sys.exit("DATALAB_API_KEY missing from .env")


def convert(f, mode, key):
    import requests
    h = {"X-API-Key": key}
    ext = f["path"].suffix.lower()
    if ext == ".pdf":
        body = f["path"].read_bytes()
    else:  # the convert endpoint rejects photos, so wrap each one in a one-page PDF
        from io import BytesIO
        from PIL import Image
        buf = BytesIO()
        Image.open(f["path"]).convert("RGB").save(buf, "PDF")
        body, ext = buf.getvalue(), ".pdf"
    # upload under the hash: original filenames contain people's names
    r = requests.post(API, headers=h, timeout=120,
                      files={"file": (f["sha"][:16] + ext, body, MIME[ext])},
                      data={"output_format": "markdown,json", "mode": mode, "paginate": "true"})
    if r.status_code >= 400:
        raise RuntimeError(f"{r.status_code} {r.text[:300]}")
    sub = r.json()
    if not sub.get("success"):
        raise RuntimeError(sub.get("error") or sub)
    url, wait = sub["request_check_url"], 0.5
    while True:
        time.sleep(wait)
        wait = min(wait * 1.5, 5)
        res = requests.get(url, headers=h, timeout=60)
        if res.status_code == 429:
            continue
        res.raise_for_status()
        res = res.json()
        if res.get("status") == "complete":
            break
        if res.get("status") == "failed":
            raise RuntimeError(res.get("error") or "failed")
    requests.delete(f"https://www.datalab.to/api/v1/results/{sub['request_id']}", headers=h, timeout=30)
    if not res.get("success"):
        raise RuntimeError(res.get("error") or "unsuccessful")
    return res


def save(f, mode, res, cost):
    d = OUT / f["sha"]
    (d / "images").mkdir(parents=True, exist_ok=True)
    for name, b64 in (res.pop("images", None) or {}).items():
        (d / "images" / Path(name).name).write_bytes(base64.b64decode(b64))
    (d / "result.md").write_text(res.get("markdown") or "", encoding="utf-8")
    (d / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    row = {"sha": f["sha"], "scope": f["scope"], "kind": f["kind"], "mode": mode, "pages": res.get("page_count"),
           "quality": res.get("parse_quality_score"), "cost_usd": cost, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(OUT / "ledger.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="actually upload (default is a dry run)")
    ap.add_argument("--mode", default="accurate", choices=PRICE_PER_PAGE)
    ap.add_argument("--budget", type=float, default=9.50)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--files", nargs="*", help="only these files (for the spike)")
    ap.add_argument("--redo", nargs="*", default=[], help="sha prefixes to OCR again from the original (bad imported text)")
    a = ap.parse_args()

    files = plan()
    if a.files:
        want = {Path(p).resolve() for p in a.files}
        files = [f for f in files if f["path"].resolve() in want]
    fresh = [f for f in files if not (OUT / f["sha"] / "result.md").exists()]
    if waiting := sum(1 for f in fresh if "md" in f or f["path"].suffix.lower() in LOCAL):
        print(f"{waiting} files have text in the raw folder or are docx/pptx: run pipeline/import_md.py (free)")
    redo = {f["sha"] for f in files if any(f["sha"].startswith(s) for s in a.redo) and f["path"].suffix.lower() in EXTS}
    if len(redo) != len(a.redo):
        sys.exit(f"--redo: {len(a.redo)} prefixes but {len(redo)} files with an original to upload")
    todo = [f for f in files if f["path"].suffix.lower() in EXTS
            and (f["sha"] in redo or ("md" not in f and not (OUT / f["sha"] / "result.md").exists()))][:a.limit]

    groups = {}
    for f in files:
        g = groups.setdefault((f["scope"], f["kind"]), [0, 0])
        g[0] += 1
        g[1] += f["pages"]
    print("scope   kind        files  pages")
    for (sc, kd), (n, p) in groups.items():
        print(f"{sc:7} {kd:11} {n:5}  {p:5}")
    total = sum(f["pages"] for f in files)
    left = sum(f["pages"] for f in todo)
    print(f"total {len(files)} files, {total} pages; to do {len(todo)} files, {left} pages")
    for m, price in PRICE_PER_PAGE.items():
        print(f"  {m:9} ${left * price:7.2f}")
    print(f"spent so far ${spent():.2f}, budget ${a.budget:.2f}")
    if not a.run:
        print("dry run: nothing uploaded. Add --run to upload.")
        return

    key = api_key()
    for i, f in enumerate(todo, 1):
        if f["pages"] <= 0:
            print(f"[{i}/{len(todo)}] SKIP {f['sha'][:12]}: page count unknown, so cost can't be checked")
            continue
        est = f["pages"] * PRICE_PER_PAGE[a.mode]
        if spent() + est > a.budget:
            print(f"stop: next file would pass the ${a.budget:.2f} budget (spent ${spent():.2f}, next ~${est:.2f})")
            break
        try:
            res = convert(f, a.mode, key)
        except Exception as e:  # one bad file must not stop the batch or lose the ledger
            print(f"[{i}/{len(todo)}] FAIL {f['sha'][:12]} {f['pages']}p: {e}")
            if re.search(r"\b40[123]\b|credit|balance|quota|payment|insufficient", str(e), re.I):
                print("stop: API key out of credit or rejected. Add a new key to .env and re-run.")
                break
            continue
        cents = (res.get("cost_breakdown") or {}).get("final_cost_cents")
        row = save(f, a.mode, res, cents / 100 if isinstance(cents, (int, float)) else est)
        print(f"[{i}/{len(todo)}] ok {f['sha'][:12]} {row['pages']}p q={row['quality']} ${row['cost_usd']:.3f} total ${spent():.2f}")


if __name__ == "__main__":
    main()
