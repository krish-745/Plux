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
    oc.add_argument("engine", choices=["plan", "chandra", "local"])
    oc.add_argument("--workers", type=int, default=10)
    oc.add_argument("--limit", type=int, default=0)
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
    if args.cmd == "ocr":
        import pandas as pd
        from .extract import ocr
        inv = pd.read_csv(s.kb_work_dir / "manifests" / "inventory.csv")
        c, l = ocr.plan(inv, s.kb_data_root, s.kb_work_dir, s.kb_chandra_max_pages)
        if args.limit:
            c, l = c[:args.limit], l[:args.limit]
        if args.engine == "plan":
            print({"chandra_pages": len(c), "local_pages": len(l),
                   "chandra_cost_usd": round(len(c) * 0.003, 2)})
        elif args.engine == "chandra":
            print(ocr.run_chandra(c, s.kb_work_dir, s.chandra_api_key))
        else:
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
