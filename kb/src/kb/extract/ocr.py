"""OCR router for pages without a text layer. Idempotent, resumable, optionally capped.

Routes (D007): KB_OCR_ROUTE=all sends every scanned page and photo to Chandra (Datalab) fast.
KB_OCR_ROUTE=d002: scanned NOTES pages and every photo -> Datalab; the rest -> local RapidOCR. BOOK is never OCR'd. An optional department filter limits the run.
Output: <work>/ocr/<sha256>/<page>.json {text, extractor, cost_cents}.
"""
import json
import re
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

LOCAL_ORDER = ["PYQ", "QUESTION_BANK", "TUTORIAL", "ASSIGNMENT", "LAB_ASSIGNMENT", "LAB_MANUAL",
               "NOTES", "LECTURE_SLIDE", None]
CHANDRA_TYPES = {"NOTES"}
IMG_EXT = {".jpg", ".jpeg", ".png"}
DEPT_ALIASES = {"CSE": "CS", "HSS": "HS"}
_CODE_PREFIX = re.compile(r"^\s*([A-Za-z]{2})\s*-?\s*\d")


def _str(v) -> str:
    return "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v).strip()


def dept_of(r) -> str:
    """Department code (CS, ME, HS, ...) from the inventory row, else from a course-code prefix."""
    d = _str(getattr(r, "department", None)).upper()
    if d:
        return DEPT_ALIASES.get(d, d)
    for col in ("course_code", "course_raw"):
        m = _CODE_PREFIX.match(_str(getattr(r, col, None)))
        if m:
            d = m.group(1).upper()
            return DEPT_ALIASES.get(d, d)
    return ""


def sha_departments(inv: pd.DataFrame, depts: set[str] | None = None) -> dict[str, str]:
    """A file can sit in several folders, and dedup may pick a copy with no department (the flat
    bucket), so take the department from any copy of the same file, preferring one in `depts`."""
    sha_dept = {}
    for r in inv.itertuples(index=False):
        d = dept_of(r)
        if d and not sha_dept.get(r.sha256):
            sha_dept[r.sha256] = d
        elif d and depts is not None and d in depts and sha_dept[r.sha256] not in depts:
            sha_dept[r.sha256] = d
    return sha_dept


def _src_path(r, data_root: Path, work_dir: Path) -> Path:
    if "!/" in r.rel_path:
        return work_dir / "unzipped" / r.parent_sha256 / r.rel_path.split("!/", 1)[1]
    return data_root / r.rel_path


def plan(inv: pd.DataFrame, data_root: Path, work_dir: Path, chandra_cap: int,
         depts: set[str] | None = None, report: dict | None = None, route: str = "d002"):
    """Returns (chandra_jobs, local_jobs); each job = (sha, abs_path, page or 0 for an image).

    route: "d002" = notes and photos to Datalab, the rest local; "all" = every page to Datalab.
    chandra_cap: -1 = unlimited, 0 = none. depts: keep only these departments (None = all).
    report, if given, is filled with pending page counts per department and engine, plus
    the number of files skipped because no department could be found.
    """
    ex = work_dir / "extracted"
    sel = inv[inv.canonical & inv.exclude_reason.isna() & inv.error.isna()]
    rep = report if report is not None else {}
    rep.setdefault("pages", {})
    rep.setdefault("files_no_dept", 0)
    sha_dept = sha_departments(inv, depts)
    chandra, local = [], []
    for r in sel.itertuples(index=False):
        if r.doc_type == "BOOK":
            continue
        d = sha_dept.get(r.sha256, "")
        if depts is not None and d not in depts:
            if not d:
                rep["files_no_dept"] += 1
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
        if not jobs:
            continue
        to_datalab = route == "all" or r.doc_type in CHANDRA_TYPES or r.ext in IMG_EXT
        engine = "chandra" if to_datalab else "local"
        (chandra if engine == "chandra" else local).append((r.doc_type, jobs))
        key = f"{d or '?'}:{engine}"
        rep["pages"][key] = rep["pages"].get(key, 0) + len(jobs)
    all_c = [j for _, js in chandra for j in js]
    flat_c = all_c if chandra_cap < 0 else all_c[:chandra_cap]
    order = {t: i for i, t in enumerate(LOCAL_ORDER)}
    local.sort(key=lambda x: order.get(x[0], len(order)))
    flat_l = [j for _, js in local for j in js]
    # pages beyond the cap fall back to local OCR
    capped = set(flat_c)
    flat_l += [j for j in all_c if j not in capped]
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


def _status(e) -> int | None:
    return getattr(e, "status_code", None)


# Words that mean the account is out, not just "slow down". Not "limit"/"exceed": "Rate limit exceeded" is transient.
_QUOTA_WORDS = ("quota", "credit", "balance", "payment", "insufficient")


def _is_exhausted(e) -> bool:
    """The key can't go on: rejected (401/403), out of credit (402), or a 429 that names a quota."""
    s = _status(e)
    if s in (401, 402, 403):
        return True
    return s == 429 and any(w in str(e).lower() for w in _QUOTA_WORDS)


def _is_transient(e) -> bool:
    s = _status(e)
    name = type(e).__name__
    return s == 429 or (s is not None and s >= 500) or name == "DatalabTimeoutError" or (
        s is None and name == "DatalabAPIError")


async def _in_daemon_thread(fn, *args):
    """Like asyncio.to_thread, but a daemon thread, so Ctrl-C during a pause exits at once."""
    import asyncio
    import threading
    loop = asyncio.get_running_loop()
    fut = loop.create_future()

    def run():
        try:
            res = fn(*args)
            loop.call_soon_threadsafe(lambda: fut.done() or fut.set_result(res))
        except BaseException as e:  # noqa: BLE001
            loop.call_soon_threadsafe(lambda: fut.done() or fut.set_exception(e))

    threading.Thread(target=run, daemon=True).start()
    return await fut


def _default_client(key: str):
    from datalab_sdk import AsyncDatalabClient
    return AsyncDatalabClient(api_key=key)


async def _convert(client, png: Path):
    from datalab_sdk import ConvertOptions
    r = await client.convert(str(png), options=ConvertOptions(
        mode="fast", output_format="markdown", disable_image_extraction=True))
    return r.markdown or "", (r.cost_breakdown or {}).get("final_cost_cents", 0) or 0


def _page_done(work_dir: Path, job) -> bool:
    return (work_dir / "ocr" / job[0] / f"{job[2]}.json").exists()


def _page_process(convert):
    """Per-page unit of work: render one page to PNG, convert it, save it. Returns (pages, cents)."""
    async def process(job, client, work_dir: Path):
        sha, path, page = job
        tmp = work_dir / "ocr" / "_tmp" / f"{sha}_{page}.png"
        try:
            tmp.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_bytes(_render(path, page))
            text, cents = await convert(client, tmp)
            _save(work_dir, sha, page, text, "chandra-fast", cents)
            return 1, cents
        finally:
            tmp.unlink(missing_ok=True)
    return process


def run_chandra(jobs, work_dir: Path, keyring, concurrency: int = 4, make_client=_default_client,
                convert=_convert, max_transient: int = 6, backoff: float = 2.0, log_every: int = 25,
                process=None, is_done=_page_done, total_pages: int | None = None) -> dict:
    """OCR jobs through Datalab. When the key is exhausted the run pauses, asks the keyring for a
    new key (paste or edit the key file), and carries on. Finished work is never redone.

    A job is a page (default) or, with `process`/`is_done` from kb.extract.docs, a document chunk.
    `process(job, client, work_dir)` returns (pages saved, cents)."""
    import asyncio

    from .keys import mask
    process = process or _page_process(convert)
    stats = {"done": 0, "failed": 0, "cents": 0.0, "keys_used": 0}
    fail_log = work_dir / "ocr" / "_failed.jsonl"
    todo = [j for j in jobs if not is_done(work_dir, j)]
    if not todo:
        return stats
    total = total_pages if total_pages is not None else len(todo)

    async def main():
        st = {"key": keyring.current()}
        st["client"] = make_client(st["key"])
        if hasattr(st["client"], "__aenter__"):
            await st["client"].__aenter__()
        print(f"[ocr] {len(todo)} jobs ({total} pages) to send; key {mask(st['key'])}", flush=True)
        ready = asyncio.Event()
        ready.set()
        swap = asyncio.Lock()
        sem = asyncio.Semaphore(concurrency)

        async def exhausted(bad_key, err):
            async with swap:
                if st["key"] != bad_key:
                    return  # another page already swapped the key
                ready.clear()
                keyring.mark_spent(bad_key)
                reason = (f"Key {mask(bad_key)} stopped working (HTTP {_status(err)}: "
                          f"{type(err).__name__}) after {stats['done']} pages done this run.")
                new = await _in_daemon_thread(keyring.next_key, reason)
                old = st["client"]
                if hasattr(old, "close"):
                    try:
                        await old.close()
                    except Exception:  # noqa: BLE001
                        pass
                st["key"], st["client"] = new, make_client(new)
                if hasattr(st["client"], "__aenter__"):
                    await st["client"].__aenter__()
                ready.set()

        def fail(job, err):
            stats["failed"] += 1
            fail_log.parent.mkdir(parents=True, exist_ok=True)
            with fail_log.open("a") as f:
                f.write(json.dumps({"sha": job[0], "path": str(job[1]), "page": job[2],
                                    "error": type(err).__name__, "status": _status(err),
                                    "msg": str(err)[:200]}, default=str) + "\n")

        last_log = {"at": 0}

        async def one(j):
            transient = 0
            async with sem:
                while True:
                    await ready.wait()
                    key, client = st["key"], st["client"]
                    try:
                        n, cents = await process(j, client, work_dir)
                        stats["done"] += n
                        stats["cents"] += cents
                        if stats["done"] - last_log["at"] >= log_every:
                            last_log["at"] = stats["done"]
                            print(f"[ocr] chandra {stats['done']}/{total} pages, failed jobs {stats['failed']}, "
                                  f"cents {stats['cents']:.1f}, key {mask(st['key'])}", flush=True)
                        return
                    except Exception as e:  # noqa: BLE001
                        if _is_exhausted(e):
                            await exhausted(key, e)
                            continue
                        if _is_transient(e) and transient < max_transient:
                            transient += 1
                            await asyncio.sleep(backoff * 2 ** transient)
                            continue
                        fail(j, e)
                        return

        try:
            await asyncio.gather(*(one(j) for j in todo))
        finally:
            if hasattr(st["client"], "close"):
                try:
                    await st["client"].close()
                except Exception:  # noqa: BLE001
                    pass

    import sys
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())  # avoids WinError 995 aborts
    for _ in range(8):  # outer retries after a crash: finished pages are skipped
        todo = [j for j in todo if not is_done(work_dir, j)]
        if not todo:
            break
        try:
            asyncio.run(main())
            break
        except KeyboardInterrupt:
            print("\n[ocr] Stopped. Finished pages are saved; run the same command to resume.", flush=True)
            stats["stopped"] = True
            break
        except Exception as e:  # noqa: BLE001
            print(f"[ocr] chandra crashed ({type(e).__name__}); retrying", flush=True)
            time.sleep(5)
    stats["keys_used"] = keyring.used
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
