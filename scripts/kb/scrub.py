"""Shared text scrubbing for the knowledge-base build.

Every learning-resource text goes through `scrub()` before it is written.
Only counts are ever logged, never matched text.
"""
from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
ROLL = re.compile(r"\b(?:1[5-9]|2[0-9])\d{2}[A-Za-z]{2}\d{2,3}\b")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)")
DEVANAGARI = re.compile("[" + chr(0x900) + "-" + chr(0x97F) + "]+")
# Real departmental course codes (internal material only), for example CS2101 or ME 208.
# lookarounds, not \b: a code inside a file name ("CS2102_Week1") must match too
REAL_CODE = re.compile(r"(?<![A-Za-z0-9])(CS|ME|HS|MA|PH|CH|CE|EE|EC|MM|CB|MH|EP|NT|MS|IK|CL|BT|MT)[\s-]?(\d{3,4})(?![0-9])")


def load_terms(extra_file: Path | None = None) -> list[str]:
    """Private terms from .anonymity-local and member names from team.yaml. Never printed."""
    terms: list[str] = []
    f = extra_file or (ROOT / ".anonymity-local")
    if f.exists():
        for line in f.read_text(encoding="utf8", errors="ignore").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                terms.append(line)
    t = ROOT / "team.yaml"
    if t.exists():
        for line in t.read_text(encoding="utf8", errors="ignore").splitlines():
            m = re.match(r"\s+- name:\s*(.+)", line)
            if m:
                terms.append(m.group(1).strip())
    # Longest first so a long term is replaced before its parts.
    return sorted({t for t in terms if len(t) >= 3}, key=len, reverse=True)


def load_names() -> list[str]:
    """Member names from team.yaml, longest first. Never printed."""
    out: list[str] = []
    t = ROOT / "team.yaml"
    if t.exists():
        for line in t.read_text(encoding="utf8", errors="ignore").splitlines():
            m = re.match(r"\s+- name:\s*(.+)", line)
            if m and len(m.group(1).strip()) >= 4:
                out.append(m.group(1).strip())
    return sorted(set(out), key=len, reverse=True)


def load_code_map(path: Path | None = None) -> dict[str, str]:
    """real course code -> anonymised X code (from seed/rules/course_code_map.csv). Build-time only."""
    p = path or (ROOT / "seed" / "rules" / "course_code_map.csv")
    m: dict[str, str] = {}
    if p.exists():
        with p.open(encoding="utf8", newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("real_code") and r.get("x_code"):
                    m[r["real_code"].replace(" ", "").upper()] = r["x_code"]
    return m


class Scrubber:
    def __init__(self, internal: bool = False, code_map: dict[str, str] | None = None, terms: list[str] | None = None):
        self.internal = internal
        self.code_map = code_map if code_map is not None else (load_code_map() if internal else {})
        self.terms = terms if terms is not None else load_terms()
        self._term_re = re.compile("|".join(re.escape(t) for t in self.terms), re.I) if self.terms else None
        self.counts: Counter[str] = Counter()

    def _code(self, m: re.Match) -> str:
        key = (m.group(1) + m.group(2)).upper()
        x = self.code_map.get(key)
        if x:
            self.counts["code_mapped"] += 1
            return x
        self.counts["code_unmapped"] += 1
        return "[COURSE]"

    def scrub(self, text: str) -> str:
        c = self.counts
        n = len(EMAIL.findall(text)); c["email"] += n
        text = EMAIL.sub("[EMAIL]", text)
        n = len(ROLL.findall(text)); c["roll"] += n
        text = ROLL.sub("[ROLL]", text)
        n = len(PHONE.findall(text)); c["phone"] += n
        text = PHONE.sub("[PHONE]", text)
        n = len(DEVANAGARI.findall(text)); c["devanagari"] += n
        text = DEVANAGARI.sub("", text)
        if self._term_re:
            n = len(self._term_re.findall(text)); c["term"] += n
            text = self._term_re.sub("the institute", text)
        if self.internal:
            text = REAL_CODE.sub(self._code, text)
        return text

    def residual(self, text: str) -> list[str]:
        """Names of checks that still fire on already-scrubbed text (for --check)."""
        bad = []
        if EMAIL.search(text): bad.append("email")
        if ROLL.search(text): bad.append("roll")
        if PHONE.search(text): bad.append("phone")
        if DEVANAGARI.search(text): bad.append("devanagari")
        if self._term_re and self._term_re.search(text): bad.append("term")
        if self.internal and REAL_CODE.search(text): bad.append("real_code")
        return bad
