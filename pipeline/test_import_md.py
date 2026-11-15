from import_md import to_datalab
from qc_ocr import PAGE_SPLIT
from clean import clean


def test_header_dropped_and_markers_become_datalab_pages():
    md = "# Some Name.PDF\n\nSource: `Folder/Person/x.PDF` · pages 2 of 2\n\n<!-- page 1 -->\n\nQ1. a\n\n<!-- page 2 -->\n\nQ2. b\n"
    text, n = to_datalab(md)
    assert n == 2
    assert "Source:" not in text and "Some Name" not in text
    assert len(PAGE_SPLIT.split(text)) == 3  # qc_ocr sees two pages
    assert "<!-- page 1 -->" in clean(text) and "<!-- page 2 -->" in clean(text)  # clean.py restores 1-based markers
