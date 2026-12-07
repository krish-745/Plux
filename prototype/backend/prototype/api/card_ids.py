"""Which of the 53 skill cards (kg/cards.json) a /model topic row belongs to, so the frontend can find its card art.

In order, and null when none holds:
1. exact: the topic id is a card id.
2. reviewed: prototype/api/seed/topic_cards.reviewed.json, a reviewed crosswalk (topic, card, one-line why) made by
   judgement from each card's definition and the topic's name and course; a topic with no matching skill is absent.
3. alias: the topic is one of the card's skills in the graph's crosswalk (kg/packs/cards.yaml, joined in
   realdata.extend_card_leaves, or the sample card map), or one of evals/readiness/crosswalk.py's reviewed aliases.
   A topic under several cards takes the one the word score (3) prefers, by the same margin, else null.
4. strong band: word overlap between the topic's name and each card's name and definition (Jaccard on content words);
   the best card must score at least STRONG and lead the second by MARGIN.
An outside row (a parent topic of outside skills) takes the card most of its skills belong to, or a card whose name is
its name.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "kg" / "cards.json"
REVIEWED = Path(__file__).resolve().parent / "seed" / "topic_cards.reviewed.json"
STRONG = 0.25
MARGIN = 0.05
_STOP = {"a", "an", "and", "the", "of", "to", "in", "on", "for", "with", "by", "or", "its", "is", "using", "vs",
         "from", "into", "at", "as", "how", "what", "your"}


def _words(text: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z0-9]+", (text or "").lower().replace("_", " ")):
        if w in _STOP or len(w) < 2:
            continue
        out.add(w[:-1] if len(w) > 3 and w.endswith("s") else w)  # trees ~ tree
    return out


@lru_cache(maxsize=1)
def cards() -> tuple[dict, ...]:
    return tuple(json.loads(CARDS.read_text(encoding="utf-8"))) if CARDS.exists() else ()


@lru_cache(maxsize=1)
def reviewed() -> dict[str, str]:
    """topic -> card from the reviewed crosswalk (only ids that exist in kg/cards.json)."""
    if not REVIEWED.exists():
        return {}
    known = {c["id"] for c in cards()}
    return {r["topic"]: r["card"] for r in json.loads(REVIEWED.read_text(encoding="utf-8")) if r["card"] in known}


@lru_cache(maxsize=1)
def _card_words() -> dict[str, set[str]]:
    return {c["id"]: _words(f"{c['name']} {c.get('definition', '')}") for c in cards()}


@lru_cache(maxsize=1)
def _aliases() -> dict[str, set[str]]:
    try:
        from evals.readiness.crosswalk import TOPIC_ALIASES
    except Exception:  # noqa: BLE001 - the reviewed aliases are optional
        return {}
    out: dict[str, set[str]] = {}
    for card, topics in TOPIC_ALIASES.items():
        for t in topics:
            out.setdefault(t, set()).add(card)
    return out


def _scores(name: str, among: set[str] | None = None) -> list[tuple[float, str]]:
    words = _words(name)
    if not words:
        return []
    out = []
    for cid, cw in _card_words().items():
        if among is not None and cid not in among:
            continue
        union = words | cw
        out.append((len(words & cw) / len(union) if union else 0.0, cid))
    return sorted(out, key=lambda x: (-x[0], x[1]))


def _band(name: str, among: set[str] | None = None, floor: float = STRONG) -> str | None:
    s = _scores(name, among)
    if not s or s[0][0] < floor:
        return None
    if len(s) > 1 and s[0][0] - s[1][0] < MARGIN:
        return None
    return s[0][1]


def membership(c2l: dict[str, list[str]]) -> dict[str, set[str]]:
    """topic -> the cards whose skills include it (only cards that exist in kg/cards.json)."""
    known = {c["id"] for c in cards()}
    out: dict[str, set[str]] = {}
    for card, topics in c2l.items():
        if card in known:
            for t in topics:
                out.setdefault(t, set()).add(card)
    return out


def card_for(topic: str, name: str, member: dict[str, set[str]]) -> str | None:
    known = _card_words()
    if topic in known:
        return topic
    if topic in reviewed():
        return reviewed()[topic]
    holders = (member.get(topic) or set()) | _aliases().get(topic, set())
    if len(holders) == 1:
        return next(iter(holders))
    if holders:
        return _band(name, holders, floor=0.0)
    return _band(name)


def card_for_outside(name: str, skills: list[str], card_outside: dict[str, list[str]]) -> str | None:
    known = _card_words()
    by_name = [c["id"] for c in cards() if c["name"].casefold() == (name or "").casefold()]
    if by_name:
        return by_name[0]
    votes: dict[str, int] = {}
    for card, xs in card_outside.items():
        if card in known:
            n = len(set(xs) & set(skills))
            if n:
                votes[card] = n
    if not votes:  # no founder or pack card holds these skills: the reviewed crosswalk's cards for them
        for s in skills:
            if s in reviewed():
                votes[reviewed()[s]] = votes.get(reviewed()[s], 0) + 1
    if votes:
        best = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))
        if len(best) == 1 or best[0][1] > best[1][1]:
            return best[0][0]
    return _band(name)
