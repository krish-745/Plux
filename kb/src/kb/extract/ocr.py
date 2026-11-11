"""OCR router for pages without a text layer. Idempotent, budget-capped, resumable.

Routes (D002, narrowed by D006): only scanned NOTES (pages or photos) -> Chandra fast (capped);
everything else, including any exam paper, answer script or image of another type -> local RapidOCR.
BOOK is never OCR'd. Output: <work>/ocr/<sha256>/<page>.json {text, extractor, cost_cents}.
"""
import json
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import pandas as pd

LOCAL_ORDER = ["PYQ", "QUESTION_BANK", "TUTORIAL", "ASSIGNMENT", "LAB_ASSIGNMENT", "LAB_MANUAL",
               "NOTES", "LECTURE_SLIDE", None]
CHANDRA_TYPES = {"NOTES"}
IMG_EXT = {".jpg", ".jpeg", ".png"}


def _src_path(r, data_root: Path, work_dir: Path) -> Path:
    if "!/" in r.rel_path:
        return work_dir / "unzipped" / r.parent_sha256 / r.rel_path.split("!/", 1)[1]
    return data_root / r.rel_path


def plan(inv: pd.DataFrame, data_root: Path, work_dir: Path, chandra_cap: int):
    """Returns (chandra_jobs, local_jobs); each job = (sha, abs_path, page or 0 for an image)."""
    ex = work_dir / "extracted"
    sel = inv[inv.canonical & inv.exclude_reason.isna() & inv.error.isna()]
    chandra, local = [], []
    for _, r in sel.iterrows():
        if r.doc_type == "BOOK":
            continue
        p = _src_path(r, data_root, work_dir)
        if r.ext in IMG_EXT:
            jobs = [(r.sha256, str(p), 0)]
        elif r.ext == ".pdf" and (ex / f"{r.sha256}.meta.json").exists():
            scanned = json.loads((ex / f"{r.sha256}.meta.json").read_text())["scanned_pages"]
            jobs = [(r.sha256, str(p), pg) for pg in scanned]
        else:
            continue
        jobs = [j for j in jobs if not (work_dir / "ocr" / j[0] / f"{j[2]}.json").exists()]
        # D006: type alone decides. An image is not a reason to send a file out.
        if r.doc_type in CHANDRA_TYPES:
            chandra.append((r.doc_type, jobs))
        else:
            local.append((r.doc_type, jobs))
    flat_c = [j for _, js in chandra for j in js][:chandra_cap]
    order = {t: i for i, t in enumerate(LOCAL_ORDER)}
    local.sort(key=lambda x: order.get(x[0], len(order)))
    flat_l = [j for _, js in local for j in js]
    # notes beyond the cap fall back to local OCR
    capped = {j for j in flat_c}
    flat_l += [j for _, js in chandra for j in js if j not in capped]
    return flat_c, flat_l


def _render(path: str, page: int) -> bytes:
    if page == 0:
        return Path(path).read_bytes()
    import pymupdf
    with pymupdf.open(path) as doc:
        return doc[page - 1].get_pixmap(dpi=170).tobytes("png")


def _save(work_dir: Path, sha: str, page: int, text: str, extractor: str, cents: float):
    d = work_dir / "ocr" / sha
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f"{page}.tmp"
    tmp.write_text(json.dumps({"text": text, "extractor": extractor, "cost_cents": cents}, ensure_ascii=False),
                   encoding="utf-8")
    tmp.replace(d / f"{page}.json")


def run_chandra(jobs, work_dir: Path, api_key: str, concurrency: int = 4) -> dict:
    import asyncio

    from datalab_sdk import AsyncDatalabClient, ConvertOptions
    stats = {"done": 0, "failed": 0, "cents": 0.0}

    async def main():
        sem = asyncio.Semaphore(concurrency)
        async with AsyncDatalabClient(api_key=api_key) as client:
            async def one(j):
                sha, path, page = j
                async with sem:
                    for attempt in range(3):
                        tmp = work_dir / "ocr" / "_tmp" / f"{sha}_{page}.png"
                        try:
                            tmp.parent.mkdir(parents=True, exist_ok=True)
                            tmp.write_bytes(_render(path, page))
                            r = await client.convert(str(tmp), options=ConvertOptions(
                                mode="fast", output_format="markdown", disable_image_extraction=True))
                            cents = (r.cost_breakdown or {}).get("final_cost_cents", 0) or 0
                            _save(work_dir, sha, page, r.markdown or "", "chandra-fast", cents)
                            stats["done"] += 1
                            stats["cents"] += cents
                            if stats["done"] % 100 == 0:
                                print(f"  chandra {stats['done']}/{len(jobs)} cents {stats['cents']:.1f}", flush=True)
                            return
                        except Exception:
                            await asyncio.sleep(2 ** attempt * 2)
                        finally:
                            tmp.unlink(missing_ok=True)
                    stats["failed"] += 1
            await asyncio.gather(*(one(j) for j in jobs))

    import sys
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())  # avoids WinError 995 aborts
    todo = list(jobs)
    for _ in range(8):  # outer retries: finished pages are skipped, so a crash only costs the in-flight ones
        todo = [j for j in todo if not (work_dir / "ocr" / j[0] / f"{j[2]}.json").exists()]
        if not todo:
            break
        jobs = todo
        try:
            asyncio.run(main())
        except BaseException as e:  # noqa: BLE001
            print(f"  chandra crashed ({type(e).__name__}); retrying", flush=True)
            time.sleep(5)
    return stats


_ENGINE = None


def _local_one(job):
    global _ENGINE
    sha, path, page = job
    work_dir = Path(_local_one.work_dir)
    if (work_dir / "ocr" / sha / f"{page}.json").exists():
        return 0
    try:
        if _ENGINE is None:
            from rapidocr_onnxruntime import RapidOCR
            _ENGINE = RapidOCR()
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False, dir=work_dir / "ocr") as f:
            f.write(_render(path, page))
        try:
            res, _ = _ENGINE(f.name)
        finally:
            Path(f.name).unlink(missing_ok=True)
        _save(work_dir, sha, page, "\n".join(x[1] for x in (res or [])), "rapidocr", 0.0)
        return 0
    except Exception:
        return 1


def _init(work_dir):
    _local_one.work_dir = str(work_dir)


def run_local(jobs, work_dir: Path, workers: int = 10) -> dict:
    (work_dir / "ocr").mkdir(parents=True, exist_ok=True)
    failed = 0
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(work_dir,)) as ex:
        for i, f in enumerate(ex.map(_local_one, jobs, chunksize=4), 1):
            failed += f
            if i % 200 == 0:
                print(f"  local {i}/{len(jobs)} failed {failed}", flush=True)
    return {"done": len(jobs) - failed, "failed": failed}
