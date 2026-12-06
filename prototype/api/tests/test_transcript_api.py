"""T205 upload and confirm routes on Postgres. Made-up files only; the model is faked."""

import io
import json
from types import SimpleNamespace

import pytest

pytest.importorskip("PIL")
pytest.importorskip("pypdfium2")

from PIL import Image  # noqa: E402
from starlette.datastructures import UploadFile  # noqa: E402

from prototype.api import transcript_read, transcript_routes  # noqa: E402

SID = "S026"
RECORD = f"/api/students/{SID}/record"


@pytest.fixture(scope="module")
def api(client):
    assert client.post("/api/admin/reset").status_code == 200
    yield client
    client.post("/api/admin/reset")


def _photo() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (1800, 1200), "white").save(buf, "JPEG")
    return buf.getvalue()


def _fake_model(monkeypatch, rows):
    def completion(**kw):
        msg = SimpleNamespace(content=json.dumps({"rows": rows}))
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)],
                               usage=SimpleNamespace(prompt_tokens=900, completion_tokens=100, cost=0.001))
    real = transcript_read.read_transcript
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")
    monkeypatch.setattr(transcript_routes, "read_transcript", lambda *a, **k: real(*a, completion=completion, **k))


def _upload(api, consent=True, data=None, semester=4):
    return api.post(f"{RECORD}/upload", files={"file": ("t.jpg", data or _photo(), "image/jpeg")},
                    data={"consent": str(consent).lower(), "current_semester": str(semester)})


def test_upload_needs_consent(api):
    before = api.get(RECORD).json()
    r = _upload(api, consent=False)
    assert r.status_code == 428 and "not stored" in r.json()["detail"]
    assert api.get(RECORD).json() == before


def test_upload_proposes_rows_and_saves_nothing(api, monkeypatch):
    closed = []
    real_close = UploadFile.close

    async def spy_close(self):
        closed.append(True)
        await real_close(self)
    monkeypatch.setattr(UploadFile, "close", spy_close)
    from prototype.api import transcript_read

    monkeypatch.setattr(transcript_read, "load_catalogue", lambda: {"CS101": {"title": "Programming", "credits": 4.0}})
    _fake_model(monkeypatch, [
        {"term": 1, "course_code": "CS101", "course_name": "", "credits": 4, "grade": "A", "result": "pass"},
        {"term": 2, "course_code": "ZZ999", "course_name": "Made Up", "credits": 3, "grade": "B", "result": "pass"},
    ])
    before = api.get(RECORD).json()
    r = _upload(api)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["route"] == "vision" and [x["confidence"] for x in body["rows"]] == ["high", "low"]
    assert body["missing_terms"] == [3]
    assert closed, "the upload must be closed right after reading"
    assert api.get(RECORD).json() == before  # nothing saved without Confirm


def test_text_only_model_falls_back_without_crashing(api, monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-5.6-terra")
    monkeypatch.setenv("LLM_SUPPORTS_VISION", "0")
    r = _upload(api)
    assert r.status_code == 200 and r.json()["route"] == "type" and r.json()["rows"] == []


def test_rejects_other_files(api):
    r = api.post(f"{RECORD}/upload", files={"file": ("x.txt", b"hello", "text/plain")}, data={"consent": "true"})
    assert r.status_code == 415


def test_confirm_saves_as_transcript_and_keeps_history(api):
    row = api.get(RECORD).json()["records"][0]
    new_grade = 7.0 if row["grade"] != 7.0 else 8.0
    r = api.post(f"{RECORD}/confirm", json={"rows": [
        {"term": row["term"], "course_code": row["course_code"], "credits": row["credits"],
         "grade_points": new_grade, "result": "pass"},
        {"term": 1, "course_code": "NSS101", "credits": 0, "grade_points": None, "result": "pass"},
    ]})
    assert r.status_code == 200, r.text
    out = r.json()
    assert [s["row"]["revision"] for s in out["saved"]] == [2]
    assert out["saved"][0]["row"]["source"] == "transcript"
    assert out["skipped"][0]["reason"] == "no grade points"
    history = api.get(RECORD, params={"term": row["term"], "course_code": row["course_code"]}).json()["history"]
    assert [h["revision"] for h in history] == [1, 2] and history[0]["grade"] == row["grade"]
    again = api.post(f"{RECORD}/confirm", json={"rows": [
        {"term": row["term"], "course_code": row["course_code"], "credits": row["credits"],
         "grade_points": new_grade, "result": "pass"}]}).json()
    assert again["saved"] == [] and again["skipped"][0]["reason"] == "unchanged"
