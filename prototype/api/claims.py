"""The graph claim matcher (LLM v2 step 12 core; PRD v2 04c §6, DSY-04). Deterministic code, no model call.

A sentence Plux is about to say is checked for claims about the graph:
- prerequisite: two mentions joined by needs, requires, leans on, builds on (the first needs the second) or comes
  before, opens, feeds (the second needs the first), or "before you <A> ... <B>" (A needs B). Backed by a direct
  `requires` edge in the graph or in this turn's tool results;
- course: "<course or topic> teaches / covers / has <skill or topic>" or "<skill or topic> is in <course or topic>".
  Backed when the member sits under the container within two `part_of` hops (skill, topic, course);
- proof: a skill mention with a proof word (proven, shaky, in progress, not started). Backed when the frontier or a
  tool result gives that skill that word.
Count claims stay with the existing number check (professor._bad). A mention with no claim pattern is not checked.

Mentions are whole words from the graph's names and aliases, longest first. A short name (under 4 characters) or a
common word (STOP) counts only when this turn's tools or the frontier named the node, so everyday words aren't claims.
Every edge is unreviewed for now (decided 2026-12-01 with explain_path), so a prerequisite claim with "must",
"have to" or "need to first" fails: it has to use the hedged wording (03e §4).

Wiring next to leak() and the template line ("I can't back that from the graph yet. Want the path?") are Claude-A's.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from prototype.api import db

TOKEN = re.compile(r"[a-z0-9]+")
SHORT = 4
STOP = {("graph",), ("graphs",), ("tree",), ("trees",), ("set",), ("sets",), ("stack",), ("stacks",), ("queue",),
        ("queues",), ("sort",), ("sorting",), ("list",), ("lists",), ("array",), ("arrays",), ("heap",), ("map",),
        ("table",), ("search",), ("function",), ("functions",), ("matrix",), ("class",), ("object",), ("string",),
        ("model",), ("file",), ("process",), ("memory",), ("network",), ("pointer",), ("loop",), ("loops",),
        ("time",), ("space",), ("order",), ("energy",), ("power",), ("work",), ("design",), ("data",)}

PRE_FIRST_NEEDS = re.compile(r"\b(needs?|requires?|leans? on|builds? on|depends? on|feeds? on)\b")
PRE_SECOND_NEEDS = re.compile(r"\b(comes? before|opens?|feeds?)\b")
CONTAINER_FIRST = re.compile(r"\b(teach(es)?|covers?|has|have)\b")
MEMBER_FIRST = re.compile(r"\b(is|are) in\b")
BEFORE_YOU = re.compile(r"\bbefore you\b")
HARD = re.compile(r"\b(must|have to|has to|need to first|needs to first)\b")
PROOF = {"proven": "Proven", "shaky": "Shaky", "in progress": "In progress", "not started": "Not started"}
PROOF_RE = re.compile(r"\b(proven|shaky|in progress|not started)\b")
MAX_GAP_WORDS = 8


@dataclass
class Mention:
    start: int  # character offsets in the lower-cased sentence
    end: int
    ids: set[str]


@dataclass
class Lexicon:
    names: dict[tuple[str, ...], set[str]] = field(default_factory=dict)
    restricted: set[tuple[str, ...]] = field(default_factory=set)  # short or common: need the turn to name them
    lengths: dict[str, list[int]] = field(default_factory=dict)  # first token -> name lengths, longest first
    kinds: dict[str, str] = field(default_factory=dict)
    requires: set[tuple[str, str]] = field(default_factory=set)  # (needs, needed)
    parents: dict[str, set[str]] = field(default_factory=dict)  # part_of: child -> parents
    reviewed: set[tuple[str, str]] = field(default_factory=set)  # none yet: every edge is unreviewed

    @classmethod
    def build(cls, nodes, requires=(), part_of=()) -> "Lexicon":
        """nodes: [(id, kind, [names and aliases])]; requires: [(src needs dst)]; part_of: [(child, parent)]."""
        lex = cls()
        for nid, kind, surfaces in nodes:
            lex.kinds[nid] = kind
            for s in surfaces:
                toks = tuple(TOKEN.findall((s or "").lower()))
                if not toks:
                    continue
                lex.names.setdefault(toks, set()).add(nid)
                if len(" ".join(toks)) < SHORT or toks in STOP:
                    lex.restricted.add(toks)
        for toks in lex.names:
            lex.lengths.setdefault(toks[0], []).append(len(toks))
        for k in lex.lengths:
            lex.lengths[k] = sorted(set(lex.lengths[k]), reverse=True)
        lex.requires = set(requires)
        for c, p in part_of:
            lex.parents.setdefault(c, set()).add(p)
        return lex


def mentions(sentence: str, lex: Lexicon, allowed=frozenset()) -> list[Mention]:
    low = sentence.lower()
    toks = list(TOKEN.finditer(low))
    out: list[Mention] = []
    i = 0
    while i < len(toks):
        hit = None
        for n in lex.lengths.get(toks[i].group(), ()):
            key = tuple(t.group() for t in toks[i:i + n])
            if len(key) == n and key in lex.names:
                ids = lex.names[key] & set(allowed) if key in lex.restricted else lex.names[key]
                if ids:
                    hit = (n, ids)
                    break
        if hit:
            n, ids = hit
            out.append(Mention(toks[i].start(), toks[i + n - 1].end(), set(ids)))
            i += n
        else:
            i += 1
    return out


def _of(m: Mention, lex: Lexicon, kinds: tuple[str, ...]) -> set[str]:
    return {x for x in m.ids if lex.kinds.get(x) in kinds}


def _under(member: str, container: str, lex: Lexicon) -> bool:
    one = lex.parents.get(member, set())
    return container in one or any(container in lex.parents.get(p, set()) for p in one)


def check(sentence: str, lex: Lexicon, *, allowed=frozenset(), frontier=(), tool_edges=(),
          known_proof: dict[str, str] | None = None) -> list[str]:
    """The failed claims in one sentence ([] when every claim is backed or there is none). `allowed`: node ids this
    turn's tools or frontier named; `frontier`: context.frontier_of lines; `tool_edges`: (src, dst, type) from this
    turn's tool results; `known_proof`: {skill: proof word} from tool results."""
    low = sentence.lower()
    named = set(allowed) | {ln.split(" | ")[0] for ln in frontier}
    ms = mentions(sentence, lex, named)
    requires = lex.requires | {(a, b) for a, b, t in tool_edges if t == "requires"}
    tool_part = {(a, b) for a, b, t in tool_edges if t == "part_of"}
    learnable = ("skill", "topic")
    bad: list[str] = []

    def _span(side: list[Mention]) -> str:
        return " / ".join(low[m.start:m.end] for m in side)

    def prereq(needs: list[Mention], needed: list[Mention]) -> None:
        """Every mention on each side of the verb, so an everyday word that is also a skill name ("a solid handle
        on ...") can't make a false claim (decided 2026-12-01, gold row G05): backed when any pair is."""
        pairs = [(x, y) for a in needs for x in _of(a, lex, learnable) for c in needed for y in _of(c, lex, learnable)
                 if x != y]
        if not pairs:
            return
        hit = [p for p in pairs if p in requires]
        if not hit:
            bad.append(f"prerequisite not in the graph: {_span(needs)} needs {_span(needed)}")
        elif HARD.search(low) and not any(p in lex.reviewed for p in hit):
            bad.append(f"prerequisite stated as certain on an unreviewed edge: {_span(needs)}")

    def course(members: list[Mention], containers: list[Mention]) -> None:
        pairs = [(x, y) for m in members for x in _of(m, lex, learnable)
                 for c in containers for y in _of(c, lex, ("course", "topic")) if x != y]
        if pairs and not any(_under(x, y, lex) or (x, y) in tool_part for x, y in pairs):
            bad.append(f"course claim not in the graph: {_span(members)} in {_span(containers)}")

    def inside(a: int, b: int) -> bool:
        return any(m.start <= a and b <= m.end for m in ms)

    verbs = []  # (start, end, kind) outside any mention
    for kind, rx in (("first_needs", PRE_FIRST_NEEDS), ("second_needs", PRE_SECOND_NEEDS),
                     ("container_first", CONTAINER_FIRST), ("member_first", MEMBER_FIRST)):
        verbs += [(v.start(), v.end(), kind) for v in rx.finditer(low) if not inside(v.start(), v.end())]
    verbs.sort(key=lambda v: (v[0], -v[1]))
    taken: set[int] = set()
    clean = []
    for v in verbs:  # "feeds on" is first_needs only: the earlier, longer match wins
        if not any(i in taken for i in range(v[0], v[1])):
            clean.append(v)
            taken.update(range(v[0], v[1]))
    for i, (vs, ve, kind) in enumerate(clean):
        lo = clean[i - 1][1] if i else 0
        hi = clean[i + 1][0] if i + 1 < len(clean) else len(low)
        left = [m for m in ms if lo <= m.start and m.end <= vs and len(low[m.end:vs].split()) <= MAX_GAP_WORDS]
        right = [m for m in ms if ve <= m.start and m.end <= hi and len(low[ve:m.start].split()) <= MAX_GAP_WORDS]
        if not (left and right):
            continue
        if kind == "first_needs":
            prereq(left, right)
        elif kind == "second_needs":
            prereq(right, left)
        elif kind == "container_first":
            course(right, left)
        else:
            course(left, right)
    b = BEFORE_YOU.search(low)
    if b:
        after = [m for m in ms if m.start >= b.end()]
        if len(after) >= 2:
            prereq(after[:1], after[1:])

    words = {ln.split(" | ")[0]: ln.split(" | ")[2] for ln in frontier if ln.count(" | ") >= 3}
    words.update(known_proof or {})
    for pw in PROOF_RE.finditer(low):
        skills = [m for m in ms if _of(m, lex, ("skill",))]
        if not skills:
            continue
        near = min(skills, key=lambda m: min(abs(m.start - pw.end()), abs(pw.start() - m.end)))
        want = PROOF[pw.group(1)]
        if not any(words.get(x) == want for x in _of(near, lex, ("skill",))):
            bad.append(f"proof word not backed: {low[near.start:near.end]} {pw.group(1)}")
    return bad


_LEX: Lexicon | None = None


def lexicon(conn=None) -> Lexicon:
    """The whole graph's lexicon (skills, topics, courses with names, aliases and codes), built once. `conn`: read
    through that connection instead, uncached (tests use the dev graph without binding the app's connection)."""
    global _LEX
    if conn is not None or _LEX is None:
        nodes: list[tuple[str, str, list[str]]] = []
        with (conn.cursor() if conn is not None else db.cursor()) as cur:
            cur.execute("SELECT id, name, aliases FROM kg_skills")
            nodes += [(r["id"], "skill", [r["name"], *(r["aliases"] or [])]) for r in cur.fetchall()]
            cur.execute("SELECT id, name FROM kg_topics")
            nodes += [(r["id"], "topic", [r["name"]]) for r in cur.fetchall()]
            cur.execute("SELECT id, name, course_code FROM kg_courses")
            nodes += [(r["id"], "course", [r["name"], r["course_code"], r["id"]]) for r in cur.fetchall()]
            cur.execute("SELECT src, dst, type FROM kg_edges WHERE type IN ('requires', 'part_of')")
            edges = cur.fetchall()
        lex = Lexicon.build(nodes, requires=[(e["src"], e["dst"]) for e in edges if e["type"] == "requires"],
                            part_of=[(e["src"], e["dst"]) for e in edges if e["type"] == "part_of"])
        if conn is not None:
            return lex
        _LEX = lex
    return _LEX
