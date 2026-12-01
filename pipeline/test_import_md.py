from import_md import docx_text, pptx_text, to_datalab
from qc_ocr import PAGE_SPLIT
from clean import clean


def test_header_dropped_and_markers_become_datalab_pages():
    md = "# Some Name.PDF\n\nSource: `Folder/Person/x.PDF` · pages 2 of 2\n\n<!-- page 1 -->\n\nQ1. a\n\n<!-- page 2 -->\n\nQ2. b\n"
    text, n = to_datalab(md)
    assert n == 2
    assert "Source:" not in text and "Some Name" not in text
    assert len(PAGE_SPLIT.split(text)) == 3  # qc_ocr sees two pages
    assert "<!-- page 1 -->" in clean(text) and "<!-- page 2 -->" in clean(text)  # clean.py restores 1-based markers


def test_docx_and_pptx_read_locally_into_datalab_pages(tmp_path):
    from docx import Document
    from pptx import Presentation
    d = Document()
    d.add_paragraph("Q1. Define stress.")
    d.add_table(rows=1, cols=2).rows[0].cells[0].text = "E"
    d.save(tmp_path / "a.docx")
    text, n = docx_text(tmp_path / "a.docx")
    assert n == 1 and "Q1. Define stress." in text and "E | " in text and len(PAGE_SPLIT.split(text)) == 2
    p = Presentation()
    for t in ("Gears", "Cams"):
        p.slides.add_slide(p.slide_layouts[1]).shapes.title.text = t
    p.save(tmp_path / "b.pptx")
    text, n = pptx_text(tmp_path / "b.pptx")
    assert n == 2 and "Cams" in text and "<!-- page 2 -->" in clean(text)
