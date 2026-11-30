"""Run uploads: submit() stores a file as a queued kg_uploads row; process() takes it through every step and leaves a
status and a message for the uploader; delete() undoes one. No person reviews anything: every outcome is decided here.

Order, cheapest reject first: the same file again -> read -> clean -> cut -> embed pieces -> off-topic? -> already in the
graph? -> course vote and short list -> model tags (checked) -> decide -> save -> embed the new notes.

Usage (DATABASE_URL and the LLM_* / EMBEDDING_* env vars set):
  python -m kb.ingest.worker add <file>...   submit and process each file, print the outcome
  python -m kb.ingest.worker run             process queued uploads (and provider-failure retries) until none is left
  python -m kb.ingest.worker delete <id>     undo an upload
"""
from __future__ import annotations

import json
import logging
import sys
import time
from collections import Counter

import numpy as np

from kb.ingest import locate, model, read, tag, text, write

log = logging.getLogger("kb.ingest")
MAX_ATTEMPTS = 5
MESSAGES = {
    "same_file": "This file is already in the knowledge base.",
    "already_have": "This is already in the knowledge base.",
    "off_topic": "We can't support this material: it doesn't match any subject we teach.",
    "no_content": "We can't support this material: no teaching content was found in it.",
    "no_text": "We can't support this material: no text could be read from it.",
    "no_match": "We can't support this material: it doesn't match any skill we teach.",
    "failed": "We couldn't process this file. Please try again.",
    "retrying": "The AI service is busy or down. We will try again shortly.",
}


class ProviderDown(RuntimeError):
    """The model provider failed after retries: try the upload again later, never reject it."""


def _is_provider_error(e: Exception) -> bool:
    name = type(e).__name__
    return any(k in name for k in ("RateLimit", "Timeout", "APIConnection", "ServiceUnavailable", "InternalServer",
                                   "BadGateway", "APIError"))


def submit(conn, filename: str, data: bytes) -> str:
    row = conn.execute("INSERT INTO kg_uploads (filename, sha256, data) VALUES (%s, %s, %s) RETURNING id",
                       (filename, locate.file_sha(data), data)).fetchone()
    conn.commit()
    return str(row[0])


def _status(conn, uid, status, **cols):
    sets = ", ".join(f"{k} = %s" for k in cols)
    conn.execute(f"UPDATE kg_uploads SET status = %s, updated_at = now(){', ' + sets if sets else ''} WHERE id = %s",
                 (status, *[json.dumps(v) if k == "report" else v for k, v in cols.items()], uid))
    conn.commit()


def embed_pieces(conn, pieces: list[dict]) -> np.ndarray | None:
    """Unit vectors for the pieces (cached), or None when no embedding model is set."""
    from kb import vectors
    mk = vectors.model_key()
    if not mk:
        return None
    emb = vectors.litellm_embed()
    texts = [locate.piece_text(p) for p in pieces]
    out = []
    for i in range(0, len(texts), 64):
        part = texts[i:i + 64]
        out += model.cached(conn, "embed", mk, [vectors.sha(t) for t in part], lambda: emb(part))
    m = np.array(out, dtype=np.float32)
    return m / np.linalg.norm(m, axis=1, keepdims=True)


def word_near(conn, pieces: list[dict]) -> list:
    """Fallback when there are no vectors: each piece's skills by word match (retrieve.find_nodes)."""
    from kb import db, retrieve
    db.use(conn)
    out = []
    for p in pieces:
        hits = retrieve.find_nodes(list(retrieve.GRAPHS), " ".join(locate.piece_text(p).split()[:60]), 40, qv=None)
        ids = [h["id"] for h in hits if h["level"] == 3][:locate.NEAR]
        out.append((ids, [1.0] * len(ids)))
    return out


def process(conn, uid: str) -> dict:
    """Take one upload through every step. Returns {status, message, report}."""
    row = conn.execute("SELECT filename, sha256, data, attempts FROM kg_uploads WHERE id = %s", (uid,)).fetchone()
    filename, sha, data, attempts = row[0], row[1], bytes(row[2]), row[3]
    conn.execute("UPDATE kg_uploads SET attempts = attempts + 1 WHERE id = %s", (uid,))
    report = {"steps": {}}
    t0 = time.time()

    def finish(status, message, **extra):
        report["secs"] = round(time.time() - t0, 1)
        _status(conn, uid, status, message=message, report=report, **extra)
        log.info("upload %s: %s (%s)", uid, status, message)
        return {"status": status, "message": message, "report": report}

    try:
        # the same bytes already saved, from the seed or an earlier upload that was kept
        if conn.execute("""SELECT 1 FROM documents d WHERE d.sha256 = %s AND (d.bucket <> 'admin_upload'
                           OR EXISTS (SELECT 1 FROM kg_notes n WHERE n.document_id = d.id))""", (sha,)).fetchone():
            return finish("rejected", MESSAGES["same_file"], data=None)

        _status(conn, uid, "reading")
        md, n_pages, rstats = read.read(conn, data, filename)
        pieces = text.split_notes(text.pages_of(text.clean(md)))
        for p in pieces:
            p["words"] = len(p["text"].split())
        report["steps"]["read"] = {**rstats, "pages": n_pages, "pieces": len(pieces)}
        if not pieces:
            return finish("rejected", MESSAGES["no_text"])

        _status(conn, uid, "matching")
        from kb import vectors
        mk = vectors.model_key()
        index = locate.skill_index(conn, mk) if mk else None
        vecs = embed_pieces(conn, pieces) if index else None
        near = locate.nearest(index, vecs) if index else word_near(conn, pieces)
        best = max((s[0] for _, s in near if s), default=0.0)
        report["steps"]["match"] = {"best_similarity": round(best, 3), "by": "vectors" if index else "words"}
        if index and locate.off_topic(near):
            return finish("rejected", MESSAGES["off_topic"])
        if locate.already_have(conn, pieces):
            return finish("rejected", MESSAGES["already_have"])
        if not index:  # word fallback: build a minimal index view for the vote and the list
            index = _word_index(conn, near)
        courses = locate.vote(index, near)
        list_text, leaves = locate.shortlist(index, [c for c, _ in courses], near)
        report["steps"]["match"].update(courses=[[c, round(v, 2)] for c, v in courses], list_size=len(leaves))

        _status(conn, uid, "tagging")
        groups, tstats = tag.tag(conn, sha, pieces, list_text, leaves)
        report["steps"]["tag"] = {**tstats, "groups": len(groups)}
        if not groups:
            return finish("failed", MESSAGES["failed"])

        d = write.decide(conn, groups, pieces, index["graph"])
        report["steps"]["decide"] = d["counts"]
        conn.execute("DELETE FROM kg_upload_missing WHERE upload_id = %s", (uid,))
        for topic, pages in d["missing"]:
            conn.execute("INSERT INTO kg_upload_missing (upload_id, topic, pages) VALUES (%s, %s, %s)"
                         " ON CONFLICT DO NOTHING", (uid, topic, pages))
        conn.commit()
        if d["status"] == "rejected":
            msg = MESSAGES[d["reason"]]
            if d["reason"] == "no_match" and d["missing"]:
                msg += " It covers: " + "; ".join(dict.fromkeys(t for t, _ in d["missing"]))[:400] + "."
            return finish("rejected", msg)

        _status(conn, uid, "saving")
        top = courses[0][0] if courses else None
        doc, ids = write.save(conn, filename, sha, n_pages, top, d["kept"])
        graphs = Counter(n["graph"] for n in d["kept"])
        skills = list(dict.fromkeys(c["skill"] for n in d["kept"] for c in n["covers"]))
        report["steps"]["save"] = {"notes": len(ids), "skills": len(skills), "graphs": dict(graphs)}

        _status(conn, uid, "embedding", document_id=doc, graph=graphs.most_common(1)[0][0])
        try:
            if mk:
                report["steps"]["embed"] = {"embedded": vectors.embed_missing(conn, mk, vectors.litellm_embed())}
        except Exception:  # noqa: BLE001  the notes are saved and word search finds them; a later run embeds them
            log.warning("embedding the new notes failed; retried on the next start", exc_info=True)
            report["steps"]["embed"] = {"failed": True}

        names = [index["name"].get(s, s) for s in skills]
        goals = write.goals_helped(conn, skills)
        c = d["counts"]
        msg = f"Saved {len(ids)} note{'s' * (len(ids) != 1)} on {len(skills)} skill{'s' * (len(skills) != 1)}: " \
              + ", ".join(names[:8]) + ("…" if len(names) > 8 else "") + "."
        if goals:
            msg += " Helps: " + ", ".join(goals) + "."
        if d["status"] == "partial":
            skipped = [f"{c[k]} {label}" for k, label in (("duplicate", "already in the knowledge base"),
                                                           ("no_skill", "matched no skill"), ("junk", "had no teaching content"))
                       if c.get(k)]
            msg += " Skipped: " + "; ".join(skipped) + "."
            if d["missing"]:
                msg += " Topics we have no skill for: " + "; ".join(dict.fromkeys(t for t, _ in d["missing"]))[:300] + "."
        return finish(d["status"], msg)
    except read.Unreadable as e:
        return finish("failed", f"We couldn't read this file: {e}.")
    except Exception as e:  # noqa: BLE001
        conn.rollback()
        if _is_provider_error(e) or isinstance(e, ProviderDown):
            log.warning("upload %s: provider error, will retry", uid, exc_info=True)
            status = "failed_retrying" if attempts + 1 < MAX_ATTEMPTS else "failed"
            return finish(status, MESSAGES["retrying"] if status == "failed_retrying" else MESSAGES["failed"])
        log.exception("upload %s failed", uid)
        report["error"] = f"{type(e).__name__}: {e}"[:500]
        return finish("failed", MESSAGES["failed"])


def _word_index(conn, near):
    """The pieces of skill_index() the vote and the list need, for the skills word match found."""
    ids = sorted({s for ids, _ in near for s in ids})
    idx = {"ids": ids, "courses": {}, "of_course": {}, "topic": {}, "name": dict(conn.execute("SELECT id, name FROM kg_skills")),
           "topic_name": dict(conn.execute("SELECT id, name FROM kg_topics")),
           "graph": dict(conn.execute("SELECT id, graph FROM kg_nodes WHERE kind = 'skill'"))}
    idx["course_name"] = {**idx["topic_name"], **dict(conn.execute("SELECT id, name FROM kg_courses"))}
    for skill, t, c in conn.execute("""SELECT e1.src, e1.dst, e2.dst FROM kg_edges e1
                                       JOIN kg_edges e2 ON e2.src = e1.dst AND e2.type = 'part_of'
                                       JOIN kg_nodes c ON c.id = e2.dst AND c.kind IN ('course', 'area')
                                       WHERE e1.type = 'part_of' AND e1.src = ANY(%s)""", (ids,)):
        idx["courses"].setdefault(skill, set()).add(c)
        idx["topic"].setdefault(skill, t)
    for c in {c for cs in idx["courses"].values() for c in cs}:
        idx["of_course"][c] = [r[0] for r in conn.execute(
            """SELECT e1.src FROM kg_edges e1 JOIN kg_edges e2 ON e2.src = e1.dst AND e2.type = 'part_of' AND e2.dst = %s
               JOIN kg_nodes s ON s.id = e1.src AND s.kind = 'skill' WHERE e1.type = 'part_of' ORDER BY 1""", (c,))]
        for s in idx["of_course"][c]:
            idx["topic"].setdefault(s, None)
    return idx


def run_pending(conn, limit: int = 100) -> int:
    """Process queued uploads and provider-failure retries, oldest first; one worker at a time per row."""
    done = 0
    while done < limit:
        row = conn.execute("""SELECT id FROM kg_uploads WHERE status IN ('queued', 'failed_retrying')
                              AND attempts < %s ORDER BY created_at LIMIT 1 FOR UPDATE SKIP LOCKED""",
                           (MAX_ATTEMPTS,)).fetchone()
        if not row:
            conn.commit()
            break
        _status(conn, row[0], "reading")  # claims it (commits)
        process(conn, str(row[0]))
        done += 1
    return done


def delete(conn, uid: str) -> int:
    """Undo an upload: its notes, links, parts, vectors and document go; then the upload row."""
    row = conn.execute("SELECT document_id FROM kg_uploads WHERE id = %s", (uid,)).fetchone()
    n = write.undo(conn, row[0]) if row and row[0] else 0
    conn.execute("DELETE FROM kg_uploads WHERE id = %s", (uid,))
    conn.commit()
    return n


def main(argv: list[str]) -> int:
    from pathlib import Path

    from kb.db import connect, migrate
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for noisy in ("LiteLLM", "litellm", "httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    conn = connect()
    migrate(conn)
    if argv[:1] == ["add"]:
        for f in argv[1:]:
            p = Path(f)
            uid = submit(conn, p.name, p.read_bytes())
            r = process(conn, uid)
            print(json.dumps({"file": p.name, "id": uid, **r}, indent=1, ensure_ascii=False))
        return 0
    if argv[:1] == ["run"]:
        print(run_pending(conn), "processed")
        return 0
    if argv[:1] == ["delete"] and len(argv) == 2:
        print(delete(conn, argv[1]), "notes deleted")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
