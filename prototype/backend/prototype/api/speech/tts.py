"""The API's side of speech output from the server: stream one stored line from the `tts` container.

`tts` (§5.20): Supertonic 3 natively on CPU, one sentence per chunk (POST /tts/stream -> 24 kHz 16-bit PCM, chunked as
it is made). Gets engine, voice and steps. It listens only on the compose network; this is its only caller. The browser asks the API by ref, the API resolves
the text and streams the container's PCM straight back. If the container is down or busy (503 after its 5 s queue),
the caller gets None and the sentence stays as captions."""

from __future__ import annotations

from collections.abc import Iterator

from prototype.api.speech.config import get_speech_settings

CHUNK = 4096
SILENCE_MS_FAKE = 200


def fake_pcm(ms: int = SILENCE_MS_FAKE, rate: int = 24000) -> bytes:
    return b"\x00\x00" * int(rate * ms / 1000)


def _request(say: str, lang: str, engine: str | None, voice: str | None, steps: int | None,
             fresh: bool = False) -> tuple[str, dict]:
    """The container's URL, and the body to send it. With no engine given, the configured voice."""
    s = get_speech_settings()
    engine = engine or s.tts_engine
    body = {"text": say, "lang": lang, "engine": engine, "voice": voice if voice is not None else s.supertonic_voice,
            "steps": steps if steps is not None else s.supertonic_steps}
    if fresh:
        body["fresh"] = True
    return f"{s.tts_url}/tts/stream", body


def open_stream(say: str, lang: str, engine: str | None = None, voice: str | None = None,
                steps: int | None = None, fresh: bool = False) -> Iterator[bytes] | None:
    """An iterator of 16-bit PCM chunks at 24 kHz, or None when there is no voice. The caller must exhaust or close it;
    closing drops the connection, and the voice service stops synthesising."""
    s = get_speech_settings()
    if s.voice != "on" or (engine or s.tts_engine) == "off":  # off: captions only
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
