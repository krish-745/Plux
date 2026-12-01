"""Verify release membership and an in-place upgrade on the student database."""

import json

import psycopg

from kg import load_pg, release
from prototype.api.config import get_p1_settings


def test_priority_batch_fresh_and_v34_upgrade(client):
    baseline = json.loads((release.OUT / "bank_v34.json").read_text(encoding="utf-8"))
    candidate = json.loads((release.OUT / "bank_v35.json").read_text(encoding="utf-8"))
    new_ids = sorted(candidate["bands"].keys() - baseline["bands"].keys())
    assert len(new_ids) == 120
    latest = json.loads((release.OUT / "bank_v37.json").read_text(encoding="utf-8"))
    final_ids = sorted(latest["bands"].keys() - candidate["bands"].keys())
    assert len(final_ids) == 179

    with psycopg.connect(get_p1_settings().database_url) as conn:
        fresh = conn.execute(
            """SELECT COUNT(*), COUNT(DISTINCT e.dst)
               FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id
               JOIN kg_hints h ON h.question_id = q.id
               JOIN kg_edges e ON e.src = q.id AND e.type = 'tests'
               WHERE q.id = ANY(%s) AND q.bank_version = 37
                 AND q.trust = 'machine-checked' AND q.needs_figure = false""",
            (new_ids,),
        ).fetchone()
        assert fresh == (120, 20)
        assert conn.execute(
            """SELECT count(*), count(DISTINCT e.dst)
               FROM kg_questions q JOIN kg_edges e ON e.src = q.id AND e.type = 'tests'
               WHERE q.id = ANY(%s) AND q.bank_version = 37 AND q.trust = 'machine-checked'""",
            (final_ids,),
        ).fetchone() == (179, 50)

        old_id = next(iter(baseline["bands"]))
        conn.execute("UPDATE kg_answers SET solution = 'Existing edit' WHERE question_id = %s", (old_id,))
        conn.execute("DELETE FROM kg_nodes WHERE id = ANY(%s)", (new_ids + final_ids,))
        conn.execute("UPDATE kg_questions SET bank_version = 34 WHERE bank_version = 37")
        conn.execute("DELETE FROM bank_releases WHERE version >= 35")
        load_pg.record_bank_release(conn, 34, baseline)

        assert load_pg.load_priority_bank_batch(conn) == 120
        assert load_pg.load_priority_bank_batch(conn) == 0
        assert conn.execute(
            "SELECT count(*) FROM kg_questions WHERE id = ANY(%s) AND bank_version = 35 AND trust = 'machine-checked'",
            (new_ids,),
        ).fetchone() == (120,)
        assert conn.execute(
            "SELECT bank_version FROM kg_questions WHERE id = %s", (old_id,),
        ).fetchone() == (35,)
        assert conn.execute(
            "SELECT solution FROM kg_answers WHERE question_id = %s", (old_id,),
        ).fetchone() == ("Existing edit",)
        # A fresh CS seed can coexist with older release membership on another graph.
        conn.execute("UPDATE kg_questions SET bank_version = 34 WHERE id = %s", (old_id,))
        assert load_pg.load_priority_bank_batch(conn) == 0
        assert conn.execute(
            "SELECT bank_version FROM kg_questions WHERE id = %s", (old_id,),
        ).fetchone() == (35,)
        load_pg.apply_pyq_review(conn)
        assert conn.execute(
            "SELECT count(*) FROM kg_questions WHERE id = ANY(%s) AND bank_version = 36",
            (new_ids,),
        ).fetchone() == (120,)
        assert load_pg.load_priority_bank_batch(conn, version=37) == 179
        assert load_pg.load_priority_bank_batch(conn, version=37) == 0
        assert conn.execute(
            "SELECT count(*) FROM kg_questions WHERE id = ANY(%s) AND bank_version = 37 AND trust = 'machine-checked'",
            (new_ids + final_ids,),
        ).fetchone() == (299,)
        conn.rollback()
