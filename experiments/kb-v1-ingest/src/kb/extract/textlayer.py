"""Text-layer extraction for born-digital pages. Free, local, page-anchored.

Output: <work>/extracted/<sha256>.jsonl, one line per page: {"page": 1-based, "text": str, "chars": int}.
Pages without a usable text layer are listed in "scanned_pages" in the first line's sibling file
<sha256>.meta.json so the OCR router can pick them up. Idempotent: existing outputs are skipped.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

MIN_CHARS = 200


def extract_one(args: tuple[str, str, str]) -> dict:
    sha, abs_path, out_dir = args
    out = Path(out_dir) / f"{sha}.jsonl"
    meta = Path(out_dir) / f"{sha}.meta.json"
    if out.exists() and meta.exists():
        return {"sha": sha, "skipped": True}
    try:
        import pymupdf
        pages, scanned = [], []
        with pymupdf.open(abs_path) as doc:
            for i, pg in enumerate(doc, 1):
                t = pg.get_text().strip()
                if len(t) >= MIN_CHARS:
                    pages.append({"page": i, "text": t, "chars": len(t)})
                else:
                    scanned.append(i)
            n = doc.page_count
        tmp = out.with_suffix(".tmp")
        tmp.write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in pages), encoding="utf-8")
        tmp.replace(out)
        meta.write_text(json.dumps({"sha": sha, "pages": n, "text_pages": len(pages),
                                    "scanned_pages": scanned}), encoding="utf-8")
        return {"sha": sha, "pages": n, "text_pages": len(pages)}
    except Exception as e:
        return {"sha": sha, "error": f"{type(e).__name__}: {str(e)[:100]}"}


def run(inventory: pd.DataFrame, data_root: Path, work_dir: Path, workers: int = 8) -> dict:
    out_dir = work_dir / "extracted"
    out_dir.mkdir(parents=True, exist_ok=True)
    sel = inventory[inventory.canonical & inventory.exclude_reason.isna()
                    & inventory.ext.eq(".pdf") & inventory.error.isna()]
    jobs = []
    for _, r in sel.iterrows():
        if "!/" in r.rel_path:
            zrel, member = r.rel_path.split("!/", 1)
            p = work_dir / "unzipped" / r.parent_sha256 / member
        else:
            p = data_root / r.rel_path
        jobs.append((r.sha256, str(p), str(out_dir)))
    done = errs = 0
    with ProcessPoolExecutor(workers) as ex:
        for i, res in enumerate(ex.map(extract_one, jobs, chunksize=4), 1):
            done += 1
            errs += "error" in res
            if i % 250 == 0:
                print(f"  extracted {i}/{len(jobs)} (errors {errs})", flush=True)
    return {"files": len(jobs), "errors": errs}
