"""The API's side of speech output from the server: stream one stored line from a voice container.

Two containers, the same contract (POST /tts/stream -> 24 kHz 16-bit PCM, chunked as it is made):
- `tts` (§5.20): Supertonic 3 and Kokoro natively on CPU, one sentence per chunk. Gets engine, voice and steps.
- `voice` (Part 5 v3 §5.3): Indus, behind the compose profile `indus`.

Both listen only on the compose network; this is their only caller. The browser asks the API by ref, the API resolves
the text and streams the container's PCM straight back. If the container is down or busy (503 after its 5 s queue),
the caller gets None and the sentence stays as captions."""

from __future__ import annotations

from collections.abc import Iterator

from prototype.api.speech.config import BROWSER_TTS, get_speech_settings

CHUNK = 4096
SILENCE_MS_FAKE = 200


def fake_pcm(ms: int = SILENCE_MS_FAKE, rate: int = 24000) -> bytes:
    return b"\x00\x00" * int(rate * ms / 1000)


def _request(say: str, lang: str, engine: str | None, voice: str | None, steps: int | None,
             fresh: bool = False) -> tuple[str, dict]:
    """Which container, and the body to send it. With no engine given, the configured voice."""
    s = get_speech_settings()
    engine = engine or s.tts_engine
    if engine in BROWSER_TTS:
        if voice is None:
            voice = s.supertonic_voice if engine == "supertonic" else s.kokoro_voice
        body = {"text": say, "lang": lang, "engine": engine, "voice": voice,
                "steps": steps if steps is not None else s.supertonic_steps}
        if fresh:
            body["fresh"] = True
        return f"{s.tts_url}/tts/stream", body
    return f"{s.voice_url}/tts/stream", {"text": say, "lang": lang}


def open_stream(say: str, lang: str, engine: str | None = None, voice: str | None = None,
                steps: int | None = None, fresh: bool = False) -> Iterator[bytes] | None:
    """An iterator of 16-bit PCM chunks at 24 kHz, or None when there is no voice. The caller must exhaust or close it;
    closing drops the connection, and the voice service stops synthesising."""
    s = get_speech_settings()
    if s.voice != "on":
        return None
    if s.voice_fake:
        return iter([fake_pcm()])
    import httpx

    url, body = _request(say, lang, engine, voice, steps, fresh)
    client = httpx.Client(timeout=httpx.Timeout(30.0, connect=2.0))
    try:
        resp = client.send(client.build_request("POST", url, json=body), stream=True)
    except Exception:  # noqa: BLE001 - no voice container: captions only
        client.close()
        return None
    if resp.status_code != 200:
        resp.close()
        client.close()
        return None

    def gen() -> Iterator[bytes]:
        try:
            yield from resp.iter_bytes(CHUNK)
        finally:
            resp.close()
            client.close()

    return gen()
