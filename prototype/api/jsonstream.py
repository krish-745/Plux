"""Read one string field of a streamed JSON object as it arrives (LLM v2 step 2b).

A side answer is a JSON object whose schema lists `text` last, so everything code must check first (answerable,
cites, answered_from) is complete before the first word of the answer. `TextFieldStream.feed(piece)` returns
`(head, text_piece)`: `head` is the parsed fields before `text`, given once, as soon as the `text` key appears ({} when
the model wrote `text` first, so the caller can fall back to waiting for the whole object); `text_piece` is the newly
decoded part of the text value, escapes resolved, never cut inside an escape or a surrogate pair."""

from __future__ import annotations

import json
import re

_KEY = re.compile(r'"text"\s*:\s*"')
_HIGH = re.compile(r"\\u[dD][89abAB][0-9a-fA-F]{2}$")


class TextFieldStream:
    def __init__(self) -> None:
        self.buf = ""
        self.pos = -1  # where the text value starts in buf; -1 until the key is seen
        self.raw_done = 0  # how much of the value (from pos) has been decoded and handed out
        self.done = False  # the closing quote has been read

    def feed(self, piece: str) -> tuple[dict | None, str]:
        self.buf += piece
        head = None
        if self.pos < 0:
            m = _KEY.search(self.buf)
            if not m:
                return None, ""
            head = _head(self.buf[:m.start()])
            self.pos = m.end()
        return head, self._text()

    def _text(self) -> str:
        if self.done:
            return ""
        raw = self.buf[self.pos + self.raw_done:]
        i, cut = 0, 0
        while i < len(raw):
            c = raw[i]
            if c == "\\":
                if i + 1 >= len(raw):
                    break
                if raw[i + 1] == "u":
                    if i + 6 > len(raw):
                        break
                    i += 6
                else:
                    i += 2
                cut = i
                continue
            if c == '"':
                self.done = True
                break
            i += 1
            cut = i
        chunk = raw[:cut]
        if not self.done and _HIGH.search(chunk):  # half a surrogate pair: wait for its other half
            chunk = chunk[:-6]
        self.raw_done += len(chunk)
        return json.loads('"' + chunk + '"') if chunk else ""


def _head(prefix: str) -> dict:
    """The fields before `text`, parsed by closing the object where `text` begins. {} if they don't parse."""
    body = prefix.rstrip().rstrip(",")
    try:
        got = json.loads(body + "}")
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}
