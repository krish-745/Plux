"""Whole-document OCR in page chunks, figure descriptions, and the readable .md export."""
import json
import threading
import time
from pathlib import Path

import pandas as pd
import pytest
from datalab_sdk.exceptions import DatalabPaymentRequiredError

from kb.extract import docs, ocr
from kb.extract.keys import KeyRing, write_key_file

KEY_A, KEY_B = "sk_test_AAAAAAAAAAAA1111", "sk_test_BBBBBBBBBBBB2222"


def _paginated(first: int, last: int, absolute: bool = True) -> str:
    out = []
    for i, p in enumerate(range(first, last + 1)):
        n = p - 1 if absolute else i
        out.append(f"{{{n}}}------------------------------------------------\n\nText of page {p}\n")
    return "\n".join(out)


def test_split_pages_absolute_and_relative_numbering():
    assert docs.split_pages(_paginated(26, 28), 26, 28) == {
        26: "Text of page 26", 27: "Text of page 27", 28: "Text of page 28"}
    assert docs.split_pages(_paginated(26, 28, absolute=False), 26, 28)[27] == "Text of page 27"
    assert docs.split_pages("no separators here", 5, 5) == {5: "no separators here"}
    assert docs.split_pages("no separators here", 5, 6) is None


def test_chunks():
    assert docs.chunks(60, 25) == [(1, 25), (26, 50), (51, 60)]
    assert docs.chunks(1, 25) == [(1, 1)]
    assert docs.chunks(0, 25) == []


def test_figures_become_readable_blocks():
    md = ("Intro\n\n![Engineering drawing: a die.](abc_img.jpg)\n\n"
          "<!-- BEGIN IMAGE CAPTION -->\nA cross-section of a die with a ram.\n\n"
          "Engineering drawing: a die.\n<!-- END IMAGE CAPTION -->\n\n"
          "![A bar chart of marks](x.png)\n![](y.jpg)\n![z](data:image/png;base64,AAAA)")
    out = docs.format_figures(md)
    assert "> **Figure:** A cross-section of a die with a ram." in out
    assert out.count("Engineering drawing: a die.") == 1  # alt text duplicated by the caption is dropped
    assert "> **Figure:** A bar chart of marks" in out
    assert "![" not in out and "base64" not in out and "BEGIN IMAGE" not in out


def _row(sha, ext, rel, department="CS", doc_type="NOTES"):
    return {"sha256": sha, "ext": ext, "rel_path": rel, "parent_sha256": None, "canonical": True,
            "exclude_reason": None, "error": None, "department": department, "course_code": None,
            "course_raw": None, "doc_type": doc_type}


def _inv(tmp: Path, rows, pages):
    ex = tmp / "extracted"
    ex.mkdir(parents=True, exist_ok=True)
    for sha, n in pages.items():
        (ex / f"{sha}.meta.json").write_text(json.dumps({"pages": n, "scanned_pages": [1]}))
    return pd.DataFrame(rows)


def test_plan_docs_covers_every_page_and_whole_files(tmp_path):
    rows = [_row("a", ".pdf", "CS/a.pdf"), _row("s", ".pptx", "CS/s.pptx"), _row("i", ".jpg", "ME/i.jpg", "ME"),
            _row("e", ".pdf", "EE/e.pdf", "EE"), _row("b", ".pdf", "CS/b.pdf", doc_type="BOOK")]
    inv = _inv(tmp_path, rows, {"a": 30, "e": 3, "b": 9})
    rep = {}
    jobs, total = docs.plan_docs(inv, tmp_path, tmp_path, {"CS", "ME"}, chunk=25, report=rep)
    assert [(j[0], j[2]) for j in jobs] == [("a", (1, 25)), ("a", (26, 30)), ("s", None), ("i", None)]
    assert total == 32 and rep["pages"] == {"CS": 31, "ME": 1}
    # a finished chunk is not planned again
    for p in range(1, 26):
        docs.save_page(tmp_path, "a", p, f"t{p}", "x", 0, f"t{p}")
    jobs, _ = docs.plan_docs(inv, tmp_path, tmp_path, {"CS", "ME"}, chunk=25)
    assert ("a", (1, 25)) not in [(j[0], j[2]) for j in jobs]


def test_chunk_run_survives_a_dead_key(tmp_path):
    key_file = tmp_path / "k.env"
    key_file.write_text(f"DATALABS_SECRET_KEY={KEY_A}\n")
    ring = KeyRing(key_file, tmp_path / "spent", interactive=False, poll_seconds=0.05,
                   out=open("/dev/null", "w"))
    jobs = [("d", "d.pdf", c) for c in docs.chunks(60, 25)]
    calls = []

    async def convert(client, path, page_range):
        calls.append((client, page_range))
        if client == KEY_A and page_range == "25-49":
            raise DatalabPaymentRequiredError("Out of credits", 402)
        a, b = (int(x) + 1 for x in page_range.split("-"))
        return _paginated(a, b), 0.133 * (b - a + 1)

    def later():
        time.sleep(0.3)
        write_key_file(key_file, KEY_B)
    threading.Thread(target=later, daemon=True).start()
    stats = ocr.run_chandra(jobs, tmp_path, ring, concurrency=1, make_client=lambda k: k,
                            process=docs.make_process(convert), is_done=docs.job_done, total_pages=60)
    assert stats["done"] == 60 and stats["failed"] == 0
    saved = sorted(int(p.stem) for p in (tmp_path / "ocr" / "d").glob("*.json"))
    assert saved == list(range(1, 61))
    page = json.loads((tmp_path / "ocr" / "d" / "30.json").read_text())
    assert page["text"] == "Text of page 30" and page["extractor"].startswith("chandra-")


def test_export_md_mirrors_tree_with_page_markers(tmp_path):
    rows = [_row("a", ".pdf", "Old Question Papers/B.Tech/CS/CS -101/1.pdf")]
    inv = _inv(tmp_path, rows, {"a": 3})
    docs.save_page(tmp_path, "a", 1, "Q1 text\n\n> **Figure:** a tree", "chandra-fast-v2", 0.1, "raw")
    docs.save_page(tmp_path, "a", 2, "Q2 text", "chandra-fast-v2", 0.1, "raw")
    out = tmp_path / "md"
    n = docs.export_md(inv, tmp_path, out, {"CS"})
    f = out / "Old Question Papers/B.Tech/CS/CS -101/1.md"
    assert n == 1 and f.exists()
    body = f.read_text()
    assert "<!-- page 1 -->" in body and "<!-- page 2 -->" in body and "Q2 text" in body
    assert "pages 2 of 3" in body  # page 3 not done yet
    first = body
    docs.export_md(inv, tmp_path, out, {"CS"})
    assert f.read_text() == first
    docs.export_md(inv, tmp_path, out, {"CS"}, txt=True)
    t = (out / "Old Question Papers/B.Tech/CS/CS -101/1.txt").read_text()
    assert "Figure: a tree" in t and "**" not in t


def test_export_md_keeps_both_files_when_names_clash(tmp_path):
    rows = [_row("p", ".pdf", "HS/deck.pdf"), _row("x", ".pptx", "HS/deck.pptx")]
    inv = _inv(tmp_path, rows, {"p": 1})
    docs.save_page(tmp_path, "p", 1, "from pdf", "chandra-fast-v2", 0, "")
    docs.save_page(tmp_path, "x", 1, "from pptx", "chandra-fast-v2", 0, "")
    assert docs.export_md(inv, tmp_path, tmp_path / "md", None) == 2
    assert "from pdf" in (tmp_path / "md/HS/deck.pdf.md").read_text()
    assert "from pptx" in (tmp_path / "md/HS/deck.pptx.md").read_text()
