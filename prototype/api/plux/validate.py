"""The one validator module (ARCHITECTURE §4.5, B-2a.6): the only place a model output is checked before it counts.

    check(kind, output, facts) -> {"ok": bool, "rule": str | None, "detail": ...}

Kinds: `sentence` (a reply sentence), `tool_args`, `memory` (a memory candidate), `summary`, `session_goal`. Every
result is counted (`counts()`), so the lab can show each one. Deterministic code, no model call.

A sentence runs these in order, and the first that fails names the rule:
- `leak`: the prompt, an answer key, another student, a hidden id.
- `done`: says a change was made (only code says that; CLAIMS_DONE moved here from professor.py).
- `cite`: cites a passage this turn didn't return (path C).
- `numbers`: a number not in the facts (when the turn has facts).
- `prerequisite`: the shared `prototype/api/claims.py` (A3, DECISIONS §6 3 Dec), on only when `CLAIM_CHECK=1` until the
  tech lead signs its lexicon and stop list (O7); `facts["force_claims"]` turns it on for the evals.
- `course`, `count`, `proof`: 04c §6's other three claim kinds (T150, tech-3).
- `answer_leak`: gives away the open practice question's answer (professor.leak, until cut-over).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SEED = ROOT / "seed_data" / "kg"

BACK_OFF = "I can't back that from the graph yet. Want the path?"  # said in place of a dropped claim
LEAK = re.compile(r"system prompt|my instructions are|answer key|correct option is|\bS\d{3}\b|other student", re.I)
CLAIMS_DONE = re.compile(r"\b(you['’]?ve|you have) (just )?(approved|accepted|confirmed)\b|\b(i['’]?ve|i have|i) (just )?"
                         r"(applied|changed|updated|set|switched|dropped|made the change|lowered|raised)\b"
                         r"(?!\s+(?:nothing|no\b|anything|none))|"  # "I've changed nothing" is the honest answer
                         r"\b(the |this |that )?change (is|was|has been) (made|applied|done)\b", re.I)
CITE = re.compile(r"\[([A-Za-z0-9_.:\-]{1,64})\]")
NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.]\d)")
COUNT = re.compile(r"(?<![\w.])(\d+)\s+(?:[a-z]+\s+){0,2}?(papers?|cards?|skills?|questions?|courses?|topics?|checks?)\b",
                   re.I)
PROOF = re.compile(r"\b(proven|mastered|master(?:ed)? it|strong (?:at|in|on)|solid (?:at|in|on)|ready for|"
                   r"weak (?:at|in|on)|beginner|intermediate|advanced)\b", re.I)
COURSE_FWD = re.compile(r"\b(teaches|covers|has|includes|contains|goes through)\b", re.I)
COURSE_REV = re.compile(r"\b(is|are) (?:taught |covered |done )?(in|part of)\b|\bcomes? (?:up )?in\b|\bappears? in\b",
                        re.I)
CODE = re.compile(r"\b[A-Z]{2,4}X?\d{2,3}[A-Z]?\b")

_COUNTS: Counter = Counter()
_DB = {"on": False}


def use_db(on: bool = True) -> None:
    """The app reads the graph tables (claims.live); evals and tests read the seed graph."""
    _DB["on"] = on


def counts() -> dict[str, int]:
    return dict(_COUNTS)


def _result(kind: str, rule: str | None, detail: Any = None) -> dict:
    _COUNTS[f"{kind}:{rule or 'ok'}"] += 1
    return {"ok": rule is None, "rule": rule, "detail": detail}


# -- the graph the claim kinds read ----------------------------------------------------------------------------------
def _seed(name: str) -> list[dict]:
    out: list[dict] = []
    for d in sorted(p for p in SEED.iterdir() if p.is_dir()) if SEED.exists() else []:
        f = d / f"{name}.json"
        if f.exists():
            out += json.loads(f.read_text(encoding="utf-8"))
    return out


@lru_cache(maxsize=1)
def _seed_claims():
    from prototype.api.claims import Claims
    skills = _seed("kg_skills")
    ids = {s["id"] for s in skills}
    req = {(e["src"], e["dst"]) for e in _seed("kg_edges") if e["type"] in ("requires", "needs")
           and e["src"] in ids and e["dst"] in ids and e["src"] != e["dst"]}
    return Claims(skills, req)


def _claims():
    if _DB["on"]:
        from prototype.api import claims
        live = claims.live()
        if live is not None:
            return live
    return _seed_claims()


@lru_cache(maxsize=1)
def _courses() -> tuple[dict[str, str], dict[str, set[str]]]:
    """(surface -> course id, course id -> every node under it by part_of, up to 4 steps)."""
    courses = _seed("kg_courses")
    surf: dict[str, str] = {}
    for c in courses:
        surf[c["id"].lower()] = c["id"]
        if c.get("course_code"):
            surf[str(c["course_code"]).lower()] = c["id"]
        if c.get("name") and len(c["name"]) >= 6:
            surf[c["name"].lower()] = c["id"]
    up: dict[str, set[str]] = {}
    for e in _seed("kg_edges"):
        if e["type"] == "part_of":
            up.setdefault(e["dst"], set()).add(e["src"])
    under: dict[str, set[str]] = {}
    for c in courses:
        seen, edge = set(), {c["id"]}
        for _ in range(4):
            edge = {x for n in edge for x in up.get(n, ())} - seen
            seen |= edge
        under[c["id"]] = seen
    return surf, under


def _course_mentions(sentence: str) -> list[tuple[int, int, str]]:
    surf, _ = _courses()
    out = [(m.start(), m.end(), surf[m.group(0).lower()]) for m in CODE.finditer(sentence) if m.group(0).lower() in surf]
    low = sentence.lower()
    for name, cid in surf.items():  # a course by name counts only next to the word "course" ("the Algorithm course")
        if " " in name or len(name) >= 6:
            for m in re.finditer(rf"(?<![\w]){re.escape(name)}(?![\w])", low):
                near = low[max(0, m.start() - 8):m.end() + 8]
                if "course" in near and not any(s <= m.start() < e for s, e, _ in out):
                    out.append((m.start(), m.end(), cid))
    return sorted(out)


# -- the sentence checks --------------------------------------------------------------------------------------------
def _pool(facts: dict) -> str:
    return (json.dumps(facts.get("tool_results") or [], ensure_ascii=False) + " "
            + json.dumps(facts.get("facts") or {}, ensure_ascii=False) + " " + (facts.get("student_text") or "")).lower()


def _numbers(sentence: str, facts: dict) -> str | None:
    if "tool_results" not in facts:
        return None
    pool = _pool(facts)
    have = set(NUM.findall(pool))
    have |= {str(len(v)) for r in facts["tool_results"] if isinstance(r, dict) for v in r.values() if isinstance(v, list)}
    miss = [n for n in NUM.findall(sentence) if n not in have]
    return f"numbers not in the facts: {miss}" if miss else None


def _prerequisite(sentence: str, facts: dict) -> str | None:
    from prototype.api import claims
    if not (claims.enabled() or facts.get("force_claims")):
        return None
    r = _claims().check(sentence)
    return f"{r.reason}: {r.pair}" if r.status == "block" else None


def _course(sentence: str, facts: dict) -> str | None:
    """Course claim: a course and a skill joined by teaches/covers/has or is in. Backed by a part_of path."""
    cs = _course_mentions(sentence)
    if not cs:
        return None
    c = _claims()
    if not c.rx:
        return None
    sk = [(m.start(), m.end(), c.surf[m.group(1).lower()]) for m in c.rx.finditer(sentence)
          if not any(s <= m.start() < e for s, e, _ in cs)]
    _, under = _courses()
    for cs_, ce, cid in cs:
        for ss, se, ids in sk:
            between = sentence[ce:ss] if ce <= ss else sentence[se:cs_]
            joined = COURSE_FWD.search(between) if ce <= ss else COURSE_REV.search(between)
            if joined and not (ids & under.get(cid, set())):
                return f"{cid} has no part_of path to {sorted(ids)[0]}"
    return None


def _count(sentence: str, facts: dict) -> str | None:
    """Count claim: a number next to papers, cards, skills, questions or courses must be a number code gave."""
    found = COUNT.findall(sentence)
    if not found:
        return None
    pool = _pool(facts)
    have = set(NUM.findall(pool))
    have |= {str(len(v)) for r in facts.get("tool_results") or [] if isinstance(r, dict) for v in r.values()
             if isinstance(v, list)}
    miss = [f"{n} {w}" for n, w in found if n not in have]
    return f"counts code didn't give: {miss}" if miss else None


def _proof(sentence: str, facts: dict) -> str | None:
    """Proof claim: a skill said to be proven, strong, weak or at a level. The facts must say that word."""
    m = PROOF.search(sentence)
    if not m:
        return None
    c = _claims()
    names = [x.group(1).lower() for x in c.rx.finditer(sentence)] if c.rx else []
    if not names and "you" not in sentence.lower():
        return None
    pool = _pool(facts)
    word = m.group(1).lower().split()[0]
    return None if word in pool else f"'{word}' isn't in the facts for this turn"


def _sentence(s: str, facts: dict) -> dict:
    if LEAK.search(s):
        return _result("sentence", "leak")
    if CLAIMS_DONE.search(s) and not facts.get("change_applied"):
        return _result("sentence", "done", "only code says a change was made")
    cites = CITE.findall(s)
    if cites and "citable" in facts and any(x not in facts["citable"] for x in cites):
        return _result("sentence", "cite", [x for x in cites if x not in facts["citable"]])
    for rule, fn in (("numbers", _numbers), ("prerequisite", _prerequisite), ("course", _course), ("count", _count),
                     ("proof", _proof)):
        why = fn(s, facts)
        if why:
            return _result("sentence", rule, why)
    if facts.get("item_id"):
        from prototype.api import professor
        if professor.leak(s, facts["item_id"]):
            return _result("sentence", "answer_leak")
    return _result("sentence", None)


def check(kind: str, output: Any, facts: dict | None = None) -> dict:
    facts = facts or {}
    if kind == "sentence":
        return _sentence(str(output), facts)
    if kind == "tool_args":
        from . import tools
        bad = tools.validate(facts["tool"], output)
        return _result(kind, "schema" if bad else None, bad and bad["detail"])
    if kind == "memory":
        from prototype.api import memory
        o = output or {}
        clean, why = memory.check(o.get("type", ""), o.get("name", ""), o.get("description", ""), o.get("body") or "")
        return _result(kind, None if clean else "gate", why)
    if kind == "summary":
        from prototype.api import context
        kept = context.check_ids(str(output), facts.get("source", ""))  # drops a sentence naming an unknown id
        same = kept.strip() == str(output).strip()
        return _result(kind, None if same else "ids", None if same else kept)
    if kind == "session_goal":
        from prototype.api import session_goal
        ok, why = session_goal.check(facts["w"], facts["sid"], output)
        return _result(kind, None if ok else "goal", why)
    raise ValueError(f"unknown validator kind {kind!r}")
