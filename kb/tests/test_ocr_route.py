"""Privacy guard (D006): only scanned NOTES may go to the outside OCR service.

Exam papers, answer scripts, tutorials and any image whose type is not NOTES
can carry a student's handwritten name, so they must stay on local OCR.
"""
import json
from pathlib import Path

import pandas as pd

from kb.extract.ocr import CHANDRA_TYPES, plan


def _row(sha, doc_type, ext):
    return {"sha256": sha, "doc_type": doc_type, "ext": ext, "rel_path": f"{sha}{ext}",
            "parent_sha256": None, "canonical": True, "exclude_reason": None, "error": None}


def _inventory(tmp: Path) -> pd.DataFrame:
    rows = [
        _row("notes_pdf", "NOTES", ".pdf"),
        _row("notes_img", "NOTES", ".jpg"),
        _row("pyq_pdf", "PYQ", ".pdf"),
        _row("pyq_img", "PYQ", ".jpg"),
        _row("tut_img", "TUTORIAL", ".png"),
        _row("unknown_img", None, ".jpeg"),
    ]
    ex = tmp / "extracted"
    ex.mkdir(parents=True)
    for r in rows:
        if r["ext"] == ".pdf":
            (ex / f"{r['sha256']}.meta.json").write_text(json.dumps({"scanned_pages": [1, 2]}))
    return pd.DataFrame(rows)


def test_only_notes_reach_the_outside_service(tmp_path):
    chandra, local = plan(_inventory(tmp_path), tmp_path, tmp_path, chandra_cap=10_000)
    sent = {sha for sha, _, _ in chandra}
    assert sent == {"notes_pdf", "notes_img"}
    kept_local = {sha for sha, _, _ in local}
    assert {"pyq_pdf", "pyq_img", "tut_img", "unknown_img"} <= kept_local


def test_allow_list_is_notes_only():
    assert CHANDRA_TYPES == {"NOTES"}
