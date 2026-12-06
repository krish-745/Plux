"""T205 reader: catalogue matching, the vision path, and the fallbacks. Made-up data only."""

import io
import json
from types import SimpleNamespace

import pytest

PIL = pytest.importorskip("PIL")
pytest.importorskip("pypdfium2")

from PIL import Image  # noqa: E402

from prototype.api import transcript_read as tr  # noqa: E402

# A made-up course list in the shape load_catalogue() returns (kg_courses rows keyed by alias code)
CAT = {
    "CS101": {"title": "Introduction to Programming", "credits": 4.0},
    "CS102": {"title": "Data Structures", "credits": 4.0},
    "MA101": {"title": "Discrete Mathematics", "credits": 4.0},
    "MEX04": {"title": "Engineering Mechanics", "credits": 4.0},
    "MEX03": {"title": "Mechanical Fabrication", "credits": 1.5},
    "MAX02": {"title": "Mathematics - II", "credits": 4.0},
    "HSX10": {"title": "Project - I", "credits": 3.0},
    "CSX10": {"title": "Project - I", "credits": 6.0},
}


@pytest.fixture(autouse=True)
def _offline_catalogue(monkeypatch):
    monkeypatch.setattr(tr, "load_catalogue", lambda: CAT)


@pytest.fixture(autouse=True)
def _fresh_vision(monkeypatch):
    monkeypatch.setattr(tr, "_VISION_REFUSED", False)
    monkeypatch.delenv("LLM_SUPPORTS_VISION", raising=False)


def _photo() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (3000, 2000), "white").save(buf, "JPEG")
    return buf.getvalue()


def _text_pdf(lines: list[str]) -> bytes:
    """A one-page PDF with real text, written by hand so the test needs no PDF writer."""
    body = "BT /F1 10 Tf 40 800 Td 14 TL " + " ".join(f"({ln}) Tj T*" for ln in lines) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        ("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>"),
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def _fake_completion(rows):
    calls = []

    def completion(**kw):
        calls.append(kw)
        msg = SimpleNamespace(content=json.dumps({"rows": rows}))
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)],
                               usage=SimpleNamespace(prompt_tokens=1000, completion_tokens=200, cost=0.002))
    return completion, calls


ROWS = [
    {"term": 1, "course_code": "CS101", "course_name": "x", "credits": 9, "grade": "A", "result": "pass"},
    {"term": 1, "course_code": "MA 1O1", "course_name": "x", "credits": None, "grade": "8", "result": "unknown"},
    {"term": 2, "course_code": "ZZ999", "course_name": "Made Up", "credits": 3, "grade": "B+", "result": "pass"},
]


def test_match_code_exact_typo_unknown():
    assert tr.match_code("CS101", CAT) == ("CS101", "exact")
    assert tr.match_code("cs 1O1", CAT) == ("CS101", "normalised")
    assert tr.match_code("ZZ999", CAT) == (None, "none")
    assert tr.match_code("CS1011", CAT) == (None, "none")  # a close code is another course, never a match


def test_vision_rows_checked_against_catalogue(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")
    completion, calls = _fake_completion(ROWS)
    r = tr.read_transcript(_photo(), "image/jpeg", current_semester=4, completion=completion)
    assert r.route == "vision" and r.pages == 1 and len(calls) == 1
    call = calls[0]
    assert call["temperature"] == 0 and call["response_format"]["type"] == "json_schema"
    assert 0 < call["max_tokens"] <= 8000
    assert call["messages"][1]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    cs101, ma101, unknown = r.rows
    assert cs101.credits == 4 and cs101.confidence == "low"  # the list's credits, and the model's 9 is flagged
    assert any("says 9 credits" in n for n in cs101.notes)
    assert ma101.course_code == "MA101" and ma101.confidence == "low" and ma101.result == "pass"
    assert not unknown.in_catalogue and unknown.notes[0].startswith("Not in our course list")
    assert r.terms_found == [1, 2] and r.missing_terms == [3]
    assert r.prompt_tokens == 1000 and r.cost_usd == pytest.approx(0.002)


def test_photo_shrunk_to_1500():
    (jpeg,) = tr.to_images(_photo(), "image/jpeg")
    assert Image.open(io.BytesIO(jpeg)).width == tr.PHOTO_WIDTH


@pytest.mark.parametrize("model", ["azure/eval-deployment", "azure/eu/gpt-5", "openrouter/openai/gpt-5.6-terra"])
def test_image_call_is_tried_whatever_litellm_flags(monkeypatch, model):
    import litellm

    assert not litellm.supports_vision(model=model)  # LiteLLM's flag says no for these names
    monkeypatch.setenv("LLM_MODEL", model)
    completion, calls = _fake_completion(ROWS[:1])
    monkeypatch.setattr(litellm, "completion", completion)  # the real call path, no completion= override
    r = tr.read_transcript(_photo(), "image/jpeg")
    assert r.route == "vision" and len(calls) == 1


class _ImageRefused(Exception):
    status_code = 400


def test_image_refusal_falls_back_and_is_remembered(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "azure/text-only-deployment")
    calls = []

    def refuse(**kw):
        calls.append(kw)
        raise _ImageRefused("Invalid content type. image_url is only supported by certain models.")
    pdf = _text_pdf(["Semester I", "CS101 Introduction to Programming 4 A Pass"])
    first = tr.read_transcript(pdf, "application/pdf", completion=refuse)
    assert first.route == "pdf_text" and [x.course_code for x in first.rows] == ["CS101"]
    assert tr.vision_switched_off() and len(calls) == 1
    photo = tr.read_transcript(_photo(), "image/jpeg", completion=refuse)
    assert photo.route == "type" and len(calls) == 1  # no second failed call


def test_passing_errors_fall_back_but_are_not_remembered(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")
    calls = []

    def flaky(**kw):
        calls.append(kw)
        raise TimeoutError("image upload timed out")  # mentions image, but it is not a 400
    assert tr.read_transcript(_photo(), "image/jpeg", completion=flaky).route == "type"
    assert not tr.vision_switched_off()
    tr.read_transcript(_photo(), "image/jpeg", completion=flaky)
    assert len(calls) == 2


def test_manual_switch_never_calls_the_model(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")
    monkeypatch.setenv("LLM_SUPPORTS_VISION", "0")
    completion, calls = _fake_completion(ROWS)
    assert tr.read_transcript(_photo(), "image/jpeg", completion=completion).route == "type"
    assert calls == []


def test_text_only_model_reads_clean_pdf_locally(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")
    monkeypatch.setenv("LLM_SUPPORTS_VISION", "0")
    pdf = _text_pdf(["Semester I", "CS101 Introduction to Programming 4 A Pass",
                     "Semester II", "CS102 Data Structures 4 8 Pass"])
    r = tr.read_transcript(pdf, "application/pdf", current_semester=3)
    assert r.route == "pdf_text"
    assert [(x.term, x.course_code, x.grade_points) for x in r.rows] == [(1, "CS101", 8), (2, "CS102", 8)]
    assert r.missing_terms == []


def test_text_only_model_photo_falls_back_to_typing(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")
    monkeypatch.setenv("LLM_SUPPORTS_VISION", "0")
    r = tr.read_transcript(_photo(), "image/jpeg")
    assert r.route == "type" and r.rows == [] and r.message == tr.TYPE_MESSAGE  # 6 Dec: no "(image reading is off)"


def test_model_error_falls_back_never_raises(monkeypatch, caplog):
    """The student gets the plain line; the error class stays in the log (6 Dec: this asserted it was shown)."""
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")

    def boom(**kw):
        raise TimeoutError("provider down")
    r = tr.read_transcript(_photo(), "image/jpeg", completion=boom)
    assert r.route == "type" and r.message == tr.FAILED_MESSAGE and "TimeoutError" in caplog.text


def test_garbage_file_falls_back(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    r = tr.read_transcript(b"not a file", None)
    assert r.route == "type"


def test_the_fallback_reason_is_counted_not_shown(monkeypatch):
    """6 Dec (audit): the student read "(no model configured)"; the reason is a degraded count now."""
    from prototype.api import degraded

    noted = []
    monkeypatch.setattr(degraded, "note", lambda kind, reason, n=1: noted.append((kind, reason)))
    monkeypatch.delenv("LLM_MODEL", raising=False)
    r = tr.read_transcript(_photo(), "image/jpeg")
    assert r.message == tr.TYPE_MESSAGE and "(" not in r.message
    assert noted == [("transcript", "no model configured")]


def _row(**kw):
    return {"term": 1, "course_code": "", "course_name": "", "credits": None, "grade": "AB", "result": "pass"} | kw


def test_near_code_is_not_swapped():
    (row,) = tr.check_rows([_row(course_code="CS1011", course_name="Read Name", credits=3)], CAT)
    assert row.course_code == "CS1011" and row.course_name == "Read Name" and row.credits == 3
    assert not row.in_catalogue and row.matched == "none" and row.confidence == "low"


def test_real_code_matches_by_title_and_keeps_the_printed_code():
    (row,) = tr.check_rows([_row(course_code="ME1102", course_name="Engineering Mechanics", credits=4)], CAT)
    assert (row.course_code, row.printed_code, row.matched, row.confidence) == ("MEX04", "ME1102", "title", "high")
    assert row.notes == []


def test_title_credit_mismatch_is_flagged_not_hidden():
    (row,) = tr.check_rows([_row(course_code="ME1101", course_name="Mechanical Fabrication", credits=3)], CAT)
    assert row.course_code == "MEX03" and row.credits == 1.5 and row.confidence == "low"
    assert row.notes == ["Transcript says 3 credits, our list says 1.5. Fix if needed"]


def test_title_forms_and_shared_titles():
    two, = tr.check_rows([_row(course_code="MA1201", course_name="MATHEMATICS II", credits=4)], CAT)
    assert two.course_code == "MAX02"
    six, = tr.check_rows([_row(course_code="CS4199", course_name="Project I", credits=6)], CAT)
    assert six.course_code == "CSX10"  # two courses share the title: the credits pick one
    unsure, = tr.check_rows([_row(course_code="XX4199", course_name="Project I", credits=None)], CAT)
    assert unsure.matched == "none" and unsure.course_code == "XX4199"  # still two: the student picks


def test_a_code_in_our_list_never_renames_what_was_printed_silently():
    # The old sample list had MA101 as Discrete Mathematics: a printed "MA101 Calculus" came back green as that.
    (row,) = tr.check_rows([_row(course_code="MA101", course_name="Calculus", credits=4)], CAT)
    assert row.printed_code == "MA101" and row.matched == "code" and row.confidence == "low"
    assert row.notes == ["Printed as Calculus, our list has Discrete Mathematics. Right course?"]
    (same,) = tr.check_rows([_row(course_code="MA101", course_name="DISCRETE MATHEMATICS", credits=4)], CAT)
    assert same.confidence == "high" and same.notes == []


def test_reader_runs_off_the_record(monkeypatch):
    from prototype.api import llm as llm_mod
    from prototype.api.modeldoor.door import off_record

    seen = []

    class Door:
        def messages(self, call_type, messages, **kw):
            seen.append((call_type, off_record()))
            return SimpleNamespace(ok=True, text=json.dumps({"rows": ROWS[:1]}), input_tokens=1, output_tokens=1,
                                   cost_usd=0.0, error=None), None
    monkeypatch.setattr(llm_mod, "get_llm", lambda: Door())
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")
    r = tr.read_transcript(_photo(), "image/jpeg")
    assert r.route == "vision" and seen == [("transcript_read", True)]


def test_heic_photo_opens_locally():
    heif = pytest.importorskip("pillow_heif")
    heif.register_heif_opener()
    buf = io.BytesIO()
    Image.new("RGB", (2000, 1000), "white").save(buf, "HEIF")
    (jpeg,) = tr.to_images(buf.getvalue(), "image/heic")
    assert Image.open(io.BytesIO(jpeg)).width == tr.PHOTO_WIDTH


def test_pass_no_pass_grades_are_no_credit_results():
    pp, np_ = tr.check_rows([
        {"term": 1, "course_code": "CS101", "course_name": "", "credits": 2, "grade": "PP", "result": "unknown"},
        {"term": 1, "course_code": "CS102", "course_name": "", "credits": None, "grade": "NP", "result": "pass"},
    ], CAT)
    assert (pp.result, pp.credits, pp.grade_points, pp.confidence) == ("pass", 0.0, None, "high")
    assert (np_.result, np_.credits) == ("fail", 0.0)


@pytest.mark.parametrize("model,sent", [("openai/gpt-5.6-terra", None), ("openai/other-model", "openai/other-model")])
def test_the_door_gets_a_callers_own_model_only(monkeypatch, model, sent):
    """6 Dec (audit): the door path dropped `model`. A caller's own model is passed; plain LLM_MODEL is left to the
    door, so LLM_MODEL_BY_CALL can still route transcript_read."""
    from prototype.api import llm as llm_mod

    seen = {}

    class Door:
        def messages(self, kind, messages, *, schema=None, name=None, model=None):
            seen["model"] = model
            return SimpleNamespace(ok=True, text=json.dumps({"rows": []}), error=None), None

    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")
    monkeypatch.setattr(llm_mod, "get_llm", lambda: Door())
    tr.read_page(b"x", model)
    assert seen["model"] == sent
