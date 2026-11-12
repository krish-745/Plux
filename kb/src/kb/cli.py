import argparse
import sys

from .config import get_settings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="kb")
    sub = ap.add_subparsers(dest="cmd", required=True)
    inv = sub.add_parser("inventory", help="hash, analyse and dedupe the raw data (read-only)")
    inv.add_argument("--workers", type=int, default=8)
    ex = sub.add_parser("extract-text", help="extract born-digital page text (no OCR, no network)")
    ex.add_argument("--workers", type=int, default=8)
    oc = sub.add_parser("ocr", help="OCR pages without a text layer (chandra: capped; local: free)")
    oc.add_argument("engine", choices=["plan", "chandra", "local", "export-md", "more", "more-plan"])
    oc.add_argument("--workers", type=int, default=10)
    oc.add_argument("--limit", type=int, default=0)
    oc.add_argument("--concurrency", type=int, default=8)
    oc.add_argument("--txt", action="store_true", help="export-md: also write .txt files")
    oc.add_argument("--watch", action="store_true", help="more: keep watching the folder for new files")
    oc.add_argument("--interval", type=float, default=60, help="more --watch: seconds between scans")
    oc.add_argument("--min-age", type=float, default=60, help="more: skip files changed in the last N seconds")
    oc.add_argument("--depts", type=str, default=None, help="e.g. CS,ME,HS (default KB_OCR_DEPTS; ALL = every dept)")
    ld = sub.add_parser("load", help="migrate and load documents, pages and the catalogue into Postgres")
    ld.add_argument("--courses-json", type=str, default="")
    args = ap.parse_args(argv)
    s = get_settings()

    if args.cmd == "inventory":
        from .inventory.scan import build_inventory
        if not s.kb_data_root or not s.kb_work_dir:
            print("Set KB_DATA_ROOT and KB_WORK_DIR in kb/.env", file=sys.stderr)
            return 2
        out = s.kb_work_dir / "manifests"
        out.mkdir(parents=True, exist_ok=True)
        df = build_inventory(s.kb_data_root, s.kb_work_dir, args.workers)
        df.to_csv(out / "inventory.csv", index=False)
        print(f"wrote {len(df)} rows to {out / 'inventory.csv'}")
    if args.cmd == "extract-text":
        import pandas as pd
        from .extract.textlayer import run
        inv = pd.read_csv(s.kb_work_dir / "manifests" / "inventory.csv")
        print(run(inv, s.kb_data_root, s.kb_work_dir, args.workers))
    if args.cmd == "ocr" and args.engine in ("more", "more-plan"):
        from .extract import docs, more
        from .extract.keys import KeyRing
        root = s.kb_more_root or (s.kb_data_root / "Moreeee Data")
        out_dir = s.kb_ocr_out_dir or (s.kb_work_dir / "md")
        if args.engine == "more" and s.kb_datalab_key_file is None:
            print("Set KB_DATALAB_KEY_FILE in kb/.env (a file holding DATALABS_SECRET_KEY(S)=...)", file=sys.stderr)
            return 2
        ring = KeyRing(s.kb_datalab_key_file, s.kb_work_dir / "ocr" / "_spent_keys") if s.kb_datalab_key_file else None
        kw = dict(more_root=root, work_dir=s.kb_work_dir, out_dir=out_dir, ring=ring,
                  process=docs.make_process(docs.datalab_convert(s.kb_ocr_mode, s.kb_ocr_extras), s.kb_ocr_mode),
                  chunk=s.kb_ocr_chunk, concurrency=args.concurrency, limit=args.limit or None,
                  min_age=args.min_age, cost_per_page=0.00133 if s.kb_ocr_mode == "fast" else 0.004)
        if args.engine == "more-plan":
            more.run_more_once(plan_only=True, **kw)
        elif args.watch:
            more.watch_more(args.interval, **kw)
        else:
            more.run_more_once(force_export=True, **kw)
        return 0
    if args.cmd == "ocr":
        import pandas as pd
        from .extract import ocr
        inv = pd.read_csv(s.kb_work_dir / "manifests" / "inventory.csv")
        raw = s.kb_ocr_depts if args.depts is None else args.depts
        depts = None if raw.strip().upper() in ("", "ALL") else {d.strip().upper() for d in raw.split(",") if d.strip()}
        out_dir = s.kb_ocr_out_dir or (s.kb_work_dir / "md")
        if args.engine == "export-md":
            from .extract import docs
            n = docs.export_md(inv, s.kb_work_dir, out_dir, depts)
            if args.txt:
                docs.export_md(inv, s.kb_work_dir, out_dir, depts, txt=True)
            print(f"wrote {n} documents to {out_dir}")
            return 0
        if s.kb_ocr_route == "all":
            from .extract import docs
            rep = {}
            jobs, total = docs.plan_docs(inv, s.kb_data_root, s.kb_work_dir, depts, s.kb_ocr_chunk, rep)
            if args.limit:
                jobs = jobs[:args.limit]
                total = sum((j[2][1] - j[2][0] + 1) if j[2] else 1 for j in jobs)
            print({"route": "all (whole documents)", "mode": s.kb_ocr_mode, "depts": sorted(depts) if depts else "all",
                   "pending_pages": rep["pages"], "pdfs_without_meta": rep["pdf_without_meta"],
                   "requests": len(jobs), "pages": total,
                   "cost_usd_est": round(total * (0.00133 if s.kb_ocr_mode == "fast" else 0.004), 2)}, flush=True)
            if args.engine == "chandra":
                from .extract.keys import KeyRing
                if s.kb_datalab_key_file is None:
                    print("Set KB_DATALAB_KEY_FILE in kb/.env (a file holding DATALABS_SECRET_KEY=...)", file=sys.stderr)
                    return 2
                ring = KeyRing(s.kb_datalab_key_file, s.kb_work_dir / "ocr" / "_spent_keys")
                proc = docs.make_process(docs.datalab_convert(s.kb_ocr_mode, s.kb_ocr_extras), s.kb_ocr_mode)
                print(ocr.run_chandra(jobs, s.kb_work_dir, ring, concurrency=args.concurrency, process=proc,
                                      is_done=docs.job_done, total_pages=total), flush=True)
                n = docs.export_md(inv, s.kb_work_dir, out_dir, depts)
                print(f"[ocr] wrote {n} readable documents to {out_dir}", flush=True)
            return 0
        rep = {}
        c, l = ocr.plan(inv, s.kb_data_root, s.kb_work_dir, s.kb_chandra_max_pages, depts, rep,
                        s.kb_ocr_route)
        if args.limit:
            c, l = c[:args.limit], l[:args.limit]
        print({"route": s.kb_ocr_route, "depts": sorted(depts) if depts else "all", "pending_pages": rep["pages"],
               "files_skipped_no_dept": rep["files_no_dept"], "chandra_pages": len(c), "local_pages": len(l),
               "chandra_cost_usd_est": round(len(c) * 0.00133, 2)}, flush=True)
        if args.engine == "chandra":
            from .extract.keys import KeyRing
            key_file = s.kb_datalab_key_file
            if key_file is None:
                print("Set KB_DATALAB_KEY_FILE in kb/.env (a file holding DATALABS_SECRET_KEY=...)", file=sys.stderr)
                return 2
            ring = KeyRing(key_file, s.kb_work_dir / "ocr" / "_spent_keys")
            print(ocr.run_chandra(c, s.kb_work_dir, ring, concurrency=args.concurrency))
        elif args.engine == "local":
            print(ocr.run_local(l, s.kb_work_dir, args.workers))
    if args.cmd == "load":
        import pandas as pd
        from pathlib import Path
        from . import db, load
        inv = pd.read_csv(s.kb_work_dir / "manifests" / "inventory.csv")
        with db.connect() as conn:
            print("migrations:", db.migrate(conn))
            print("documents:", load.load_documents(conn, inv))
            print("pages:", load.load_pages(conn, s.kb_work_dir))
            cj = Path(args.courses_json) if args.courses_json else next(s.kb_data_root.rglob("courses.json"))
            print("courses:", load.load_courses(conn, cj))
            print("curricula:", load.load_curricula(conn, s.kb_data_root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
