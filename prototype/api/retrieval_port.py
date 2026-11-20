"""The one place the conversation layer asks for note passages.

Retrieval is tech-1's kb copy (`kb/src/kb/retrieve.py`, merged on 2.5 at d0ea172): the three-level search picks the
skills, word match and vector match are fused by RRF inside that scope, and each note is cited by the page of its
best-matching part. This module only adapts its rows to the shape the callers (context assembler, side questions,
the Professor's search tool) rely on: {id, text, note_id, graph, pages, rank, sources: [Source]}.

kb always returns its nearest notes, and the Professor must not cite unrelated ones, so this module adds a floor:
- with vectors loaded, a passage is kept only when its cosine to the question clears its kind's floor
  (NOTE_COS_FLOOR, LINK_COS_FLOOR, below). The question vector is kb's own cached one, so the check makes no call;
- notes come before links (a note has the text to answer from and a page to cite); a link's text is its summary;
- without vectors (no EMBEDDING_MODEL), rag's off-topic rule: some question word is in no note and no word is
  specific to a few notes.
Any kb error falls back to `rag.passages`; `RETRIEVAL=rag` forces it (for evals).

`prefer` puts named notes first: on a practice page, the notes the open question was made from (`item_notes`, its
`derived_from` edges). kb ranks by the words alone, so without this a student in ME asking about a MAX01 question got
MEX26's matrix notes and never the question's own pages. A preferred note must still clear the note floor.

Measured 2026-11-20 on kb/src/kb/eval/retrieval_gold_extra.jsonl (38 draft rows, each row's own graph, top 3): kb 27
right (the same as kb's own top 3, so the floor and the ordering cost nothing), rag 9; 10 off-topic questions got
passages 1 time with kb and the floor, 10 times with kb alone, 4 times with rag.

`qvec` is accepted for the memory v2 contract but unused: kb embeds the question itself (one more small LiteLLM call
when memory already embedded the message; reusing ours needs a `qv` argument on kb's passages, tech-1's call).
Never edit kb, rag, retrieve, sources or kg_read here: refresh them from the 2.5 branch.
"""

from __future__ import annotations

import logging
import os
from typing import Any

log = logging.getLogger(__name__)
# per kind: a long note scores lower against a short question than a one-line link does. Uncalibrated, set from 12
# hand-made course questions and 8 off-topic ones (2026-11-20, large@256): top note 0.35-0.71 on topic, at most 0.31
# off; top link 0.50-0.73 where links fit, up to 0.45 off (one outlier, "who won the cricket world cup", 0.58)
NOTE_COS_FLOOR = float(os.environ.get("NOTE_COS_FLOOR", "0.33"))
LINK_COS_FLOOR = float(os.environ.get("LINK_COS_FLOOR", "0.48"))


def _cosines(ids: list[str], text: str) -> dict[str, float] | None:
    """Cosine of each passage to the question, or None when there are no vectors (word match only)."""
    from prototype.api import db, retrieve

    qv = retrieve._kb.question_vector(text or "")  # lru-cached in kb.vectors: the call kb.passages already made
    if qv is None or not ids:
        return None
    model, vec = qv
    with db.cursor() as cur:
        cur.execute("SELECT item_id, 1 - (embedding <=> %s::halfvec) AS cos FROM kg_vectors "
                    "WHERE model = %s AND item_id = ANY(%s)", (vec, model, ids))
        return {r["item_id"]: float(r["cos"]) for r in cur.fetchall()}


def _off_topic(graphs: list[str], text: str) -> bool:
    """rag.passages' early refusal: some question word is in no note, and no word is specific to a few notes."""
    from prototype.api import rag, retrieve

    ts = rag.terms(text)
    if not ts:
        return True
    vis = tuple(sorted({v for g in graphs for v in retrieve.visible(g)}))
    specific, absent = [], []
    for w in ts:
        d = rag._df(w, vis)
        if d is None:
            continue
        if d[0] == 0:
            absent.append(w)
        elif d[0] / max(d[1], 1) < rag.SPECIFIC_SHARE:
            specific.append(w)
    return bool(absent) and not specific


def _part_text(note_id: str, pages: list[int]) -> str | None:
    """The text of the note part that kb cited (same pages), so the passage is the piece that answers."""
    from prototype.api import db

    if not pages:
        return None
    with db.cursor() as cur:
        cur.execute("SELECT part_text FROM kg_note_parts WHERE note_id = %s AND pages = %s::int[] ORDER BY ord LIMIT 1",
                    (note_id, pages))
        r = cur.fetchone()
    return r["part_text"] if r else None


def _summaries(ids: list[str]) -> dict[str, str]:
    from prototype.api import db

    if not ids:
        return {}
    with db.cursor() as cur:
        cur.execute("SELECT id, summary FROM kg_resources WHERE id = ANY(%s) AND summary IS NOT NULL", (ids,))
        return {r["id"]: r["summary"] for r in cur.fetchall()}


def item_notes(item_id: str | None) -> list[str]:
    """The notes a practice question was made from (its and its stem's `derived_from` edges); [] for a PYQ."""
    from prototype.api import db, kg_read

    if not item_id:
        return []
    qid = kg_read.question_id(item_id)
    with db.cursor() as cur:
        cur.execute("SELECT DISTINCT e.dst FROM kg_edges e JOIN kg_notes n ON n.id = e.dst WHERE e.type = 'derived_from' "
                    "AND e.src IN (SELECT %s UNION SELECT stem_id FROM kg_questions WHERE id = %s AND stem_id IS NOT NULL) "
                    "ORDER BY e.dst", (qid, qid))
        return [r["dst"] for r in cur.fetchall()]


def _note_rows(ids: list[str], graphs: list[str]) -> list[dict]:
    """kb-shaped rows for named notes the student can see (graph visible), in the order given."""
    from prototype.api import db, retrieve, sources

    if not ids:
        return []
    vis = {v for g in graphs for v in retrieve.visible(g)}
    with db.cursor() as cur:
        cur.execute("SELECT n.id, n.name, n.pages, n.note_text, k.graph FROM kg_notes n JOIN kg_nodes k ON k.id = n.id "
                    "WHERE n.id = ANY(%s)", (ids,))
        found = {r["id"]: r for r in cur.fetchall()}
    srcs = sources.sources_of([i for i in ids if i in found])
    return [{"id": i, "kind": "note", "graph": found[i]["graph"], "name": found[i]["name"],
             "text": found[i]["note_text"] or "", "pages": list(found[i]["pages"] or []), "rank": 1.0,
             "sources": [srcs[i]] if i in srcs else []}
            for i in ids if i in found and found[i]["graph"] in vis]


def _kb_passages(graphs: list[str], text: str, k: int, budget_tokens: int | None,
                 prefer: list[str] | None = None) -> list[dict]:
    from prototype.api import rag, retrieve

    rows = retrieve._kb.passages(graphs, text, k=max(10, 3 * k))  # the floor and notes-first pick k of these
    pref = _note_rows([i for i in (prefer or []) if i not in {r["id"] for r in rows}], graphs)
    cos = _cosines([r["id"] for r in rows + pref], text)
    if cos is None:
        if _off_topic(graphs, text):
            return []
    else:
        rows = [r for r in rows
                if cos.get(r["id"], 0.0) >= (NOTE_COS_FLOOR if r["kind"] == "note" else LINK_COS_FLOOR)]
        pref = [r for r in pref if cos.get(r["id"], 0.0) >= NOTE_COS_FLOOR]
    # the open question's own notes first, then the course's notes (they hold the text an answer is built from, and
    # a page to cite); links after, kb's order kept within each
    first = set(prefer or [])
    rows = pref + sorted(rows, key=lambda r: (r["id"] not in first, r["kind"] != "note"))
    rows = rows[:k]
    summaries = _summaries([r["id"] for r in rows if r["kind"] != "note"])
    budget = budget_tokens or rag.passage_budget_tokens()
    out, used = [], 0
    for r in rows:
        if r["kind"] == "note":
            body = _part_text(r["id"], r.get("pages") or []) or r.get("text") or ""
        else:
            body = ". ".join(x for x in (r.get("name"), summaries.get(r["id"])) if x)
        cost = rag._tokens(body)
        if out and used + cost > budget:
            break
        out.append({"id": r["id"], "text": body if cost <= budget else body[: budget * 4], "note_id": r["id"],
                    "graph": r["graph"], "pages": [int(p) for p in (r.get("pages") or [])], "rank": float(r["rank"]),
                    "sources": r.get("sources") or []})
        used += cost
    return out


def passages(student: Any, text: str, k: int = 5, budget_tokens: int | None = None,
             qvec: list[float] | None = None, prefer: list[str] | None = None) -> list[dict]:
    from prototype.api import rag, retrieve

    graphs = retrieve.graphs_for(student)
    if os.environ.get("RETRIEVAL", "kb").strip().lower() != "rag":
        try:
            return _kb_passages(graphs, text, k, budget_tokens, prefer)
        except Exception:  # noqa: BLE001  a kb error must not break a turn: the old word-match path answers
            log.warning("kb passages failed; falling back to rag", exc_info=True)
    return rag.passages(graphs, text, k, budget_tokens)
