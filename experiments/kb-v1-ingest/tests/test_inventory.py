import zipfile
from pathlib import Path

import pymupdf

from kb.inventory.classify import classify, exclusion
from kb.inventory.scan import build_inventory, safe_extract_zip


def _pdf(path: Path, text: str):
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text * 40)
    doc.save(path)


def make_tree(root: Path) -> Path:
    d = root / "shardA" / "academic_Structured_Scraped_Data" / "B.Tech" / "CS" / "CS2101 - Algo" / "PYQ"
    d.mkdir(parents=True)
    _pdf(d / "mse.pdf", "Explain recursion and big O notation. ")
    flat = root / "shardA" / "academic Scraped Files"
    flat.mkdir(parents=True)
    (flat / "1770000000000-mse.pdf").write_bytes((d / "mse.pdf").read_bytes())  # duplicate
    _pdf(flat / "scan.pdf", "")  # no text layer
    (flat / "RESUME.pptx").write_bytes(b"x")
    (flat / ".DS_Store").write_bytes(b"x")
    with zipfile.ZipFile(flat / "evil.zip", "w") as z:
        z.writestr("../escape.txt", "no")
    return root


def test_classify_structured():
    c = classify("s/academic_Structured_Scraped_Data/B.Tech/CS/CS2101 - Algo/PYQ/a.pdf")
    assert (c["bucket"], c["course_code"], c["doc_type"], c["department"]) == (
        "structured", "CS2101", "PYQ", "CS")


def test_exclusions():
    assert exclusion("x/RESUME.pptx")[0] == "personal_document"
    assert exclusion("x/Cover Letter.pdf")[0] == "personal_document"
    assert exclusion("x/.DS_Store")[0] == "junk_or_video"
    assert exclusion("x/foundry report.pdf") == (None, True)
    assert exclusion("x/Lecture_2.pdf") == (None, False)


def test_zip_slip_rejected(tmp_path):
    z = tmp_path / "e.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("../escape.txt", "no")
    _, problem = safe_extract_zip(z, tmp_path / "out")
    assert problem == "zip_slip_rejected"
    assert not (tmp_path / "escape.txt").exists()


def test_inventory_dedup_scan_exclude_idempotent(tmp_path):
    root = make_tree(tmp_path / "data")
    work = tmp_path / "work"
    a = build_inventory(root, work, workers=1)
    b = build_inventory(root, work, workers=1)
    assert a.equals(b)
    pdfs = a[a["rel_path"].str.endswith("mse.pdf")]
    assert pdfs["canonical"].sum() == 1
    assert pdfs[pdfs["canonical"]]["bucket"].iloc[0] == "structured"
    scan = a[a["rel_path"].str.endswith("scan.pdf")].iloc[0]
    assert scan["pdf_pages"] == 1 and scan["text_layer_pages"] == 0
    assert a[a["rel_path"].str.endswith("RESUME.pptx")]["exclude_reason"].iloc[0] == "personal_document"
    assert not a["ship_candidate"].any()
    assert "zip_slip_rejected" in set(a["error"].dropna())
