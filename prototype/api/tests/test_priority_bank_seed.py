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
    v37 = json.loads((release.OUT / "bank_v37.json").read_text(encoding="utf-8"))
    final_ids = sorted(v37["bands"].keys() - candidate["bands"].keys())
    assert len(final_ids) == 179
    active_version, _ = release.latest()

    with psycopg.connect(get_p1_settings().database_url) as conn:
        fresh = conn.execute(
            """SELECT COUNT(*), COUNT(DISTINCT e.dst)
               FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id
               JOIN kg_hints h ON h.question_id = q.id
               JOIN kg_edges e ON e.src = q.id AND e.type = 'tests'
               WHERE q.id = ANY(%s) AND q.bank_version = %s
                 AND q.trust = 'machine-checked' AND q.needs_figure = false""",
            (new_ids, active_version),
        ).fetchone()
        assert fresh == (120, 20)
        assert conn.execute(
            """SELECT count(*), count(DISTINCT e.dst)
               FROM kg_questions q JOIN kg_edges e ON e.src = q.id AND e.type = 'tests'
               WHERE q.id = ANY(%s) AND q.bank_version = %s AND q.trust = 'machine-checked'""",
            (final_ids, active_version),
        ).fetchone() == (179, 50)

        old_id = next(iter(baseline["bands"]))
        conn.execute("UPDATE kg_answers SET solution = 'Existing edit' WHERE question_id = %s", (old_id,))
        conn.execute("DELETE FROM kg_nodes WHERE id = ANY(%s)", (new_ids + final_ids,))
        conn.execute("UPDATE kg_questions SET bank_version = 34 WHERE bank_version = %s", (active_version,))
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


def test_pyq_only_v35_upgrade_preserves_the_legacy_receipt_and_admin_edits(client):
    baseline = json.loads((release.OUT / "bank_v34.json").read_text(encoding="utf-8"))
    latest = json.loads((release.OUT / "bank_v37.json").read_text(encoding="utf-8"))
    priority_ids = sorted(latest["bands"].keys() - baseline["bands"].keys())
    normalizations = json.loads((release.HERE / "gates" / "pyq_key_normalizations.json").read_text(encoding="utf-8"))
    (known_key, known), (edited_key, _) = list(normalizations.items())[:2]

    with psycopg.connect(get_p1_settings().database_url) as conn:
        conn.execute("DELETE FROM kg_nodes WHERE id = ANY(%s)", (priority_ids,))
        conn.execute("UPDATE kg_questions SET bank_version = 35, trust = 'proposed' WHERE id = ANY(%s)",
                     (list(normalizations),))
        conn.execute("UPDATE kg_questions SET bank_version = 35 WHERE bank_version = %s", (release.latest()[0],))
        conn.execute("UPDATE kg_answers SET answer = %s WHERE question_id = %s", (known["previous"], known_key))
        conn.execute("UPDATE kg_answers SET answer = '99' WHERE question_id = %s", (edited_key,))
        conn.execute("DELETE FROM bank_releases WHERE version >= 35")
        load_pg.record_bank_release(conn, 34, baseline)
        load_pg.record_bank_release(conn, 35, {"bank_sha": "unknown"})
        assert load_pg.load_priority_bank_batch(conn) == 0
        assert load_pg.apply_pyq_review(conn) == 0

        legacy_sha = "5c9f7941b931e3acd8851b9242f3b2d3a1012352ad148c1ea7f6363c96f432dc"
        load_pg.record_bank_release(conn, 35, {"bank_sha": legacy_sha})
        assert load_pg.load_priority_bank_batch(conn) == 0
        assert load_pg.apply_pyq_review(conn) == 120
        assert load_pg.load_priority_bank_batch(conn, version=37) == 179
        assert load_pg.apply_pyq_review(conn) == 0
        assert load_pg.load_priority_bank_batch(conn, version=37) == 0
        assert dict(conn.execute("SELECT version, sha FROM bank_releases WHERE version IN (35, 37)")) == {
            35: legacy_sha,
            37: latest["bank_sha"],
        }
        assert dict(conn.execute(
            "SELECT question_id, answer FROM kg_answers WHERE question_id = ANY(%s)", ([known_key, edited_key],)
        )) == {known_key: known["normalized"], edited_key: "99"}
        assert conn.execute(
            """SELECT count(*) FROM kg_questions
               WHERE id = ANY(%s) AND bank_version = 37 AND trust = 'machine-checked'""",
            (priority_ids,),
        ).fetchone() == (299,)
        conn.rollback()



def test_v38_packaged_paper_repairs_reach_student_grading(client):
    from prototype.api import kg_read
    from prototype.api.grading import grade

    deque = "q_csx03_quiz2026_3fbfab_i_6"
    item = kg_read.item_public(deque)
    assert item["options"] == ["Insert at front", "Insert at rear", "Delete from front", "Delete from rear"]
    assert "**Insert at front**" not in item["text"]
    assert grade(kg_read.key_for(deque)[0], 0) is True

    subnet = "q_csx20_other_3eb3fa_8"
    assert grade(kg_read.key_for(subnet)[0], 3) is True
    assert grade(kg_read.key_for(subnet)[0], 1) is False

    postfix = "q_csx03_quiz2026_3fbfab_ii_2"
    assert "Use integer division" in kg_read.item_public(postfix)["text"]
    assert grade(kg_read.key_for(postfix)[0], "24") is True
    assert grade(kg_read.key_for(postfix)[0], "24.33") is False

    program = "q_csx02_ese2024_cf66a9_39"
    assert kg_read.item_public(program)["format"] == "short"
    assert not kg_read.item_public(program)["gradable"]
    assert kg_read.item_reveal(program)["answer"] == "125,65"


def test_startup_removes_previously_packaged_held_questions(client):
    from unittest.mock import patch

    from kg import package_generated
    from prototype.api import db

    held = sorted(load_pg.held_generated_ids())
    with patch.object(package_generated.load_pg, "held_generated_ids", set):
        pending = package_generated.pending_rows(["priority_remaining"])
    sections = [(table, cols.split(", "), json.dumps(rows), len(rows))
                for table, _, cols in load_pg.SEED_TABLES
                if (rows := pending.get(load_pg.SEED / "cs" / f"{table}.json"))]
    with psycopg.connect(get_p1_settings().database_url, autocommit=True) as conn:
        with conn.transaction():
            load_pg._load_block(conn, sections)
        try:
            assert conn.execute("SELECT count(*) FROM kg_questions WHERE id = ANY(%s)", (held,)).fetchone() == (len(held),)
            db.ensure_ready()
            db.ensure_ready()
            assert conn.execute("SELECT count(*) FROM kg_nodes WHERE id = ANY(%s)", (held,)).fetchone() == (0,)
        finally:
            load_pg.remove_held_generated_items(conn)
