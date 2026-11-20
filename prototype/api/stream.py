"""Streaming one validated sentence at a time (Part 2 §2.7, decision PC-07).

The reply is checked before the student sees it (invented course codes and numbers, the open question's answer,
citations), so the server streams sentences, never raw tokens: a token stream would show text that a check then
withdraws. `Splitter` cuts a growing text into finished sentences; `sse()` encodes one server-sent event.
"""

from __future__ import annotations

import json
import re
from typing import Any

# Words that end in a full stop without ending the sentence.
ABBREV = {"e.g", "i.e", "etc", "vs", "dr", "mr", "mrs", "ms", "prof", "fig", "no", "eq", "approx", "sec", "ch",
          "st", "jr", "sr", "dept", "univ", "min", "max", "avg", "ref"}
_END = re.compile(r"([.!?।]+)([\"'”’)\]]*)(\s+)")
NOTE_MARK = re.compile(r"\s*\[(N\d+|P\d+)\]")


def _is_abbrev(text: str, end: int) -> bool:
    """True when the full stop at text[end] closes an abbreviation or an initial ('e.g.', 'Dr.', 'A.')."""
    m = re.search(r"([A-Za-z.]+)$", text[:end])
    if not m:
        return False
    word = m.group(1).rstrip(".").lower()
    if word in ABBREV:
        return True
    return len(word) == 1 and word.isalpha() and text[end - 1].isupper()  # an initial such as "J."


class Splitter:
    """Feed text pieces; get back the sentences that are finished. `flush()` returns the rest at the end.

    A sentence ends at '.', '!', '?' or the Devanagari danda '।', followed by whitespace. Not inside a decimal
    (3.5), not after an abbreviation (e.g., Dr.), not after an initial. A blank line also ends one."""

    def __init__(self) -> None:
        self.buf = ""

    def feed(self, piece: str) -> list[str]:
        self.buf += piece
        out: list[str] = []
        while True:
            cut = self._next_cut()
            if cut is None:
                break
            s, self.buf = self.buf[:cut].strip(), self.buf[cut:].lstrip()
            if s:
                out.append(s)
        return out

    def flush(self) -> list[str]:
        s, self.buf = self.buf.strip(), ""
        return [s] if s else []

    def _next_cut(self) -> int | None:
        para = self.buf.find("\n\n")
        for m in _END.finditer(self.buf):
            if para != -1 and para < m.start():
                return para + 2
            if m.group(1) == "." and _is_abbrev(self.buf, m.start(1)):
                continue
            return m.end(2)
        return para + 2 if para != -1 else None


def split_all(text: str) -> list[str]:
    sp = Splitter()
    return sp.feed(text + " ") + sp.flush()


def strip_marks(text: str) -> str:
    """Note markers ([N1]) are for code; the student sees the chip, not the marker."""
    return NOTE_MARK.sub("", text).strip()


def sse(event: str, data: Any, seq: int) -> str:
    return f"id: {seq}\nevent: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"
