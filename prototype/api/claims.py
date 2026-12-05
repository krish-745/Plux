"""Prerequisite-claim check (04c section 6, DSY-04), the "A3" variant chosen on 3 Dec from `claim-experiment`.

Deterministic code, no model call, no embedding, about 0.3 ms a sentence. For a reply sentence that names two skills
and joins them with a prerequisite connector ("A needs B", "B comes before A", "A depends on B"), the graph must hold
that `requires` edge in that direction. If it does not, the sentence is blocked. A sentence that names fewer than two
skills, or joins them with no known connector, is not a claim this check can read: it passes ("unchecked").

How it was chosen (580 sentences from real graph edges, held-out half): exact 04c connectors caught 45% of false
claims, stemming alone 50%, stemming plus more connector words 73% at 1% wrong blocks. Meaning match (embeddings)
could not tell direction (reversed claims scored 0.84 against 0.865 for true ones). Its soft tier is a later step.
Known holes: paraphrases outside the connector list, and loose names the lexicon does not hold (about 18% recall there).

On by default since the tech lead signed the lexicon and stop list (DECISIONS O7); `CLAIM_CHECK=0` (or false, no, off) turns it off.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass

# 04c section 6 connectors, as written
CONN_F = ["needs", "requires", "leans on", "builds on"]  # "A conn B": A requires B
CONN_R = ["comes before", "before you", "opens", "feeds"]  # "A conn B": B requires A
# what the experiment added (A3): more wording, matched on stems
EXTRA_F = ["depends on", "relies on", "based on", "built on", "need", "first need", "rely on", "depend on"]
EXTRA_R = ["prerequisite for", "needed for", "before", "open", "feed"]
# tech-3's O7 review (T150, 3 Dec): two more wordings, found in the dev half's misses
EXTRA_R += ["first makes", "is needed for"]

# Names too common to count as a claim by themselves (04c stop list idea). A surface that names more than
# MAX_IDS skills is also dropped: it is ambiguous, so it can't show which skill the sentence means.
STOP = {"graph", "tree", "set", "function", "functions", "algorithm", "algorithms", "data", "system", "systems", "model",
        "models", "network", "networks", "analysis", "design", "method", "methods", "basics", "introduction", "overview",
        "concepts", "theory"}
MAX_IDS = 2
MIN_LEN = 4
# O7 review: a name cut short ("Assembly language programming" for "... basics") still names its skill. The first 2 or
# more words of a name count when they are 10+ characters, aren't a full name already, and point to at most MAX_IDS
# skills.
PREFIX_WORDS, PREFIX_CHARS = 2, 10
REFRESH_S = 300  # a course change adds skills and edges; reload the graph at most this often


def stem(w: str) -> str:
    w = w.lower()
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _phrases(lst: list[str]) -> list[list[str]]:
    return [[stem(x) for x in p.split()] for p in lst]


_F = _phrases(CONN_F + EXTRA_F)
_R = _phrases(CONN_R + EXTRA_R)


def _has(tokens: list[str], ph: list[str]) -> bool:
    n = len(ph)
    return any(tokens[i:i + n] == ph for i in range(len(tokens) - n + 1))


def _short(name: str) -> str:
    return re.split(r"[:(]", name)[0].strip()


@dataclass
class Result:
    status: str  # support | block | unchecked
    reason: str = ""
    pair: tuple[str, str] | None = None  # skill ids the sentence was judged on


class Claims:
    """Lexicon of skill names plus the set of (skill, prerequisite) edges."""

    def __init__(self, skills: list[dict], requires: set[tuple[str, str]]):
        self.req = requires
        surf: dict[str, set[str]] = {}
        for s in skills:
            names = {_short(s["name"]).lower(), s["name"].lower()} | {str(a).lower() for a in (s.get("aliases") or [])}
            for f in names:
                if len(f) >= MIN_LEN and f not in STOP:
                    surf.setdefault(f, set()).add(s["id"])
        pre: dict[str, set[str]] = {}
        for s in skills:
            for name in {_short(s["name"]), s["name"]} | {str(a) for a in (s.get("aliases") or [])}:
                w = name.lower().split()
                for k in range(PREFIX_WORDS, len(w)):
                    p = " ".join(w[:k]).rstrip(",:")
                    if len(p) >= PREFIX_CHARS and p not in surf and p not in STOP:
                        pre.setdefault(p, set()).add(s["id"])
        surf.update(pre)
        self.surf = {k: v for k, v in surf.items() if len(v) <= MAX_IDS}
        order = sorted(self.surf, key=len, reverse=True)
        self.rx = re.compile(r"(?<![\w])(" + "|".join(re.escape(x) for x in order) + r")(?![\w])", re.I) if order else None

    def check(self, sentence: str) -> Result:
        if not self.rx:
            return Result("unchecked", "empty lexicon")
        ms = [(m.start(), m.end(), self.surf[m.group(1).lower()]) for m in self.rx.finditer(sentence)]
        if len(ms) < 2:
            return Result("unchecked", "fewer than two skills named")
        verdict = Result("unchecked", "no prerequisite connector")
        for (_, e1, ids1), (s2, _, ids2) in zip(ms, ms[1:]):  # each neighbouring pair of mentions
            if ids1 == ids2:
                continue
            toks = [stem(x) for x in re.findall(r"[a-z']+", sentence[e1:s2].lower())]
            # when wording for both directions matches ("is needed for" holds "need"), the longer phrase decides
            f = max((len(p) for p in _F if _has(toks, p)), default=0)
            r = max((len(p) for p in _R if _has(toks, p)), default=0)
            fwd, rev = f > 0 and f >= r, r > 0 and r >= f
            if not fwd and not rev:
                continue
            backed = None
            for a in ids1:
                for b in ids2:
                    if fwd and not rev:
                        ok = (a, b) in self.req
                    elif rev and not fwd:
                        ok = (b, a) in self.req
                    else:
                        ok = (a, b) in self.req or (b, a) in self.req
                    if ok:
                        backed = (a, b)
            if backed is None:
                return Result("block", "prerequisite not in the graph", (next(iter(ids1)), next(iter(ids2))))
            verdict = Result("support", "backed by the graph", backed)
        return verdict


# ---- the live instance: built from the graph tables, reloaded now and then -----------------------------------------

_cache: dict = {"obj": None, "at": 0.0}


def enabled() -> bool:
    return os.environ.get("CLAIM_CHECK", "").strip().lower() not in ("0", "false", "no", "off")


def _aliases(v) -> list:
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            return []
    return list(v or [])


def load() -> Claims:
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT id, name, aliases FROM kg_skills")
        skills = [{"id": r["id"], "name": r["name"], "aliases": _aliases(r["aliases"])} for r in cur.fetchall()]
        ids = {s["id"] for s in skills}
        cur.execute("SELECT src, dst FROM kg_edges WHERE type IN ('requires', 'needs')")
        req = {(r["src"], r["dst"]) for r in cur.fetchall() if r["src"] in ids and r["dst"] in ids and r["src"] != r["dst"]}
    return Claims(skills, req)


def live() -> Claims | None:
    """The cached checker, or None when the graph can't be read (the check then stays silent, never breaks a turn)."""
    now = time.monotonic()
    if _cache["obj"] is None or now - _cache["at"] > REFRESH_S:
        try:
            _cache["obj"], _cache["at"] = load(), now
        except Exception:  # noqa: BLE001
            _cache["at"] = now  # don't retry on every sentence
    return _cache["obj"]


def reset() -> None:
    _cache["obj"], _cache["at"] = None, 0.0


def bad(sentence: str) -> list[str]:
    """For `professor._bad`: a reason when the sentence states a prerequisite the graph does not hold, else []."""
    if not enabled():
        return []
    c = live()
    if c is None:
        return []
    r = c.check(sentence)
    return ["states a prerequisite the graph does not hold"] if r.status == "block" else []
