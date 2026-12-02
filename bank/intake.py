"""Student-written question intake and admin review."""

import argparse
import json
from pathlib import Path
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kb" / "src"))

from kb import db, retrieve


def _v(row, key, index):
    return row[key] if hasattr(row, "keys") else row[index]


def _others(conn, graph, exclude=None):
    graphs = list(retrieve.visible(graph))
    with conn.cursor() as cur:
        cur.execute(
            """SELECT q.id, coalesce(s.question_text || E'\\n', '') || coalesce(q.question_text, '') AS text
               FROM kg_questions q JOIN kg_nodes n ON n.id = q.id
               LEFT JOIN kg_questions s ON s.id = q.stem_id
               WHERE q.kind = 'question' AND n.graph = ANY(%s)""",
            (graphs,),
        )
        rows = [(_v(r, "id", 0), _v(r, "text", 1) or "") for r in cur.fetchall()]
        cur.execute("SELECT id::text, question_text FROM bank_submissions WHERE status = 'pending' AND graph = ANY(%s) AND id::text <> ALL(%s)",
                    (graphs, exclude or []))
        rows.extend((_v(r, "id", 0), _v(r, "question_text", 1)) for r in cur.fetchall())
    return rows


def _checks(item, consent, others):
    from bank.intake_checks import run_checks
    return run_checks(item, consent, others)


def submit(conn, student_id, graph, item, consent):
    checked = _checks(item, consent, _others(conn, graph))
    result = {"ok": checked["passed"], "id": None, "failed": checked["failed"],
              "results": checked["results"], "warnings": checked["warnings"], "nearest": checked["nearest"]}
    if not checked["passed"]:
        return result
    hits = retrieve.find_nodes(graph, item["question_text"], qv=False)
    skills = list(dict.fromkeys(h["id"] for h in hits if h.get("kind") == "skill"))[:3]
    sid = uuid.uuid4()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO bank_submissions
                   (id, graph, format, question_text, options, answer, solution, tolerance, suggested_skills, checks)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)""",
                (sid, graph, item["format"], item["question_text"], item.get("options"), item["answer"],
                 item.get("solution"), item.get("tolerance"), skills, json.dumps(checked)),
            )
            cur.execute("INSERT INTO bank_submission_authors (submission_id, student_id) VALUES (%s, %s)",
                        (sid, student_id))
    result["id"] = str(sid)
    return result


def pending(conn):
    with conn.cursor() as cur:
        cur.execute("""SELECT id::text, graph, format, question_text, options, answer, solution, tolerance,
                                suggested_skills, status, checks, created_at
                         FROM bank_submissions WHERE status = 'pending' ORDER BY created_at, id""")
        names = [c.name for c in cur.description]
        return [dict(row) if hasattr(row, "keys") else dict(zip(names, row)) for row in cur.fetchall()]


def show(conn, submission_id):
    with conn.cursor() as cur:
        cur.execute("""SELECT id::text, graph, format, question_text, options, answer, solution, tolerance,
                              suggested_skills, status, checks, skill_id, difficulty, question_id, reject_reason,
                              created_at, reviewed_at
                       FROM bank_submissions WHERE id::text = %s""", (str(submission_id),))
        row = cur.fetchone()
        return (dict(row) if hasattr(row, "keys") else dict(zip((c.name for c in cur.description), row))) if row else None


def approve(conn, submission_id, skill_id, difficulty):
    if not 1 <= difficulty <= 10:
        raise ValueError("difficulty must be between 1 and 10")
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute("""SELECT id, graph, format, question_text, options, answer, solution, tolerance
                             FROM bank_submissions WHERE id::text = %s FOR UPDATE""", (str(submission_id),))
            row = cur.fetchone()
            if not row:
                raise ValueError("submission not found")
            sid, graph, fmt, text, options, answer, solution, tolerance = (
                _v(row, key, i) for i, key in enumerate(
                    ("id", "graph", "format", "question_text", "options", "answer", "solution", "tolerance")))
            cur.execute("SELECT kind FROM kg_nodes WHERE id = %s AND graph = ANY(%s)",
                        (skill_id, list(retrieve.visible(graph))))
            skill = cur.fetchone()
            if not skill or _v(skill, "kind", 0) != "skill":
                raise ValueError("skill must be visible in the submission graph")
            cur.execute("SELECT status FROM bank_submissions WHERE id = %s", (sid,))
            if _v(cur.fetchone(), "status", 0) != "pending":
                raise ValueError("submission is not pending")
            item = {"format": fmt, "question_text": text, "options": options, "answer": answer,
                    "solution": solution, "tolerance": tolerance}
            checked = _checks(item, True, _others(conn, graph, [str(sid)]))
            duplicate = checked["results"].get("duplicate", {})
            if not duplicate.get("ok", False):
                raise ValueError("duplicate check failed")
            qid = "s_" + str(sid)
            cur.execute("INSERT INTO kg_nodes (id, kind, graph, origin) VALUES (%s, 'question', %s, 'student')",
                        (qid, graph))
            cur.execute("""INSERT INTO kg_questions (id, kind, source, format, question_text, difficulty, trust)
                             VALUES (%s, 'question', 'student', %s, %s, %s, 'proposed')""",
                        (qid, fmt, text, difficulty))
            cur.execute("INSERT INTO kg_answers (question_id, options, answer, solution) VALUES (%s, %s, %s, %s)",
                        (qid, options, answer, solution))
            cur.execute("INSERT INTO kg_answer_grading (question_id, tolerance, checked_by) VALUES (%s, %s, 'admin')",
                        (qid, tolerance))
            cur.execute("INSERT INTO kg_edges (src, dst, type, w) VALUES (%s, %s, 'tests', 1.0)", (qid, skill_id))
            cur.execute("""UPDATE bank_submissions SET status = 'approved', skill_id = %s, difficulty = %s,
                             question_id = %s, reviewed_at = now() WHERE id = %s""",
                        (skill_id, difficulty, qid, sid))
    return qid


def reject(conn, submission_id, reason):
    if not reason or not reason.strip():
        raise ValueError("reason is required")
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute("UPDATE bank_submissions SET status = 'rejected', reject_reason = %s, reviewed_at = now() "
                        "WHERE id::text = %s AND status = 'pending' RETURNING id", (reason.strip(), str(submission_id)))
            if not cur.fetchone():
                raise ValueError("pending submission not found")


def retire(conn, submission_id):
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute("SELECT status, question_id FROM bank_submissions WHERE id::text = %s FOR UPDATE",
                        (str(submission_id),))
            row = cur.fetchone()
            if not row or _v(row, "status", 0) != "approved":
                raise ValueError("approved submission not found")
            cur.execute("DELETE FROM kg_nodes WHERE id = %s", (_v(row, "question_id", 1),))
            cur.execute("UPDATE bank_submissions SET status = 'retired', reviewed_at = now() WHERE id::text = %s",
                        (str(submission_id),))


def authored_ids(conn, student_id):
    with conn.cursor() as cur:
        cur.execute("""SELECT s.question_id FROM bank_submissions s
                         JOIN bank_submission_authors a ON a.submission_id = s.id
                         WHERE a.student_id = %s AND s.status = 'approved' AND s.question_id IS NOT NULL
                         ORDER BY s.question_id""", (student_id,))
        return [_v(r, "question_id", 0) for r in cur.fetchall()]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Review student-contributed questions")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    p = sub.add_parser("show"); p.add_argument("id")
    p = sub.add_parser("approve"); p.add_argument("id"); p.add_argument("skill_id"); p.add_argument("difficulty", choices=[str(i) for i in range(1, 11)])
    p = sub.add_parser("reject"); p.add_argument("id"); p.add_argument("reason")
    p = sub.add_parser("retire"); p.add_argument("id")
    args = parser.parse_args(argv)
    with db.connect() as conn:
        if args.command == "list":
            value = pending(conn)
        elif args.command == "show":
            value = show(conn, args.id)
        elif args.command == "approve":
            value = {"question_id": approve(conn, args.id, args.skill_id, int(args.difficulty))}
        elif args.command == "reject":
            reject(conn, args.id, args.reason); value = {"ok": True}
        else:
            retire(conn, args.id); value = {"ok": True}
    print(json.dumps(value, default=str, indent=2))


if __name__ == "__main__":
    main()
