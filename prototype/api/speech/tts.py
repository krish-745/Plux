"""The API's side of speech output: stream one stored line from the `voice` container (Part 5 v3 §5.3).

The voice container listens only on the compose network; this is its only caller. The browser asks the API by ref,
the API resolves the text and streams the container's PCM straight back. If the container is down or busy (503 after
its 5 s queue), the caller gets None and the sentence stays as captions."""

from __future__ import annotations

from collections.abc import Iterator

from prototype.api.speech.config import get_speech_settings

CHUNK = 4096
SILENCE_MS_FAKE = 200


def fake_pcm(ms: int = SILENCE_MS_FAKE, rate: int = 24000) -> bytes:
    return b"\x00\x00" * int(rate * ms / 1000)


def open_stream(say: str, lang: str) -> Iterator[bytes] | None:
    """An iterator of 16-bit PCM chunks at 24 kHz, or None when there is no voice. The caller must exhaust or close it;
    closing drops the connection, and the voice service stops synthesising."""
    s = get_speech_settings()
    if s.voice != "on":
        return None
    if s.voice_fake:
        return iter([fake_pcm()])
    import httpx

    client = httpx.Client(timeout=httpx.Timeout(30.0, connect=2.0))
    try:
        req = client.build_request("POST", f"{s.voice_url}/tts/stream", json={"text": say, "lang": lang})
        resp = client.send(req, stream=True)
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
