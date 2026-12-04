"""Voice lane tests: page scripts parse, and server routes have the right shapes (models mocked)."""
import io
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

os.environ["VOICE_LOCAL_NO_LOAD"] = "1"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
BOARD = HERE.parents[1] / "demo" / "board.html"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_board_page_scripts_parse(tmp_path):
    html = BOARD.read_text(encoding="utf-8")
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S)
    assert len(scripts) >= 2
    for i, body in enumerate(scripts):
        f = tmp_path / f"s{i}.js"
        f.write_text(body, encoding="utf-8")
        r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr


def test_board_voice_block_only_talks_to_voice_server():
    html = BOARD.read_text(encoding="utf-8")
    block = html[html.index("VOICE BLOCK (X6"):html.index("END VOICE BLOCK")]
    urls = set(re.findall(r"https?://[^\s\"'`)]+", block))
    # the SVG namespace is a name, not a network load
    assert {u for u in urls if not u.startswith("http://127.0.0.1:8098") and u != "http://www.w3.org/2000/svg"} == set()


class FakeTTS:
    sample_rate = 44100

    def get_voice_style(self, name):
        if name not in {"F1", "M1"}:
            raise ValueError(name)
        return name

    def synthesize(self, text, voice_style, lang=None, total_steps=8):
        return np.zeros((1, 4410), dtype=np.float32), 0.1


class FakeSTT:
    def recognize(self, samples, sample_rate=16000):
        return "  hello board  "


@pytest.fixture()
def client(monkeypatch):
    from fastapi.testclient import TestClient

    import server

    monkeypatch.setitem(server.STATE, "tts", FakeTTS())
    monkeypatch.setitem(server.STATE, "stt", FakeSTT())
    monkeypatch.setitem(server.STATE, "styles", {})
    monkeypatch.setattr(server, "decode_audio", lambda data: np.zeros(16000, dtype=np.float32))
    return TestClient(server.app)


def test_health(client):
    j = client.get("/health").json()
    assert j["ok"] is True and j["tts"]["loaded"] and j["stt"]["loaded"]


def test_tts_returns_wav(client):
    r = client.post("/tts", json={"text": "Hello there.", "voice": "M1"})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    assert r.content[:4] == b"RIFF"


def test_tts_rejects_bad_input(client):
    assert client.post("/tts", json={"text": "  "}).status_code == 400
    assert client.post("/tts", json={"text": "hi", "voice": "ZZ"}).status_code == 400
    assert client.post("/tts", json={"text": "x" * 2000}).status_code == 413


def test_stt_returns_text_and_ms(client):
    r = client.post("/stt", files={"audio": ("a.webm", io.BytesIO(b"abc"), "audio/webm")})
    assert r.status_code == 200
    assert r.json()["text"] == "hello board" and isinstance(r.json()["ms"], int)
    assert client.post("/stt", files={"audio": ("a.webm", io.BytesIO(b""), "audio/webm")}).status_code == 400


def test_cors_only_for_board_origins(client):
    ok = client.get("/health", headers={"Origin": "http://localhost:8099"})
    bad = client.get("/health", headers={"Origin": "http://evil.example"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:8099"
    assert "access-control-allow-origin" not in bad.headers
