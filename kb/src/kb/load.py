"""Load the document inventory into Postgres. The loader is idempotent.

Course codes go into the database as aliases (CSX07), never the institute's codes (kg/SCHEMA.md, tech-1 2026-11-13):
every code-bearing column passes through pipeline/codes.py to_alias(). dev_path keeps the raw path: it is a dev-only
locator, never exported, and the file could not be found without it.
"""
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
