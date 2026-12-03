"""The persona block (R-040, 03b §7): persona/plux.md, versioned and hashed. The trace carries the hash every turn."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

FILE = Path(__file__).resolve().parents[3] / "persona" / "plux.md"


@dataclass(frozen=True)
class Persona:
    version: str
    sha: str
    block: str     # what goes in block 1b of every system prompt
    refusal: str   # PLX-02's fixed line
    disclosure: str
    distress: str


def _section(text: str, name: str) -> str:
    m = re.search(rf"^## {name}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


@lru_cache(maxsize=1)
def load() -> Persona:
    text = FILE.read_text(encoding="utf-8")
    version = re.search(r"^version:\s*(\S+)", text, re.M).group(1)
    block = _section(text, "Block")
    lines = {k: _section(text, k).strip('"') for k in ("Refusal", "Disclosure", "Distress")}
    return Persona(version, hashlib.sha256(block.encode()).hexdigest()[:12], block,
                   lines["Refusal"], lines["Disclosure"], lines["Distress"])
