"""OCR routing (D002; D006 reverted by D007), the department filter and the page cap.

Notes and every photo go to Datalab; scanned PDF pages of other types stay on local OCR; BOOK
is never OCR'd. The department filter keeps CS (incl. AI), ME and HS when asked.
"""
import json
from pathlib import Path

import pandas as pd

from kb.extract.ocr import CHANDRA_TYPES, plan


def _row(sha, doc_type, ext, department=None, course_code=None, course_raw=None):
    return {"sha256": sha, "doc_type": doc_type, "ext": ext, "rel_path": f"{sha}{ext}",
            "parent_sha256": None, "canonical": True, "exclude_reason": None, "error": None,
            "department": department, "course_code": course_code, "course_raw": course_raw}


def _inventory(tmp: Path, rows) -> pd.DataFrame:
    ex = tmp / "extracted"
    ex.mkdir(parents=True, exist_ok=True)
    for r in rows:
        if r["ext"] == ".pdf":
            (ex / f"{r['sha256']}.meta.json").write_text(json.dumps({"scanned_pages": [1, 2]}))
    return pd.DataFrame(rows)


ROUTE_ROWS = [
    _row("notes_pdf", "NOTES", ".pdf"),
    _row("notes_img", "NOTES", ".jpg"),
    _row("pyq_pdf", "PYQ", ".pdf"),
    _row("pyq_img", "PYQ", ".jpg"),
    _row("tut_img", "TUTORIAL", ".png"),
    _row("book_pdf", "BOOK", ".pdf"),
]


def test_notes_and_photos_go_to_datalab(tmp_path):
    chandra, local = plan(_inventory(tmp_path, ROUTE_ROWS), tmp_path, tmp_path, chandra_cap=-1)
    assert {s for s, _, _ in chandra} == {"notes_pdf", "notes_img", "pyq_img", "tut_img"}
    assert {s for s, _, _ in local} == {"pyq_pdf"}
    assert CHANDRA_TYPES == {"NOTES"}


def test_cap_minus_one_is_unlimited_and_zero_is_none(tmp_path):
    inv = _inventory(tmp_path, ROUTE_ROWS)
    c_all, _ = plan(inv, tmp_path, tmp_path, chandra_cap=-1)
    c_none, l_none = plan(inv, tmp_path, tmp_path, chandra_cap=0)
    assert len(c_all) == 5  # notes_pdf has 2 scanned pages + 3 photos
    assert c_none == [] and len(l_none) == 5 + 2  # capped pages fall back to local


def test_finished_pages_are_not_planned_again(tmp_path):
    inv = _inventory(tmp_path, ROUTE_ROWS)
    (tmp_path / "ocr" / "notes_img").mkdir(parents=True)
    (tmp_path / "ocr" / "notes_img" / "0.json").write_text("{}")
    chandra, _ = plan(inv, tmp_path, tmp_path, chandra_cap=-1)
    assert "notes_img" not in {s for s, _, _ in chandra}


def test_department_filter_keeps_cs_me_hs(tmp_path):
    rows = [
        _row("cs", "NOTES", ".jpg", department="CS"),
        _row("cse", "PYQ", ".jpg", department="CSE"),
        _row("me", "NOTES", ".jpg", department="ME"),
        _row("hss", "PYQ", ".jpg", department="HSS"),
        _row("hs_code_only", "PYQ", ".jpg", course_raw="HS -201"),
        _row("cs_code_only", "NOTES", ".jpg", course_code="CS2203"),
        _row("ee", "NOTES", ".jpg", department="EE"),
        _row("ma_code_only", "PYQ", ".jpg", course_raw="MA 101"),
        _row("nothing", "NOTES", ".jpg"),
    ]
    rep = {}
    chandra, local = plan(_inventory(tmp_path, rows), tmp_path, tmp_path, -1, {"CS", "ME", "HS"}, rep)
    kept = {s for s, _, _ in chandra + local}
    assert kept == {"cs", "cse", "me", "hss", "hs_code_only", "cs_code_only"}
    assert rep["files_no_dept"] == 1
    assert rep["pages"] == {"CS:chandra": 3, "ME:chandra": 1, "HS:chandra": 2}


def test_no_filter_keeps_everything(tmp_path):
    rows = [_row("ee", "NOTES", ".jpg", department="EE"), _row("x", "NOTES", ".jpg")]
    chandra, _ = plan(_inventory(tmp_path, rows), tmp_path, tmp_path, -1, None)
    assert len(chandra) == 2


def test_department_comes_from_any_copy_of_the_file(tmp_path):
    canon = _row("dup", "NOTES", ".jpg")  # flat-bucket copy: no department, picked as canonical
    other = dict(_row("dup", "NOTES", ".jpg", department="CS"), canonical=False, rel_path="B.Tech/CS/dup.jpg")
    chandra, _ = plan(_inventory(tmp_path, [canon, other]), tmp_path, tmp_path, -1, {"CS"})
    assert [s for s, _, _ in chandra] == ["dup"]


def test_route_all_sends_every_page_to_datalab(tmp_path):
    chandra, local = plan(_inventory(tmp_path, ROUTE_ROWS), tmp_path, tmp_path, -1, route="all")
    assert {s for s, _, _ in chandra} == {"notes_pdf", "notes_img", "pyq_pdf", "pyq_img", "tut_img"}
    assert local == []
