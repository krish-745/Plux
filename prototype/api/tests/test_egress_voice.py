"""T176 (PLAN L.6, Voice-1): egress with voice on and off. PS section 5: nothing leaves but the model call.

Voice is Parakeet in the student's browser (speech in) and Supertonic 3 in the `tts` container (the voice, §5.20).
Speech in never reaches the API as audio: the browser sends the transcript as a typed turn with modality "speech", so
the API's only voice traffic is the proxy to `tts`. These tests run every voice route under test_egress's socket guard:
- voice on, with a stand-in tts on this machine: the audio streams through the proxy and nothing else is contacted;
- voice on, with compose's `tts` host name: `tts` is the only host the API tries beyond the database;
- voice off: the tts container is never contacted;
- the images: weights baked at build and checked by SHA-256, offline flags set, no network library in the voice server.
The browser side (models and runtimes load only from our origin) is web/e2e/speech-egress.mjs and speech-bench.mjs.
"""

from __future__ import annotations

import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from prototype.api.speech import config as sc
from prototype.api.tests import test_egress as eg

ROOT = Path(__file__).resolve().parents[3]
LOCAL = {"127.0.0.1", "localhost", "::1"}
PCM = b"\x00\x01" * 2400  # 100 ms at 24 kHz


class _FakeTTS(BaseHTTPRequestHandler):
    seen: list[tuple[str, str, bytes]] = []

    def log_message(self, *a):  # quiet
        pass

    def do_GET(self):  # noqa: N802
        _FakeTTS.seen.append(("GET", self.path, b""))
        body = b'{"ok": true, "fake": true, "engines": {"supertonic": {"voices": ["F1", "M1"], "threads": 4}}}'
        self.send_response(200 if self.path == "/health" else 404)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):  # noqa: N802
        body = self.rfile.read(int(self.headers.get("content-length") or 0))
        _FakeTTS.seen.append(("POST", self.path, body))
        self.send_response(200)
        self.send_header("content-type", "audio/L16;rate=24000;channels=1")
        self.send_header("content-length", str(len(PCM)))
        self.end_headers()
        self.wfile.write(PCM)


@pytest.fixture
def fake_tts():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _FakeTTS)  # bound before the guard: binding is not egress
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    _FakeTTS.seen = []
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture
def voice_on(monkeypatch):
    for k, v in {"SPEECH": "local", "VOICE": "on", "VOICE_FAKE": "0", "SPEECH_FAKE": "0", "SPEECH_STT": "parakeet",
                 "SPEECH_TTS": "supertonic", "SPEECH_TTS_WHERE": "server", "LLM_FAKE": "1"}.items():
        monkeypatch.setenv(k, v)
    sc._server.update(at=0.0, body=None)
    yield
    sc._server.update(at=0.0, body=None)


def _guarded(monkeypatch, extra=()):
    monkeypatch.setattr(eg, "ALLOWED", eg.ALLOWED | set(extra))
    return eg.egress_guard(monkeypatch)


def _voice_routes(client):
    """Every API route a voice session uses, in the order a student meets them."""
    cfg = client.get("/api/speech/config").raise_for_status().json()
    prefs = client.get("/api/students/S028/speech").raise_for_status().json()
    client.post("/api/students/S028/speech", json={"speech_on": True}).raise_for_status()
    say = client.get("/api/speech/say", params={"ref": "tpl:voice.not_heard"})
    tts = client.get("/api/speech/tts", params={"ref": "tpl:voice.cancelled"})
    lab = client.post("/api/admin/speech/say", json={"engine": "supertonic", "voice": "F1", "steps": 5,
                                                     "text": "Recursion is a function calling itself."})
    turn = client.post("/api/professor/turn", json={"student_id": "S028", "text": "what should I do next",
                                                    "modality": "speech"})
    return cfg, prefs, say, tts, lab, turn


def test_voice_on_streams_through_the_proxy_and_reaches_nothing_else(client, monkeypatch, voice_on, fake_tts):
    monkeypatch.setenv("TTS_URL", fake_tts)
    with _guarded(monkeypatch) as seen:
        cfg, prefs, say, tts, lab, turn = _voice_routes(client)
    assert set(seen) <= LOCAL, f"voice reached {sorted(set(seen) - LOCAL)}"
    assert cfg["stt"]["engine"] == "parakeet" and cfg["tts"]["engine"] == "supertonic"
    assert cfg["tts"]["where"] == "server" and cfg["tts"]["available"] and cfg["tts"]["download_mb"] == 0
    assert tts.status_code == 200 and tts.content == PCM and tts.headers["content-type"].startswith("audio/L16")
    assert lab.status_code == 200 and lab.content == PCM
    assert say.status_code == 200 and turn.status_code == 200
    posts = [p for m, p, _ in _FakeTTS.seen if m == "POST"]
    assert posts == ["/tts/stream", "/tts/stream"]
    assert all(b'"engine": "supertonic"' in b or b'"engine":"supertonic"' in b for m, _, b in _FakeTTS.seen
               if m == "POST")


def test_voice_on_in_compose_tries_only_the_tts_host(client, monkeypatch, voice_on):
    monkeypatch.delenv("TTS_URL", raising=False)  # compose's default: http://tts:8020
    monkeypatch.setattr(sc, "HEALTH_TTL_S", 0)
    with _guarded(monkeypatch, {"tts"}) as seen:
        cfg, prefs, say, tts, lab, turn = _voice_routes(client)
    assert "tts" in seen and set(seen) <= LOCAL | {"tts"}, sorted(set(seen))
    assert tts.status_code == 503 and lab.status_code == 503  # no container here: captions, never an error page
    assert turn.status_code == 200


def test_voice_off_never_contacts_the_voice_server(client, monkeypatch, voice_on, fake_tts):
    monkeypatch.setenv("TTS_URL", fake_tts)
    monkeypatch.setenv("SPEECH", "off")
    with _guarded(monkeypatch) as seen:
        cfg = client.get("/api/speech/config").raise_for_status().json()
        turn = client.post("/api/professor/turn", json={"student_id": "S028", "text": "what next"})
    assert set(seen) <= LOCAL and turn.status_code == 200
    assert cfg["enabled"] is False and _FakeTTS.seen == []


# -- the images: baked, checked, offline ------------------------------------------------------------------------
def test_the_voice_image_is_offline_and_its_weights_are_pinned():
    docker = (ROOT / "prototype/tts/Dockerfile").read_text()
    assert "HF_HUB_OFFLINE=1" in docker and "TRANSFORMERS_OFFLINE=1" in docker
    rows = [r.split() for r in (ROOT / "prototype/tts/models.lock").read_text().splitlines()
            if r.strip() and not r.startswith("#")]
    assert rows and all(len(r) == 4 and re.fullmatch(r"[0-9a-f]{40}", r[1]) and re.fullmatch(r"[0-9a-f]{64}", r[3])
                        for r in rows), "every weight file pinned to a commit and a SHA-256"
    server = (ROOT / "prototype/tts/app.py").read_text() + (ROOT / "prototype/tts/engines.py").read_text()
    assert not re.search(r"^\s*(import|from)\s+(httpx|requests|urllib|aiohttp|socket|huggingface_hub)\b", server, re.M)


def test_the_web_image_loads_speech_only_from_our_origin():
    lock = [r.split() for r in (ROOT / "prototype/web/speech-models.lock").read_text().splitlines()
            if r.strip() and not r.startswith("#")]
    assert any(r[0].startswith("ysdede/parakeet-") for r in lock)
    assert all(len(r) == 4 and re.fullmatch(r"[0-9a-f]{64}", r[3]) for r in lock)
    nxt = (ROOT / "prototype/web/next.config.ts").read_text()
    assert re.search(r"connect-src 'self'[^\"`]*", nxt) and "huggingface" not in nxt and "jsdelivr" not in nxt
    speech = "\n".join(p.read_text() for p in (ROOT / "prototype/web/lib/speech").glob("*.ts"))
    hosts = set(re.findall(r"https?://([a-z0-9.-]+)", speech)) - {"localhost", "127.0.0.1"}
    # each is named only to be caught and rewritten to our origin: parakeet.js's runtime to /speech/ort-parakeet/
    # (worker.ts), kokoro-js's voice files to /speech/models/ (offline-fetch.ts)
    assert hosts <= {"cdn.jsdelivr.net", "huggingface.co"}, hosts
