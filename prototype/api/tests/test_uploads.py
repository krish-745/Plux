"""Contract tests for the consent-gated student Notebook upload experiment."""

import pytest


@pytest.fixture
def upload_client(client, monkeypatch):
    from prototype.api import uploads

    monkeypatch.setenv("FUNDA_NOTE_UPLOADS", "1")
    router = client.app.router
    monkeypatch.setattr(router, "routes", list(router.routes))
    if not any(getattr(route, "path", "").endswith("/notebook/uploads") for route in router.routes):
        client.app.include_router(uploads.router)
    return client


def test_upload_requires_a_recorded_consent_and_stores_text_in_notebook(upload_client):
    client = upload_client
    client.post("/api/students/S026/notebook/consent", json={"consented": False})
    rejected = client.post(
        "/api/students/S026/notebook/uploads",
        files={"file": ("note.md", b"Synthetic recursion note", "text/markdown")},
    )
    assert rejected.status_code == 428
    assert rejected.json()["detail"]["code"] == "note_upload_consent_required"

    consent = client.post("/api/students/S026/notebook/consent", json={"consented": True})
    assert consent.status_code == 200
    saved = client.post(
        "/api/students/S026/notebook/uploads",
        files={"file": ("note.md", b"Synthetic recursion note", "text/markdown")},
    )
    assert saved.status_code == 201
    assert saved.json()["text"] == "Synthetic recursion note"
    listed = client.get("/api/students/S026/notebook/uploads")
    assert listed.status_code == 200
    assert [row["text"] for row in listed.json()] == ["Synthetic recursion note"]
    assert client.get("/api/students/S028/notebook/uploads").json() == []


def test_photo_upload_is_kept_local_behind_the_ocr_stub(upload_client):
    client = upload_client
    client.post("/api/students/S026/notebook/consent", json={"consented": True})
    # A generated 1x1 PNG fixture; image-to-text is intentionally a local stub in this venv.
    png = bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
        "0000000b49444154789c636000020000050001a5f645400000000049454e44ae426082"
    )
    saved = client.post(
        "/api/students/S026/notebook/uploads",
        files={"file": ("synthetic.png", png, "image/png")},
    )
    assert saved.status_code == 201
    assert saved.json()["media_type"] == "image/png"
    assert saved.json()["text"] == ""
    assert "No model is configured" in saved.json()["message"]  # no LLM_MODEL here: a clear message, not a crash


def test_photo_without_pillow_goes_to_the_model_as_it_is(upload_client, monkeypatch):
    from kb.ingest import model, read

    client = upload_client
    client.post("/api/students/S026/notebook/consent", json={"consented": True})
    seen = []
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setattr(read, "image_png", lambda raw: (_ for _ in ()).throw(ImportError("no PIL")))
    monkeypatch.setattr(model, "complete", lambda messages, max_tokens=0: (seen.append(messages), {"text": " Typed from a photo "})[1])
    saved = client.post("/api/students/S026/notebook/uploads", files={"file": ("n.jpg", b"jpegbytes", "image/jpeg")})
    assert saved.status_code == 201
    assert saved.json()["text"] == "Typed from a photo" and saved.json()["message"] is None
    assert seen[0][0]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,")

    monkeypatch.setattr(model, "complete", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no vision")))
    failed = client.post("/api/students/S026/notebook/uploads", files={"file": ("n.jpg", b"jpegbytes", "image/jpeg")})
    assert failed.status_code == 201 and "can't read images" in failed.json()["message"]


def test_upload_type_and_size_limits_are_typed(upload_client):
    client = upload_client
    client.post("/api/students/S026/notebook/consent", json={"consented": True})
    wrong_type = client.post(
        "/api/students/S026/notebook/uploads",
        files={"file": ("scan.pdf", b"synthetic", "application/pdf")},
    )
    assert wrong_type.status_code == 415
    assert wrong_type.json()["detail"]["code"] == "note_upload_type_unsupported"

    oversized = client.post(
        "/api/students/S026/notebook/uploads",
        files={"file": ("large.md", b"x" * (192 * 1024 + 1), "text/markdown")},
    )
    assert oversized.status_code == 413
    assert oversized.json()["detail"]["code"] == "note_upload_too_large"


def test_upload_flag_off_does_not_mount_routes(client):
    paths = {getattr(route, "path", "") for route in client.app.routes}
    assert not any(path.endswith(("/notebook/uploads", "/notebook/consent")) for path in paths)


def test_upload_egress_has_no_outside_hosts(upload_client, monkeypatch):
    client = upload_client
    from prototype.api.tests.test_egress import egress_guard

    client.post("/api/students/S026/notebook/consent", json={"consented": True})
    with egress_guard(monkeypatch) as hosts:
        result = client.post(
            "/api/students/S026/notebook/uploads",
            files={"file": ("note.md", b"Synthetic private upload", "text/markdown")},
        )
    assert result.status_code == 201
    assert set(hosts) <= {"127.0.0.1", "localhost", "::1", "db", "api", "web", "speech", "voice"}


def test_forget_keeps_uploads_unless_notebook_is_included(upload_client):
    client = upload_client
    client.post("/api/students/S026/notebook/consent", json={"consented": True})
    uploaded = client.post(
        "/api/students/S026/notebook/uploads",
        files={"file": ("forget-check.md", b"Synthetic keep-notebook check", "text/markdown")},
    )
    assert uploaded.status_code == 201

    kept = client.post("/api/students/S026/memory/forget-all")
    assert kept.status_code == 200
    assert any(row["text"] == "Synthetic keep-notebook check"
               for row in client.get("/api/students/S026/notebook/uploads").json())

    deleted = client.post("/api/students/S026/memory/forget-all?include_notebook=true")
    assert deleted.status_code == 200
    assert not any(row["text"] == "Synthetic keep-notebook check"
                   for row in client.get("/api/students/S026/notebook/uploads").json())


def test_uploaded_text_never_reaches_planning_proof_or_plux_prompts(upload_client, monkeypatch):
    client = upload_client
    import json
    from types import SimpleNamespace

    from prototype.api import llm

    secret = "UNIQUE_SYNTHETIC_NOTE_SECRET_175"
    client.post("/api/students/S026/notebook/consent", json={"consented": True})
    uploaded = client.post(
        "/api/students/S026/notebook/uploads",
        files={"file": ("prompt-isolation.md", secret.encode(), "text/markdown")},
    )
    assert uploaded.status_code == 201

    monkeypatch.setenv("LLM_FAKE", "0")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "openrouter/test-only")
    monkeypatch.setenv("LLM_CACHE", "0")
    monkeypatch.setenv("LLM_DAILY_CAP", "100")
    monkeypatch.setenv("LLM_SEND_TEMPERATURE", "0")
    prompts = []

    def fake_completion(**kwargs):
        prompts.extend(str(m.get("content", "")) for m in kwargs["messages"])
        fmt = kwargs.get("response_format")
        name = fmt["json_schema"]["name"] if fmt else None
        if name == "route":
            answer = {"intent": "what_i_know", "topic": "", "confidence": 1}
        elif name == "prof_reply":
            answer = {"text": "Keep going with your week.", "cites": []}
        else:
            answer = {"answerable": True, "text": "Keep going with your week.", "cites": []}
        content = json.dumps(answer) if fmt else "Keep going with your week."
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content), finish_reason="stop")],
            usage=SimpleNamespace(cost=0),
        )

    import litellm

    monkeypatch.setattr(litellm, "completion", fake_completion)
    monkeypatch.setattr(llm, "_llm", None)
    monkeypatch.setattr(llm, "_preflight", None)
    llm.get_llm()
    client.post("/api/admin/reset")
    student = "/api/students/S026"
    client.get(f"{student}/plan/week").raise_for_status()
    today = client.get(f"{student}/today").raise_for_status().json()
    block = client.get(f"{student}/blocks/{today['step']['topic']}").raise_for_status().json()
    answers = [
        {"item_id": q["item_id"], "response": [0] if q["format"] == "msq" else 0}
        for q in block["questions"] if q["gradable"]
    ]
    client.post(f"{student}/blocks/{block['topic']}/answers", json={"answers": answers}).raise_for_status()
    client.post("/api/professor/turn", json={"student_id": "S026", "text": "Where am I making progress?"})
    assert prompts
    assert all(secret not in prompt for prompt in prompts)
