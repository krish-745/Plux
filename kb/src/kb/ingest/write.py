"""Steps 8 and 9: decide what to keep, then save it in one transaction; and undo.

Saved rows are the ones kg/load_pg.py writes for seed notes (documents, kg_nodes, kg_notes, covers edges, kg_note_parts),
with kg_nodes.origin = 'upload' and documents.bucket = 'admin_upload', so retrieval reads them unchanged.

Which graph a note goes into (migration 010 refuses edges between graphs that don't mix):
- all its skills in common: common;
- otherwise the graph of its strongest non-common skill; links to common skills stay for cs, me and econ;
- links into any other graph are dropped (counted in the report).
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter

from kb.ingest.locate import DUP_PIECE, contained

SHARES_COMMON = {"cs", "me", "econ", "common"}


def slug(s: str) -> str:
    """pipeline/link.py's slug, so an uploaded note's id has the offline shape n_<course>_<file sha6>_<text sha8>."""
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_") or "x"


def note_id(course: str, file_sha: str, text: str) -> str:
    return f"n_{slug(course)}_{file_sha[:6]}_{hashlib.sha256(text.encode('utf-8')).hexdigest()[:8]}"


def home_graph(covers: list[dict], graph_of: dict) -> tuple[str | None, list[dict], int]:
    """(graph, the covers that may link from it, how many were dropped)."""
    if not covers:
        return None, [], 0
    outside = [c for c in covers if graph_of.get(c["skill"]) != "common"]
    home = graph_of.get(max(outside, key=lambda c: c["w"])["skill"]) if outside else "common"
    ok = [c for c in covers if graph_of.get(c["skill"]) == home
          or (graph_of.get(c["skill"]) == "common" and home in SHARES_COMMON)]
    return home, ok, len(covers) - len(ok)


def decide(conn, groups: list[dict], pieces: list[dict], graph_of: dict, dropped_pieces: int = 0) -> dict:
    """Step 8. Returns {status, reason, kept: [note dicts], counts, missing: [(topic, pages)]}.
    - status done, partial, rejected or failed; reason for rejected or failed;
    - pieces of a batch the model failed on twice (dropped_pieces) were never judged: they make an upload at most
      partial, and when nothing else is usable the upload failed (we can't say "no teaching content" about pages nobody
      read);
    - rejected as already_have only when every content group is a duplicate; a mix of duplicates and unmatched groups is
      no_match (the message mentions the duplicates)."""
    by_pid = {p["pid"]: p for p in pieces}
    kept, counts, missing = [], Counter(), {}
    for g in groups:
        ps = [by_pid[p] for p in g.get("pids", []) if p in by_pid]
        pages = sorted({n for p in ps for n in p["pages"]})
        if g.get("missing"):
            topic = str(g["missing"])[:200]
            missing[topic] = sorted(set(missing.get(topic, [])) | set(pages))
        if g.get("junk"):
            counts["junk"] += 1
            continue
        counts["content"] += 1
        if not g.get("covers"):
            counts["no_skill"] += 1
            continue
        home, covers, dropped = home_graph(g["covers"], graph_of)
        counts["links_dropped_cross_graph"] += dropped
        if not covers:
            counts["no_skill"] += 1
            continue
        text = "\n\n".join(p["text"] for p in ps)
        c = contained(conn, text)
        if c and c[0] >= DUP_PIECE:
            counts["duplicate"] += 1
            continue
        kept.append({"title": str(g.get("title") or ps[0]["title"])[:200], "text": text, "pages": pages, "graph": home,
                     "covers": covers, "parts": [(p["pages"], p["text"]) for p in ps] if len(ps) > 1 else []})
    if dropped_pieces:
        counts["dropped_pieces"] = dropped_pieces
    if not kept and dropped_pieces:
        status, reason = "failed", "failed"
    elif not counts["content"]:
        status, reason = "rejected", "no_content"
    elif not kept and counts["duplicate"] == counts["content"]:
        status, reason = "rejected", "already_have"
    elif not kept:
        status, reason = "rejected", "no_match"
    else:
        status = "done" if len(kept) == counts["content"] and not dropped_pieces else "partial"
        reason = None
    return {"status": status, "reason": reason, "kept": kept, "counts": dict(counts), "missing": list(missing.items())}


class UploadGone(RuntimeError):
    """The upload row was deleted while it was being processed: nothing is saved."""


def save(conn, upload_id: str, file_sha: str, page_count: int, course: str | None, kept: list[dict]) -> tuple[str, list[str]]:
    """Step 9, one transaction: all rows or none (a refused edge rolls everything back). The upload row is locked first
    and its document_id and graphs are set in the same transaction, so a crash can't leave notes without an owner, and a
    delete that got there first leaves nothing saved (UploadGone). documents.title never holds the file name (it can name
    a person); the admin sees the name in kg_uploads.filename. Returns (document id, note ids)."""
    code = None
    if course:
        row = conn.execute("SELECT course_code FROM kg_courses WHERE id = %s", (course,)).fetchone()
        code = row[0] if row else None
    ids = []
    conn.commit()  # end the implicit transaction, so the block below is a real one (not a savepoint) and commits
    with conn.transaction():
        if not conn.execute("SELECT 1 FROM kg_uploads WHERE id = %s FOR UPDATE", (upload_id,)).fetchone():
            raise UploadGone(upload_id)
        doc = conn.execute("""INSERT INTO documents (sha256, title, doc_type, bucket, course_code, page_count)
                              VALUES (%s, %s, 'notes', 'admin_upload', %s, %s)
                              ON CONFLICT (sha256) DO UPDATE SET page_count = EXCLUDED.page_count RETURNING id""",
                           (file_sha, f"upload {file_sha[:8]}", code, page_count)).fetchone()[0]
        for n in kept:
            nid = note_id(course or n["graph"], file_sha, n["text"])
            if nid in ids:
                continue  # two groups with the same text: one note
            ids.append(nid)
            conn.execute("INSERT INTO kg_nodes (id, kind, origin, graph) VALUES (%s, 'note', 'upload', %s)", (nid, n["graph"]))
            conn.execute("INSERT INTO kg_notes (id, name, document_id, pages, note_text) VALUES (%s, %s, %s, %s, %s)",
                         (nid, n["title"], doc, n["pages"], n["text"]))
            for c in n["covers"]:
                conn.execute("INSERT INTO kg_edges (src, dst, type, w) VALUES (%s, %s, 'covers', %s)",
                             (nid, c["skill"], c["w"]))
            for k, (pages, text) in enumerate(n["parts"]):
                conn.execute("INSERT INTO kg_note_parts (note_id, ord, pages, part_text) VALUES (%s, %s, %s, %s)",
                             (nid, k, pages, text))
        g = Counter(n["graph"] for n in kept)
        conn.execute("UPDATE kg_uploads SET document_id = %s, graph = %s, graphs = %s, updated_at = now() WHERE id = %s",
                     (doc, g.most_common(1)[0][0] if g else None, sorted(g), upload_id))
    return str(doc), ids


def persisted(conn, document_id) -> dict:
    """What is saved for a document, from the rows themselves: {notes, skills (in order of first note), graphs}."""
    notes = [r[0] for r in conn.execute("SELECT id FROM kg_notes WHERE document_id = %s ORDER BY pages, id", (document_id,))]
    skills = list(dict.fromkeys(r[0] for r in conn.execute(
        """SELECT e.dst FROM kg_edges e JOIN kg_notes n ON n.id = e.src WHERE n.document_id = %s AND e.type = 'covers'
           ORDER BY n.pages, n.id, e.w DESC, e.dst""", (document_id,))))
    graphs = Counter(r[0] for r in conn.execute(
        "SELECT k.graph FROM kg_nodes k JOIN kg_notes n ON n.id = k.id WHERE n.document_id = %s", (document_id,)))
    return {"notes": notes, "skills": skills, "graphs": dict(graphs)}


def drop_document(conn, document_id) -> bool:
    """Delete an upload's document when nothing references it any more (notes, question sources, resources). The
    question and resource references have no ON DELETE, so deleting a cited document would abort the transaction.
    Returns True when it was deleted."""
    return bool(conn.execute("""DELETE FROM documents d WHERE d.id = %s AND d.bucket = 'admin_upload'
                                AND NOT EXISTS (SELECT 1 FROM kg_notes WHERE document_id = d.id)
                                AND NOT EXISTS (SELECT 1 FROM kg_question_sources WHERE document_id = d.id)
                                AND NOT EXISTS (SELECT 1 FROM kg_resources WHERE document_id = d.id)""",
                             (document_id,)).rowcount)


def undo(conn, document_id) -> int:
    """Delete an upload's notes (their edges, parts and vectors go by cascade) and its document when nothing else uses
    it. Returns the number of notes deleted."""
    conn.commit()
    with conn.transaction():
        n = conn.execute("""DELETE FROM kg_nodes WHERE origin = 'upload' AND id IN
                            (SELECT id FROM kg_notes WHERE document_id = %s)""", (document_id,)).rowcount
        drop_document(conn, document_id)
    return n


def goals_helped(conn, skills: list[str]) -> list[str]:
    return [r[0] for r in conn.execute("""SELECT DISTINCT g.name FROM kg_edges e JOIN kg_goals g ON g.id = e.src
                                          WHERE e.type = 'needs' AND e.dst = ANY(%s) ORDER BY 1""", (skills,))]
