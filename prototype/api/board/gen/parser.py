"""The scene stream is NDJSON (DECISIONS 2): one complete JSON object per line, emitted the moment its newline
arrives.

    {"title":"Where does a new key go?","beats":4}                       ← header, first line (lane D addition)
    {"beat":0,"name":"placement","cmd":{"command":"board_layout",...}}   ← one Board command per line

`LineParser.feed(piece)` returns the lines completed by that piece, as events:

    ("header", {"title":..., "beats":...})
    ("line", beat:int | None, name:str | None, cmd:dict | None, raw:str)

A line that isn't a JSON object, or lacks `beat`/`name`/`cmd`, still comes out (cmd None, raw kept) so the caller can
repair that line alone. Blank lines and code fences are skipped. `finish()` flushes a last line with no newline.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

Event = tuple


@dataclass
class LineParser:
    buf: str = ""
    lines: int = 0
    seen: list[str] = field(default_factory=list)

    def feed(self, piece: str) -> list[Event]:
        self.buf += piece
        out: list[Event] = []
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            ev = self._line(line)
            if ev is not None:
                out.append(ev)
        return out

    def finish(self) -> list[Event]:
        line, self.buf = self.buf, ""
        ev = self._line(line)
        return [ev] if ev is not None else []

    def _line(self, line: str) -> Event | None:
        text = line.strip()
        if not text or text.startswith("```"):
            return None
        self.lines += 1
        try:
            obj = json.loads(text)
        except ValueError:
            return ("line", None, None, None, text)
        if not isinstance(obj, dict):
            return ("line", None, None, None, text)
        if "cmd" not in obj and ("title" in obj or "beats" in obj) and self.lines == 1:
            return ("header", obj)
        beat, name, cmd = obj.get("beat"), obj.get("name"), obj.get("cmd")
        return ("line", beat if type(beat) is int else None, name if isinstance(name, str) else None,
                cmd if isinstance(cmd, dict) else None, text)


def parse_all(text: str, chunk: int = 0) -> list[Event]:
    """Parse a whole text, optionally in fixed-size pieces (tests use this to prove chunking never matters)."""
    p = LineParser()
    events: list[Event] = []
    for i in range(0, len(text), chunk or max(len(text), 1)):
        events += p.feed(text[i:i + (chunk or len(text))])
    return events + p.finish()
