"""The live Board channel's pure parts: spoken lines (the voice-copy rule in code), say focus, audio framing, latency.

Voice copy (product lead, 5 Dec; docs/prd_v2/research/05b_copy_voice.md §8.4): a `say` line is at most 2 sentences and
24 words; Plux speaks at most 3 sentences a turn (long detail stays in the chat text or on the Board); numerals stay as
numerals on screen; markdown, citations and code are never spoken; no "Oops". Nothing here calls a model.
"""
from __future__ import annotations

import re
import struct
import time
from dataclasses import dataclass, field

MAX_WORDS = 24
MAX_SENTENCES_PER_LINE = 2
MAX_SPOKEN_SENTENCES = 3
RATE = 24000

CITE = re.compile(r"\s*\[[^\[\]\s]+\](?!\()")
CODE_BLOCK = re.compile(r"```.*?```", re.S)
OOPS = re.compile(r"\b(?:oops|whoops)\b[,!.]*\s*", re.I)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
CLAUSE = re.compile(r"(?<=[,;:])\s+|\s+(?=(?:and|but|so|which|because)\s)")


def shown(text: str) -> str:
    """The on-screen form of a spoken reply: no markdown, links, citations or code; numerals kept."""
    t = CODE_BLOCK.sub(" ", text or "")
    t = re.sub(r"\$\$.*?\$\$", " ", t, flags=re.S)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = CITE.sub("", t)
    t = re.sub(r"`([^`]*)`", r"\1", t)
    t = re.sub(r"(?m)^\s*(?:#{1,6}|[-*•]|\d+[.)])\s+", "", t)
    t = re.sub(r"[*_]{1,3}(?=\S)|(?<=\S)[*_]{1,3}", "", t)
    t = OOPS.sub("", t)
    return re.sub(r"\s+", " ", t).strip()


def _words(s: str) -> int:
    return len(s.split())


def _spans(text: str, pattern: re.Pattern, start: int = 0, end: int | None = None) -> list[tuple[int, int]]:
    """Split text[start:end] at pattern matches into trimmed (start, end) spans of the original string."""
    end = len(text) if end is None else end
    out, here = [], start
    for m in pattern.finditer(text, start, end):
        if m.start() > here:
            out.append((here, m.start()))
        here = m.end()
    if here < end:
        out.append((here, end))
    trimmed = []
    for a, b in out:
        while a < b and text[a].isspace():
            a += 1
        while b > a and text[b - 1].isspace():
            b -= 1
        if a < b:
            trimmed.append((a, b))
    return trimmed


def _cap_words(text: str, span: tuple[int, int]) -> list[tuple[int, int]]:
    """A sentence over MAX_WORDS splits at clauses, then at word boundaries; spans stay in the original text."""
    a, b = span
    if _words(text[a:b]) <= MAX_WORDS:
        return [span]
    pieces: list[tuple[int, int]] = []
    for c in _spans(text, CLAUSE, a, b) or [span]:
        if pieces and _words(text[pieces[-1][0]:c[1]]) <= MAX_WORDS:
            pieces[-1] = (pieces[-1][0], c[1])
        elif _words(text[c[0]:c[1]]) <= MAX_WORDS:
            pieces.append(c)
        else:
            words = list(re.finditer(r"\S+", text[c[0]:c[1]]))
            for i in range(0, len(words), MAX_WORDS):
                chunk = words[i:i + MAX_WORDS]
                pieces.append((c[0] + chunk[0].start(), c[0] + chunk[-1].end()))
    return pieces


def line_spans(text: str, max_sentences: int | None = None) -> list[tuple[int, int]]:
    """Group the text into say lines: each at most 2 sentences and 24 words. Spans index into `text`."""
    sentences = _spans(text, SENTENCE_END)
    if max_sentences is not None:
        sentences = sentences[:max_sentences]
    lines: list[tuple[int, int, int]] = []  # (start, end, sentences)
    for s in sentences:
        for piece in _cap_words(text, s):
            if lines and lines[-1][2] < MAX_SENTENCES_PER_LINE and _words(text[lines[-1][0]:piece[1]]) <= MAX_WORDS:
                lines[-1] = (lines[-1][0], piece[1], lines[-1][2] + 1)
            else:
                lines.append((piece[0], piece[1], 1))
    return [(a, b) for a, b, _ in lines]


def say_lines(reply: str, max_sentences: int = MAX_SPOKEN_SENTENCES) -> list[str]:
    """The spoken lines of a chat reply. Every line passes `check_line`."""
    text = shown(reply)
    return [text[a:b] for a, b in line_spans(text, max_sentences)]


def check_line(line: str) -> None:
    """The rule, as code. Raises ValueError on a line that would break it; the channel never sends one."""
    if _words(line) > MAX_WORDS:
        raise ValueError(f"say line has {_words(line)} words (max {MAX_WORDS})")
    if len(_spans(line, SENTENCE_END)) > MAX_SENTENCES_PER_LINE:
        raise ValueError("say line has more than 2 sentences")
    if shown(line) != line:
        raise ValueError("say line carries markup, a citation or code")


def board_say_lines(text: str, focus: list[dict]) -> list[tuple[str, list[dict]]]:
    """A compiled board_say (text + focus {target, action, offset}) as say lines with contract focus {ref, do, char}."""
    out = []
    for a, b in line_spans(text):
        f = [{"ref": x["target"], "do": x.get("action", "point"), "char": x["offset"] - a}
             for x in focus if a <= x["offset"] < b]
        out.append((text[a:b], f))
    return out


def audio_frame(seq: int, pcm: bytes) -> bytes:
    """A binary frame: seq as uint32 little-endian, then 16-bit PCM at 24 kHz."""
    return struct.pack("<I", seq) + pcm


def pcm_ms(n_bytes: int, rate: int = RATE) -> int:
    return int(n_bytes / 2 / rate * 1000)


@dataclass
class Clock:
    """One turn's latency fields (04g): from the moment the server has the turn."""
    t0: float = field(default_factory=time.monotonic)
    first_text_ms: int | None = None
    first_beat_ms: int | None = None
    first_audio_ms: int | None = None

    def ms(self) -> int:
        return int((time.monotonic() - self.t0) * 1000)

    def mark(self, name: str) -> None:
        if getattr(self, name) is None:
            setattr(self, name, self.ms())

    def latency(self) -> dict:
        return {"first_text_ms": self.first_text_ms, "first_beat_ms": self.first_beat_ms,
                "first_audio_ms": self.first_audio_ms, "total_ms": self.ms()}
