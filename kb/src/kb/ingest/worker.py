"""Run uploads: submit() stores a file as a queued kg_uploads row; process() takes it through every step and leaves a
status and a message for the uploader; delete() undoes one; reprocess() runs a kept upload again. No person reviews
anything: every outcome is decided here.

Order, cheapest reject first: the same file again -> read -> clean -> cut -> embed pieces -> off-topic? -> already in the
graph? -> course vote and short list -> model tags (checked) -> decide -> save -> embed the new notes.

The queue (run_pending): rows that are queued or failed_retrying and due (next_attempt_at), oldest first. A provider
outage backs off 1, 2, 4 and 8 minutes, then fails after MAX_ATTEMPTS. A row in a working stage with no heartbeat for
STALE_MIN minutes (its worker died) is taken again. The same file is never processed twice at once: a session-level
advisory lock on its sha; a second worker defers the row instead of waiting.

Usage (DATABASE_URL and the LLM_* / EMBEDDING_* env vars set):
  python -m kb.ingest.worker add <file>...   submit and process each file, print the outcome
  python -m kb.ingest.worker run             process due uploads until none is left
  python -m kb.ingest.worker delete <id>     undo an upload
  python -m kb.ingest.worker reprocess <id>  undo a kept upload and run it again
"""
from __future__ import annotations

import json
import logging
import sys
import time
import uuid
from collections import Counter

import numpy as np

from kb.ingest import locate, model, read, tag, text, write

log = logging.getLogger("kb.ingest")
MAX_ATTEMPTS = 5
BACKOFF_MIN = (1, 2, 4, 8)  # minutes before the 2nd, 3rd, 4th and 5th attempt after a provider outage
STALE_MIN = 30  # a working stage with no heartbeat this long: the worker died (one model call is bounded at ~17 min)
MAX_BYTES = 100 * 1024 * 1024  # set from the real corpus: at least 1.5x its largest file (live-ingest-test-plan A7)
WORKING = ("reading", "matching", "tagging", "saving", "embedding")
MESSAGES = {
    "same_file": "This file is already in the knowledge base.",
    "already_have": "This is already in the knowledge base.",
    "off_topic": "We can't support this material: it doesn't match any subject we teach.",
    "no_content": "We can't support this material: no teaching content was found in it.",
    "no_text": "We can't support this material: no text could be read from it.",
    "no_match": "We can't support this material: it doesn't match any skill we teach.",
    "failed": "We couldn't process this file. Please try again.",
    "retrying": "The AI service is busy or down. We will try again shortly.",
    "config": "The AI service isn't set up correctly. An admin needs to fix it; your file is fine.",
    "busy": "Queued: the same file is being processed right now.",
    "gone": "This file is no longer stored. Please upload it again.",
}


class TooLarge(ValueError):
    """The file is over MAX_BYTES; it is refused before it is stored."""


class BadEmbedding(ValueError):
    """The embedder returned vectors that can't be used (wrong count, wrong size, all zeros)."""


def _is_provider_error(e: Exception) -> bool:
    status = getattr(e, "status_code", None)
    if status is not None:
        return status in (408, 429) or status >= 500
    name = type(e).__name__
    return any(k in name for k in ("RateLimit", "Timeout", "APIConnection", "ServiceUnavailable", "InternalServer",
                                   "BadGateway", "ConnectError", "ConnectionError"))


def submit(conn, filename: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise TooLarge(f"this file is {len(data) / 2 ** 20:.0f} MB; the limit is {MAX_BYTES // 2 ** 20} MB")
    row = conn.execute("INSERT INTO kg_uploads (filename, sha256, data) VALUES (%s, %s, %s) RETURNING id",
                       (filename, locate.file_sha(data), data)).fetchone()
    conn.commit()
    return str(row[0])


def _status(conn, uid, status, **cols):
    sets = ", ".join(f"{k} = %s" for k in cols)
    conn.execute(f"UPDATE kg_uploads SET status = %s, updated_at = now(){', ' + sets if sets else ''} WHERE id = %s",
                 (status, *[json.dumps(v) if k == "report" else v for k, v in cols.items()], uid))
    conn.commit()


def embed_pieces(conn, pieces: list[dict], dims: int | None = None) -> np.ndarray | None:
    """Unit vectors for the pieces (cached by text), or None when no embedding model is set. Raises BadEmbedding for a
    wrong count, a size other than `dims` (the skill vectors') or an all-zero vector: never NaN scores."""
    from kb import vectors
    mk = vectors.model_key()
    if not mk:
        return None
    emb = model.embedder()
    texts = [locate.piece_text(p) for p in pieces]
    out = []
    for i in range(0, len(texts), 64):
        part = texts[i:i + 64]
        got = model.cached(conn, "embed", mk, [vectors.sha(t) for t in part], lambda: emb(part))
        if len(got) != len(part):
            raise BadEmbedding(f"{len(got)} vectors for {len(part)} pieces")
        out += got
    m = np.array(out, dtype=np.float32)
    if m.ndim != 2 or (dims and m.shape[1] != dims):
        raise BadEmbedding(f"vectors of size {m.shape[-1] if m.ndim == 2 else '?'}, the skills' are {dims}")
    norms = np.linalg.norm(m, axis=1)
    if not (norms > 0).all():
        raise BadEmbedding("an all-zero vector")
    return m / norms[:, None]


def word_near(conn, pieces: list[dict]) -> list:
    """Fallback when there are no skill vectors: each piece's skills by word match (retrieve.find_nodes), with no
    embedding call at all (qv=False)."""
    from kb import db, retrieve
    prev = db._conn
    db.use(conn)
    try:
        out = []
        for p in pieces:
            hits = retrieve.find_nodes(list(retrieve.GRAPHS), " ".join(locate.piece_text(p).split()[:60]), 40, qv=False)
            ids = [h["id"] for h in hits if h["level"] == 3][:locate.NEAR]
            out.append((ids, [1.0] * len(ids)))
        return out
    finally:
        db.use(prev)


def _word_index(conn, near):
    """The pieces of skill_index() the vote and the list need, for the skills word match found: their courses, every
    skill of those courses, each under its real topic."""
    ids = sorted({s for ids, _ in near for s in ids})
    idx = {"ids": ids, "courses": {}, "of_course": {}, "topic": {}, "name": dict(conn.execute("SELECT id, name FROM kg_skills")),
           "topic_name": dict(conn.execute("SELECT id, name FROM kg_topics")),
           "graph": dict(conn.execute("SELECT id, graph FROM kg_nodes WHERE kind = 'skill'"))}
    idx["course_name"] = {**idx["topic_name"], **dict(conn.execute("SELECT id, name FROM kg_courses"))}
    for skill, t, c in conn.execute("""SELECT e1.src, e1.dst, e2.dst FROM kg_edges e1
                                       JOIN kg_edges e2 ON e2.src = e1.dst AND e2.type = 'part_of'
                                       JOIN kg_nodes c ON c.id = e2.dst AND c.kind IN ('course', 'area')
                                       WHERE e1.type = 'part_of' AND e1.src = ANY(%s) ORDER BY 1, 2, 3""", (ids,)):
        idx["courses"].setdefault(skill, set()).add(c)
        idx["topic"].setdefault(skill, t)
    for c in sorted({c for cs in idx["courses"].values() for c in cs}):
        rows = conn.execute("""SELECT e1.src, e1.dst FROM kg_edges e1
                               JOIN kg_edges e2 ON e2.src = e1.dst AND e2.type = 'part_of' AND e2.dst = %s
                               JOIN kg_nodes s ON s.id = e1.src AND s.kind = 'skill' WHERE e1.type = 'part_of'
                               ORDER BY 1, 2""", (c,)).fetchall()
        idx["of_course"][c] = list(dict.fromkeys(r[0] for r in rows))
        for s, t in rows:
            idx["topic"].setdefault(s, t)
    return idx


def _saved_message(conn, document_id, status: str, counts: dict, missing: list) -> str:
    """The uploader's message for a saved upload, built from the rows actually saved."""
    p = write.persisted(conn, document_id)
    names = dict(conn.execute("SELECT id, name FROM kg_skills WHERE id = ANY(%s)", (p["skills"],)))
    shown = [names.get(s, s) for s in p["skills"]]
    n, k = len(p["notes"]), len(p["skills"])
    msg = f"Saved {n} note{'s' * (n != 1)} on {k} skill{'s' * (k != 1)}: " + ", ".join(shown[:8]) \
        + ("…" if k > 8 else "") + "."
    goals = write.goals_helped(conn, p["skills"])
    if goals:
        msg += " Helps: " + ", ".join(goals) + "."
    if status == "partial":
        skipped = [f"{counts[key]} {label}" for key, label in (
            ("duplicate", "already in the knowledge base"), ("no_skill", "matched no skill"),
            ("junk", "had no teaching content"), ("dropped_pieces", "couldn't be processed")) if counts.get(key)]
        msg += " Skipped: " + "; ".join(skipped) + "."
        if missing:
            msg += " Topics we have no skill for: " + "; ".join(t for t, _ in missing)[:300] + "."
    return msg


def _finish_saved(conn, uid, document_id, report, finish) -> dict:
    """After save committed: embed the new notes and report from the saved rows. Never fails, rejects or retries: an
    error here is logged and the upload still ends done or partial with its notes."""
    decided = report.get("decided") or {}
    status = decided.get("status") or "done"
    try:
        from kb import vectors
        mk = vectors.model_key()
        _status(conn, uid, "embedding", report=report)
        if mk:
            try:
                report["steps"]["embed"] = {"embedded": vectors.embed_missing(conn, mk, model.embedder())}
            except Exception:  # noqa: BLE001  the notes are saved and word search finds them; ensure() embeds them later
                conn.rollback()
                log.warning("embedding the new notes failed; vectors.ensure() embeds them later", exc_info=True)
                report["steps"]["embed"] = {"failed": True}
        p = write.persisted(conn, document_id)
        report["steps"]["save"] = {"notes": len(p["notes"]), "skills": len(p["skills"]), "graphs": p["graphs"]}
        msg = _saved_message(conn, document_id, status, decided.get("counts", {}), decided.get("missing", []))
    except Exception:  # noqa: BLE001
        conn.rollback()
        log.exception("upload %s: after saving", uid)
        msg = "Saved. (The summary could not be built.)"
    return finish(status, msg)


def _defer(conn, uid, minutes: float) -> None:
    conn.execute("UPDATE kg_uploads SET status = 'queued', next_attempt_at = now() + make_interval(secs => %s),"
                 " updated_at = now() WHERE id = %s", (minutes * 60, uid))
    conn.commit()


def process(conn, uid: str) -> dict:
    """Take one upload through every step. Returns {status, message, report}."""
    row = conn.execute("SELECT filename, sha256, data, attempts, document_id, report FROM kg_uploads WHERE id = %s",
                       (uid,)).fetchone()
    if not row:
        return {"status": "gone", "message": MESSAGES["gone"], "report": {}}
    filename, sha, data, attempts, own_doc, old_report = row
    # the same file is never processed twice at once; a second worker defers instead of waiting (a hung worker holding
    # the lock must not stall the queue). Taken before attempts is counted, so a deferral costs no attempt.
    if not conn.execute("SELECT pg_try_advisory_lock(hashtext(%s))", (sha,)).fetchone()[0]:
        conn.commit()
        _defer(conn, uid, 1)
        return {"status": "queued", "message": MESSAGES["busy"], "report": {}}
    try:
        return _process_locked(conn, uid, filename, sha, data, attempts, own_doc, old_report)
    finally:
        try:
            conn.rollback()
            conn.execute("SELECT pg_advisory_unlock(hashtext(%s))", (sha,))
            conn.commit()
        except Exception:  # noqa: BLE001  a dead connection drops the lock by itself
            log.warning("could not release the lock for %s", sha, exc_info=True)


def _process_locked(conn, uid, filename, sha, data, attempts, own_doc, old_report) -> dict:
    conn.execute("UPDATE kg_uploads SET attempts = attempts + 1, updated_at = now() WHERE id = %s", (uid,))
    conn.commit()
    report = {"steps": {}}
    t0 = time.time()

    def finish(status, message, **extra):
        report["secs"] = round(time.time() - t0, 1)
        if status == "failed_retrying":  # back off: 1, 2, 4, 8 minutes after the 1st, 2nd, 3rd, 4th attempt
            conn.execute("UPDATE kg_uploads SET next_attempt_at = now() + make_interval(mins => %s) WHERE id = %s",
                         (BACKOFF_MIN[min(attempts, len(BACKOFF_MIN) - 1)], uid))
        _status(conn, uid, status, message=message, report=report, **extra)
        log.info("upload %s: %s (%s)", uid, status, message)
        return {"status": status, "message": message, "report": report}

    def beat():
        conn.execute("UPDATE kg_uploads SET updated_at = now() WHERE id = %s", (uid,))
        conn.commit()

    model.heartbeat = beat
    try:
        # this upload's own save already committed (its worker died after saving): finish from the saved rows
        if own_doc and conn.execute("SELECT 1 FROM kg_notes WHERE document_id = %s LIMIT 1", (own_doc,)).fetchone():
            report.update(old_report or {})
            report.setdefault("steps", {})
            return _finish_saved(conn, uid, own_doc, report, finish)
        # the same bytes already saved, from the seed or by another upload that was kept
        if conn.execute("""SELECT 1 FROM documents d WHERE d.sha256 = %s AND (d.bucket <> 'admin_upload'
                           OR EXISTS (SELECT 1 FROM kg_notes n WHERE n.document_id = d.id))""", (sha,)).fetchone():
            return finish("rejected", MESSAGES["same_file"], data=None)
        if data is None:
            return finish("failed", MESSAGES["gone"])

        _status(conn, uid, "reading")
        md, n_pages, rstats = read.read(conn, bytes(data), filename)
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
        vecs = embed_pieces(conn, pieces, index["mat"].shape[1]) if index else None
        near = locate.nearest(index, vecs) if index else word_near(conn, pieces)
        best = max((s[0] for _, s in near if s), default=0.0)
        report["steps"]["match"] = {"best_similarity": round(best, 3), "by": "vectors" if index else "words"}
        if index and locate.off_topic(near):
            return finish("rejected", MESSAGES["off_topic"])
        if locate.already_have(conn, pieces):
            return finish("rejected", MESSAGES["already_have"])
        if not index:  # word fallback: a minimal index for the vote and the list
            index = _word_index(conn, near)
        courses = locate.vote(index, near)
        list_text, leaves = locate.shortlist(index, [c for c, _ in courses], near)
        report["steps"]["match"].update(courses=[[c, round(v, 2)] for c, v in courses], list_size=len(leaves))

        _status(conn, uid, "tagging")
        groups, tstats = tag.tag(conn, sha, pieces, list_text, leaves)
        report["steps"]["tag"] = {**tstats, "groups": len(groups)}
        d = write.decide(conn, groups, pieces, index["graph"], tstats.get("dropped_pieces", 0))
        report["steps"]["decide"] = d["counts"]
        conn.execute("DELETE FROM kg_upload_missing WHERE upload_id = %s", (uid,))
        for topic, pages in d["missing"]:
            conn.execute("""INSERT INTO kg_upload_missing (upload_id, topic, pages) VALUES (%s, %s, %s)
                            ON CONFLICT (upload_id, topic) DO UPDATE SET pages = (
                              SELECT array_agg(DISTINCT x ORDER BY x) FROM unnest(kg_upload_missing.pages || EXCLUDED.pages) x)""",
                         (uid, topic, pages))
        conn.commit()
        if d["status"] == "failed":
            return finish("failed", MESSAGES["failed"])
        if d["status"] == "rejected":
            msg = MESSAGES[d["reason"]]
            if d["reason"] == "no_match":
                if d["counts"].get("duplicate"):
                    msg += " Some parts are already in the knowledge base."
                if d["missing"]:
                    msg += " It covers: " + "; ".join(t for t, _ in d["missing"])[:400] + "."
            return finish("rejected", msg)

        report["decided"] = {"status": d["status"], "counts": d["counts"], "missing": d["missing"]}
        _status(conn, uid, "saving", report=report)
        top = courses[0][0] if courses else None
        try:
            doc, _ = write.save(conn, uid, sha, n_pages, top, d["kept"])
        except write.UploadGone:
            conn.rollback()
            return {"status": "gone", "message": MESSAGES["gone"], "report": report}
        except Exception as e:  # noqa: BLE001
            conn.rollback()
            if type(e).__name__ == "UniqueViolation":  # the same notes were saved by another upload of this file
                return finish("rejected", MESSAGES["same_file"], data=None)
            raise
        return _finish_saved(conn, uid, doc, report, finish)
    except read.Unreadable as e:
        conn.rollback()
        return finish("failed", f"We couldn't read this file: {e}.")
    except model.ConfigError as e:
        conn.rollback()
        log.error("upload %s: the model isn't set up: %s", uid, e)
        report["error"] = str(e)[:500]
        return finish("failed", MESSAGES["config"])
    except Exception as e:  # noqa: BLE001
        conn.rollback()
        if _is_provider_error(e):
            log.warning("upload %s: provider error, will retry", uid, exc_info=True)
            if attempts + 1 < MAX_ATTEMPTS:
                return finish("failed_retrying", MESSAGES["retrying"])
            return finish("failed", MESSAGES["failed"])
        log.exception("upload %s failed", uid)
        report["error"] = f"{type(e).__name__}: {e}"[:500]
        return finish("failed", MESSAGES["failed"])
    finally:
        model.heartbeat = None


def requeue_stale(conn) -> int:
    """Rows in a working stage with no heartbeat for STALE_MIN minutes (their worker died): queued again, or failed when
    their attempts are used up. Returns how many were touched."""
    n = conn.execute("""UPDATE kg_uploads SET status = CASE WHEN attempts >= %s THEN 'failed' ELSE 'queued' END,
                          message = CASE WHEN attempts >= %s THEN %s ELSE message END,
                          next_attempt_at = now(), updated_at = now()
                        WHERE status = ANY(%s) AND updated_at < now() - make_interval(mins => %s)""",
                     (MAX_ATTEMPTS, MAX_ATTEMPTS, MESSAGES["failed"], list(WORKING), STALE_MIN)).rowcount
    conn.commit()
    return n


def run_pending(conn, limit: int = 100) -> int:
    """Process due uploads, oldest first, one worker per row. Returns how many were taken (a deferral counts)."""
    requeue_stale(conn)
    done = 0
    while done < limit:
        row = conn.execute("""SELECT id FROM kg_uploads WHERE status IN ('queued', 'failed_retrying')
                              AND attempts < %s AND next_attempt_at <= now()
                              ORDER BY created_at, id LIMIT 1 FOR UPDATE SKIP LOCKED""", (MAX_ATTEMPTS,)).fetchone()
        if not row:
            conn.commit()
            break
        _status(conn, row[0], "reading")  # claims it (commits)
        process(conn, str(row[0]))
        done += 1
    return done


def delete(conn, uid: str) -> int | None:
    """Undo an upload: its notes, links, parts, vectors and document go; then the upload row. The row is locked first,
    so a save running at the same time either finishes before (and is undone) or finds the row gone (and saves
    nothing). Returns the notes deleted, or None when there is no such upload."""
    conn.commit()
    with conn.transaction():
        row = conn.execute("SELECT document_id FROM kg_uploads WHERE id = %s FOR UPDATE", (uid,)).fetchone()
        if not row:
            return None
        n = 0
        if row[0]:
            n = conn.execute("""DELETE FROM kg_nodes WHERE origin = 'upload' AND id IN
                                (SELECT id FROM kg_notes WHERE document_id = %s)""", (row[0],)).rowcount
        conn.execute("DELETE FROM kg_uploads WHERE id = %s", (uid,))
        if row[0]:
            write.drop_document(conn, row[0])
    return n


def reprocess(conn, uid: str) -> dict:
    """Run a kept upload again (a new prompt or model): undo its notes, keep the row and its bytes, reset its attempts,
    and process it. Cached model answers make this cheap, and the same answers come back."""
    row = conn.execute("SELECT document_id FROM kg_uploads WHERE id = %s", (uid,)).fetchone()
    if not row:
        return {"status": "gone", "message": MESSAGES["gone"], "report": {}}
    if row[0]:
        write.undo(conn, row[0])
    conn.execute("""UPDATE kg_uploads SET document_id = NULL, graph = NULL, graphs = '{}', attempts = 0, status = 'queued',
                    next_attempt_at = now(), updated_at = now() WHERE id = %s""", (uid,))
    conn.commit()
    return process(conn, uid)


def main(argv: list[str]) -> int:
    from pathlib import Path

    from kb.db import connect, migrate
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for noisy in ("LiteLLM", "litellm", "httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    cmd, args = (argv[0], argv[1:]) if argv else ("", [])
    if cmd == "add" and args:
        missing = [f for f in args if not Path(f).is_file()]
        if missing:
            print(f"no such file: {', '.join(missing)}", file=sys.stderr)
            return 2
        conn = connect()
        migrate(conn)
        for f in args:
            p = Path(f)
            try:
                uid = submit(conn, p.name, p.read_bytes())
            except TooLarge as e:
                print(json.dumps({"file": p.name, "status": "refused", "message": str(e)}))
                continue
            r = process(conn, uid)
            print(json.dumps({"file": p.name, "id": uid, **r}, indent=1, ensure_ascii=False))
        return 0
    if cmd == "run" and not args:
        conn = connect()
        migrate(conn)
        print(run_pending(conn), "processed")
        return 0
    if cmd in ("delete", "reprocess") and len(args) == 1:
        try:
            uuid.UUID(args[0])
        except ValueError:
            print(f"not an upload id: {args[0]}", file=sys.stderr)
            return 2
        conn = connect()
        migrate(conn)
        if cmd == "delete":
            n = delete(conn, args[0])
            if n is None:
                print("not found", file=sys.stderr)
                return 1
            print(n, "notes deleted")
            return 0
        r = reprocess(conn, args[0])
        print(json.dumps(r, indent=1, ensure_ascii=False))
        return 1 if r["status"] == "gone" else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
