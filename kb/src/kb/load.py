"""Load inventory, extracted pages and catalogue facts into Postgres. All loaders are idempotent.

Course codes go into the database as aliases (CSX07), never the institute's codes (kg/SCHEMA.md, tech-1 2026-11-13):
every code-bearing column passes through pipeline/codes.py to_alias(). dev_path keeps the raw path: it is a dev-only
locator, never exported, and the file could not be found without it.
"""
import json
import sys
from pathlib import Path

import pandas as pd
import psycopg

from .db import clean_title

NULL = lambda v: None if pd.isna(v) else v
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "pipeline"))
from codes import to_alias  # noqa: E402


def alias(v):
    """to_alias for a value that may be missing."""
    v = NULL(v)
    return to_alias(v) if isinstance(v, str) else v


def load_documents(conn: psycopg.Connection, inv: pd.DataFrame) -> int:
    sel = inv[inv.canonical & inv.exclude_reason.isna() & inv.error.isna()]
    rows = []
    for r in sel.itertuples():
        rows.append((r.sha256, alias(clean_title(r.rel_path)), NULL(r.doc_type), r.bucket, NULL(r.department),
                     alias(r.course_code), alias(r.course_raw),
                     None if pd.isna(r.exam_year) else int(r.exam_year), NULL(r.semester), NULL(r.exam_kind),
                     None if pd.isna(r.pdf_pages) else int(r.pdf_pages), r.rel_path))
    with conn.cursor() as cur:
        cur.executemany(
            """INSERT INTO documents (sha256,title,doc_type,bucket,department,course_code,course_raw,
                                      exam_year,semester,exam_kind,page_count,dev_path)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (sha256) DO UPDATE SET title=EXCLUDED.title, doc_type=EXCLUDED.doc_type,
                 bucket=EXCLUDED.bucket, department=EXCLUDED.department, course_code=EXCLUDED.course_code,
                 course_raw=EXCLUDED.course_raw, exam_year=EXCLUDED.exam_year, semester=EXCLUDED.semester,
                 exam_kind=EXCLUDED.exam_kind, page_count=EXCLUDED.page_count, dev_path=EXCLUDED.dev_path""",
            rows)
    conn.commit()
    return len(rows)


def load_pages(conn: psycopg.Connection, work_dir: Path) -> dict:
    """Text-layer pages from extracted/*.jsonl and OCR pages from ocr/<sha>/<page>.json."""
    ids = dict(conn.execute("SELECT sha256, id FROM documents").fetchall())
    batch, n_text, n_ocr = [], 0, 0

    def flush():
        if batch:
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO document_pages (document_id,page,text,extractor,quality_flag) "
                    "VALUES (%s,%s,%s,%s,%s) ON CONFLICT (document_id,page) DO NOTHING", batch)
            conn.commit()
            batch.clear()

    for f in (work_dir / "extracted").glob("*.jsonl"):
        did = ids.get(f.stem)
        if not did:
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    p = json.loads(line)
                except json.JSONDecodeError:
                    continue
                batch.append((did, p["page"], p["text"].replace("\x00", ""), "textlayer", "ok"))
                n_text += 1
        if len(batch) > 2000:
            flush()
    ocr_dir = work_dir / "ocr"
    if ocr_dir.exists():
        for d in ocr_dir.iterdir():
            did = ids.get(d.name)
            if not did or not d.is_dir():
                continue
            for pf in d.glob("*.json"):
                try:
                    o = json.loads(pf.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    continue  # being written right now; the next load picks it up
                text = (o["text"] or "").replace("\x00", "")
                if text.strip():
                    batch.append((did, int(pf.stem) or 1, text, o["extractor"],
                                  "ok" if len(text) > 80 else "low_conf"))
                    n_ocr += 1
            if len(batch) > 2000:
                flush()
    flush()
    return {"textlayer_pages": n_text, "ocr_pages": n_ocr}


def load_courses(conn: psycopg.Connection, courses_json: Path) -> int:
    data = json.loads(courses_json.read_text(encoding="utf-8"))["data"]
    n = 0
    with conn.cursor() as cur:
        for c in data:
            code = to_alias(c["courseCode"].strip())
            cur.execute(
                """INSERT INTO courses (code,title,department,credits,description,academic_year,
                                        allowed_branches,external_ref,status)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'verified')
                   ON CONFLICT (code, curriculum_version) DO UPDATE SET title=EXCLUDED.title,
                     department=EXCLUDED.department, credits=EXCLUDED.credits,
                     description=EXCLUDED.description, academic_year=EXCLUDED.academic_year,
                     allowed_branches=EXCLUDED.allowed_branches, external_ref=EXCLUDED.external_ref""",
                (code, c["name"].strip(), code[:2], float(c["credits"]) if c.get("credits") else None,
                 c.get("description"), c.get("academicYear"), c.get("allowedBranch") or [], str(c["id"])))
            n += 1
    conn.commit()
    return n


def load_curricula(conn: psycopg.Connection, data_root: Path) -> dict:
    """Programmes and programme_courses from the B.Tech curriculum PDFs.

    A semester's rows are `verified` only when their credits sum to the printed TOTAL; every other
    row (mismatching semesters, elective groups) stays `proposed` until a person checks it.
    """
    import re

    from .catalogue.curricula import parse_pdf
    done, stats = set(), {"programmes": 0, "rows_verified": 0, "rows_proposed": 0, "new_courses": 0}
    for pdf in sorted(data_root.rglob("course-curriculum/*/*B.Tech*.pdf")):
        if pdf.name in done:
            continue
        done.add(pdf.name)
        parsed = parse_pdf(pdf)
        dept = pdf.parent.name.split("_")[0]
        slug = re.sub(r"[^a-z0-9]+", "-", pdf.stem.lower()).strip("-")
        name = pdf.stem.split("_", 1)[-1]
        sha_row = conn.execute("SELECT id FROM documents WHERE bucket='curriculum' AND title=%s",
                               (re.sub(r"^(\d{13}[-_])+", "", pdf.stem),)).fetchone()
        doc_id = sha_row[0] if sha_row else None
        pid = conn.execute(
            """INSERT INTO programmes (slug,name,degree,department,source_document_id) VALUES (%s,%s,'B.Tech',%s,%s)
               ON CONFLICT (slug) DO UPDATE SET name=EXCLUDED.name RETURNING id""",
            (slug, name, dept, doc_id)).fetchone()[0]
        stats["programmes"] += 1
        ok_sem = {c["semester"] for c in parsed["checks"] if c["ok"]}
        for r in parsed["rows"]:
            if not r["code"]:
                continue
            code = r["code"].split("/")[0]
            if "X" in code[2:] or not code[4:6].isdigit():
                continue  # generic slot such as HS21XX, not a course
            code = to_alias(code)  # after the slot check: an alias has an X in it too
            cid = conn.execute("SELECT id FROM courses WHERE code=%s AND curriculum_version='current'",
                               (code,)).fetchone()
            if cid is None:
                cid = conn.execute(
                    """INSERT INTO courses (code,title,department,credits,ltp,source_document_id,source_page,status)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,'proposed') RETURNING id""",
                    (code, r["title"], code[:2], r["C"], f"{r['L']:g}-{r['T']:g}-{r['P']:g}",
                     doc_id, r["page"])).fetchone()
                stats["new_courses"] += 1
            cid = cid[0]
            status = "verified" if r["semester"] in ok_sem else "proposed"
            conn.execute(
                """INSERT INTO programme_courses (programme_id,course_id,semester,course_type,source_document_id,
                                                  source_page,status)
                   VALUES (%s,%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (programme_id,course_id) DO UPDATE SET semester=EXCLUDED.semester,
                     status=EXCLUDED.status""",
                (pid, cid, r["semester"], "core" if r["semester"] else "elective", doc_id, r["page"], status))
            stats["rows_verified" if status == "verified" else "rows_proposed"] += 1
    conn.commit()
    return stats
