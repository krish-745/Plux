"""Steps 4 and 5, and the cheap rejects before any chat call: is the file already in the graph, is it off-topic, which
courses is it from, and which skills may the model choose from.

Numbers from the 2026-12-01 tests (48 real files with the course hidden, 18 hand-written files; live-ingest.md):
- 3 courses + each piece's 20 nearest skills: the right skill is on the list for 95.5% of tags (98.8% over the whole
  seed), median list 152. 5 courses made the model worse (longer list); 1 course missed too many skills.
- 10 voters per piece at 1/rank: 5 or 20 voters changed nothing.
- Off-topic: a file whose best piece is under 0.45 cosine to every skill caught 12/12 off-topic files and rejected 0/48
  real ones (real files' best piece: 0.525 at the lowest).
- Already in the graph: 70% of pieces each at least 80% inside one existing note caught 46/48 re-uploads.
"""
from __future__ import annotations

import hashlib
import logging
from collections import Counter, defaultdict

import numpy as np

from kb.ingest.tags import MIN_WORDS, grams

TOP_COURSES, VOTERS, NEAR = 3, 10, 20
OFF_TOPIC_BELOW = 0.45
DUP_PIECE, DUP_SHARE = 0.8, 0.7
COMMON_GRAM = 200  # a 4-gram in this many notes is boilerplate, not evidence of a copy


# ---------- the skill index: every skill's vector and the courses (or areas) it sits under ----------
_matrix: dict = {}
log = logging.getLogger("kb.ingest.locate")


def _skill_matrix(conn, model: str):
    """(ids, unit rows) of the skill vectors for `model`, cached in the process by database and by a hash of every
    vector's text_sha (an edited skill is re-embedded with a new text_sha, so the hash changes). None when there are none.
    A zero-norm row is left out and logged: one bad row must not stop every upload."""
    key = conn.execute("""SELECT current_database(), count(*), md5(coalesce(string_agg(v.item_id || ':' || v.text_sha, ','
                                 ORDER BY v.item_id), ''))
                          FROM kg_vectors v JOIN kg_nodes k ON k.id = v.item_id AND k.kind = 'skill'
                          WHERE v.model = %s""", (model,)).fetchone()
    if not key[1]:
        return None
    if _matrix.get("key") == (model, *key):
        return _matrix["value"]
    rows = conn.execute("""SELECT v.item_id, v.embedding::text FROM kg_vectors v
                           JOIN kg_nodes k ON k.id = v.item_id AND k.kind = 'skill'
                           WHERE v.model = %s ORDER BY v.item_id""", (model,)).fetchall()
    mat = np.array([np.array(r[1].strip("[]").split(","), dtype=np.float32) for r in rows], dtype=np.float32)
    norms = np.linalg.norm(mat, axis=1)
    ok = norms > 0
    if not ok.all():
        log.warning("skipping %d skill vectors with zero norm: %s", (~ok).sum(), [r[0] for r, k in zip(rows, ok) if not k][:5])
    ids = [r[0] for r, k in zip(rows, ok) if k]
    mat = mat[ok] / norms[ok][:, None]
    value = (ids, mat) if ids else None
    _matrix.update(key=(model, *key), value=value)
    return value


def skill_index(conn, model: str) -> dict | None:
    """{ids, mat (unit rows), courses {skill: set}, of_course {course: [skills]}, name, topic, topic_name, course_name,
    graph}. The vector matrix is cached (_skill_matrix); the tree and names are read fresh on every call, so an admin
    edit (a renamed skill, a skill moved to another topic) shows at once. None when there are no skill vectors."""
    m = _skill_matrix(conn, model)
    if m is None:
        return None
    ids, mat = m
    courses, of_course, topic = defaultdict(set), defaultdict(list), {}
    # skill -part_of-> L2 topic -part_of-> course (cs, me, econ, common) or area (founder, design): three levels
    for skill, t, c in conn.execute("""SELECT e1.src, e1.dst, e2.dst FROM kg_edges e1
                                       JOIN kg_nodes s ON s.id = e1.src AND s.kind = 'skill'
                                       JOIN kg_edges e2 ON e2.src = e1.dst AND e2.type = 'part_of'
                                       JOIN kg_nodes c ON c.id = e2.dst AND c.kind IN ('course', 'area')
                                       WHERE e1.type = 'part_of' ORDER BY 1, 2, 3"""):
        courses[skill].add(c)
        topic.setdefault(skill, t)
    for s in ids:
        for c in courses[s]:
            of_course[c].append(s)
    name = dict(conn.execute("SELECT id, name FROM kg_skills"))
    tname = dict(conn.execute("SELECT id, name FROM kg_topics"))
    cname = {**tname, **dict(conn.execute("SELECT id, name FROM kg_courses"))}
    graph = dict(conn.execute("SELECT id, graph FROM kg_nodes WHERE kind = 'skill'"))
    return {"ids": ids, "mat": mat, "courses": courses, "of_course": of_course, "name": name, "topic": topic,
            "topic_name": tname, "course_name": cname, "graph": graph}


def piece_text(p: dict) -> str:
    return f"{p['title']}\n{p['text']}"[:24000]  # a note row is "name + text" (kg_search_rows); same cap as vectors.py


def nearest(index: dict, vecs: np.ndarray, n: int = NEAR) -> list[tuple[list[str], list[float]]]:
    """Each piece's min(n, skills) nearest skills (ids, cosines), best first; ties by id."""
    sim = vecs @ index["mat"].T
    ids = np.array(index["ids"])
    m = min(n, len(ids))
    out = []
    for row in sim:
        top = np.lexsort((ids, -row))[:m]  # by score, then id: ties at the cutoff are cut the same way every time
        out.append(([str(ids[j]) for j in top], [float(row[j]) for j in top]))
    return out


def vote(index: dict, near: list, top: int = TOP_COURSES) -> list[tuple[str, float]]:
    """Each piece's VOTERS nearest skills give their courses 1/rank; the top courses over the whole file."""
    votes = Counter()
    for ids, _ in near:
        for rank, s in enumerate(ids[:VOTERS]):
            for c in index["courses"].get(s, ()):
                votes[c] += 1 / (rank + 1)
    return sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))[:top]


def off_topic(near: list) -> bool:
    return not near or max(s[0] for _, s in near) < OFF_TOPIC_BELOW


def shortlist(index: dict, courses: list[str], near: list) -> tuple[str, set[str]]:
    """The skill list the model reads, in the offline tagger's format: `skill_id | name` under course and module
    headings, courses in vote order (the prompt says to prefer the earlier one), then each piece's nearest skills."""
    lines, listed = [], set()
    for c in courses:
        lines.append(f"## {index['course_name'].get(c, c)}")
        by_topic = defaultdict(list)
        for s in sorted(index["of_course"].get(c, ())):
            by_topic[index["topic"].get(s, "")].append(s)
        for t, ss in sorted(by_topic.items(), key=lambda kv: index["topic_name"].get(kv[0], kv[0])):
            lines.append(f"### {index['topic_name'].get(t, t)}")
            lines += [f"{s} | {index['name'].get(s, s)}" for s in ss if s not in listed]
            listed.update(ss)
    rest = [s for ids, _ in near for s in ids if s not in listed]
    rest = list(dict.fromkeys(rest))
    if rest:
        lines.append("## Other close skills (from any course)")
        lines += [f"{s} | {index['name'].get(s, s)}" for s in rest]
        listed.update(rest)
    return "\n".join(lines), listed


# ---------- already in the graph: a piece's text inside one existing note ----------
_grams: dict = {}


def note_grams(conn) -> tuple[dict, dict]:
    """({note id: its 4-gram set}, {4-gram: note ids}) over every note, cached by database and a hash of every note's
    text, so an edit in place or another database with the same counts is seen."""
    key = conn.execute("""SELECT current_database(), count(*),
                                 md5(coalesce(string_agg(md5(coalesce(note_text, '')), '' ORDER BY id), ''))
                          FROM kg_notes""").fetchone()
    if _grams.get("key") == key:
        return _grams["value"]
    per, index = {}, defaultdict(set)
    for nid, text in conn.execute("SELECT id, note_text FROM kg_notes"):
        g, _ = grams(text or "")
        per[nid] = g
        for x in g:
            index[x].add(nid)
    _grams.update(key=key, value=(per, index))
    return per, index


def contained(conn, text: str) -> tuple[float, str | None] | None:
    """(share of the text's 4-grams found in the one existing note that holds most of them, that note), or None for a
    text too short to judge (under MIN_WORDS words)."""
    g, n = grams(text)
    if n < MIN_WORDS or not g:
        return None
    _, index = note_grams(conn)
    hits = Counter()
    for x in g:
        ids = index.get(x, ())
        if len(ids) < COMMON_GRAM:
            hits.update(ids)
    if not hits:
        return 0.0, None
    nid, k = max(hits.items(), key=lambda kv: (kv[1], kv[0]))
    return k / len(g), nid


def already_have(conn, pieces: list[dict]) -> bool:
    """True when at least DUP_SHARE of the pieces long enough to judge are each DUP_PIECE inside one existing note."""
    judged = [c for c in (contained(conn, p["text"]) for p in pieces) if c is not None]
    return bool(judged) and sum(c[0] >= DUP_PIECE for c in judged) / len(judged) >= DUP_SHARE


def file_sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
