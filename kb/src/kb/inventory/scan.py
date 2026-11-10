"""Inventory: hash, analyse and deduplicate every file under the raw data root.

Read-only on the data root. Zip members are extracted to the work dir (never the data root).
"""
import hashlib
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from .classify import CANON_RANK, classify, exclusion

MAX_ZIP_UNCOMPRESSED = 2 * 1024**3
TEXT_CHARS = 200
SKIP_HASH_EXT = {".avi"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def analyse(args: tuple[str, str]) -> dict:
    """args = (abs_path, rel_path). Runs in a worker process."""
    abs_path, rel_path = args
    p = Path(abs_path)
    row = {"rel_path": rel_path, "size": None, "sha256": None, "pdf_pages": None,
           "text_layer_pages": None, "error": None}
    try:
        row["size"] = p.stat().st_size
        row["sha256"] = sha256_file(p)
        if p.suffix.lower() == ".pdf":
            import pymupdf
            with pymupdf.open(p) as doc:
                row["pdf_pages"] = doc.page_count
                row["text_layer_pages"] = sum(
                    1 for pg in doc if len(pg.get_text().strip()) > TEXT_CHARS)
    except Exception as e:  # keep going; failures are data
        row["error"] = f"{type(e).__name__}: {str(e)[:120]}"
    return row


def safe_extract_zip(zpath: Path, dest: Path) -> tuple[list[Path], str | None]:
    """Extract with zip-slip and size guards. Returns (files, problem)."""
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    out: list[Path] = []
    with zipfile.ZipFile(zpath) as z:
        infos = z.infolist()
        if sum(i.file_size for i in infos) > MAX_ZIP_UNCOMPRESSED:
            return [], "zip_too_large"
        for info in infos:
            if info.is_dir():
                continue
            target = (dest / info.filename).resolve()
            if root not in target.parents:
                return out, "zip_slip_rejected"
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(target, "wb") as dst:
                dst.write(src.read())
            out.append(target)
    return out, None


def build_inventory(data_root: Path, work_dir: Path, workers: int = 8) -> pd.DataFrame:
    all_files = sorted(p for p in data_root.rglob("*") if p.is_file())
    jobs, skipped = [], []
    for p in all_files:
        rel = p.relative_to(data_root).as_posix()
        if p.suffix.lower() in SKIP_HASH_EXT or p.name.lower() == ".ds_store":
            skipped.append({"rel_path": rel, "size": p.stat().st_size, "sha256": None,
                            "pdf_pages": None, "text_layer_pages": None, "error": None})
        else:
            jobs.append((str(p), rel))
    rows = list(skipped)
    with ProcessPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(analyse, jobs, chunksize=8), 1):
            rows.append(r)
            if i % 500 == 0:
                print(f"  analysed {i}/{len(jobs)}", flush=True)

    # zips: expand into the work dir, analyse members one level deep (nested zips not expanded)
    for zr in [r for r in rows if r["rel_path"].lower().endswith(".zip") and r["sha256"]]:
        dest = work_dir / "unzipped" / zr["sha256"]
        try:
            files, problem = safe_extract_zip(data_root / zr["rel_path"], dest)
        except Exception as e:
            zr["error"] = f"zip: {type(e).__name__}"
            continue
        if problem:
            zr["error"] = problem
        for f in sorted(files):
            m = analyse((str(f), f"{zr['rel_path']}!/{f.relative_to(dest).as_posix()}"))
            m["parent_sha256"] = zr["sha256"]
            rows.append(m)

    df = pd.DataFrame(rows)
    if "parent_sha256" not in df:
        df["parent_sha256"] = None
    cls = pd.DataFrame([classify(r.split("!/")[0]) for r in df["rel_path"]], index=df.index)
    df = pd.concat([df, cls], axis=1)
    ex_ = [exclusion(r.split("!/")[-1]) for r in df["rel_path"]]
    df["exclude_reason"] = [e[0] for e in ex_]
    df["review_needed"] = [e[1] for e in ex_]
    df["shard"] = df["rel_path"].str.split("/").str[0]

    # dedup: one canonical per sha256 (best bucket first, then shortest path)
    df["_rank"] = df["bucket"].map(CANON_RANK).fillna(9)
    df["_len"] = df["rel_path"].str.len()
    df = df.sort_values(["_rank", "_len", "rel_path"], kind="stable")
    has = df["sha256"].notna()
    df["canonical"] = has & ~df["sha256"].duplicated(keep="first")
    df["dup_count"] = df.groupby("sha256")["sha256"].transform("size").where(has)
    df = df.drop(columns=["_rank", "_len"]).sort_values("rel_path").reset_index(drop=True)
    df["ship_candidate"] = False  # the product lead decides; never defaulted on
    return df
