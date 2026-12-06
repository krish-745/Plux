import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import external_pdf as pdf
from scrub import Scrubber


def test_clean_pdf_text_removes_page_numbers_and_blank_runs():
    assert pdf.clean_pdf_text("first\n\n\n2\n\nsecond") == "first\n\nsecond"


def test_clean_pdf_text_rejoins_hyphenated_line_breaks():
    assert pdf.clean_pdf_text("inter-\n national") == "international"


def test_row_scrubs_title_and_text_and_keeps_pages():
    scrubber = Scrubber(terms=["Sensitive"])
    row = pdf.row_from_manifest({"doc_id": "d1", "title": "Sensitive notes", "pages": 4},
                                "A Sensitive passage", scrubber)
    assert row["title"] == "the institute notes"
    assert row["text"] == "A the institute passage"
    assert row["pages"] == 4
    assert scrubber.counts["term"] == 2


def test_extract_uses_pdftotext_binary_and_utf8_output():
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp) / "small.pdf"
        source.write_bytes(b"synthetic")
        completed = SimpleNamespace(stdout="sample text".encode("utf-8"))
        with patch.object(pdf.subprocess, "run", return_value=completed) as run:
            text, error = pdf.extract(source)
    assert text == "sample text"
    assert error is None
    args = run.call_args.args[0]
    assert args[:4] == ["pdftotext", "-q", "-enc", "UTF-8"]
    assert args[-1] == "-"


def test_extract_retries_once_through_short_temp_copy():
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp) / "small.pdf"
        source.write_bytes(b"synthetic")
        completed = SimpleNamespace(stdout=b"ok")
        with patch.object(pdf.subprocess, "run", side_effect=[
            subprocess.CalledProcessError(1, "pdftotext"), completed
        ]) as run:
            text, error = pdf.extract(source)
    assert (text, error) == ("ok", None)
    assert run.call_count == 2
    assert run.call_args_list[1].args[0][-1] == "-"
