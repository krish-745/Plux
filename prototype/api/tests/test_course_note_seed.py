import psycopg

from kg import course_notes, load_pg
from prototype.api import retrieve, sources
from prototype.api.config import get_p1_settings


def test_supplied_course_notes_are_loaded_and_cited(client):
    assert course_notes.synchronize(course_notes.SEED, check=True) == 0
    rows = course_notes.course_rows(course_notes.SEED)
    notes = rows["kg_notes"]
    documents = {doc["sha256"]: doc["course_code"] for doc in rows["documents"]}
    assert len([note for note in notes if note["id"].startswith("note_course_")]) == 6
    skill = {edge["src"]: edge["dst"] for edge in rows["kg_edges"]}
    for note in notes:
        result = retrieve.skill_materials("cs", skill[note["id"]], notes=100, text_chars=160)
        loaded = next(r for r in result["notes"] if r["id"] == note["id"])
        citation = loaded["sources"][0]
        assert loaded["text"]
        assert citation["recorded"] and citation["doc_sha"] == note["sha256"]
        assert citation["course_code"] == documents[note["sha256"]]
        assert citation["label"] == "Project learning note" and not citation["pages"]


def test_append_course_notes_to_old_graph_without_overwriting_existing_notes(client):
    notes = course_notes.course_rows(course_notes.SEED)["kg_notes"]
    old_id, *missing_ids = (row["id"] for row in notes)
    with psycopg.connect(get_p1_settings().database_url) as conn:
        try:
            conn.execute("UPDATE kg_notes SET note_text = %s WHERE id = %s", ("edited copy", old_id))
            conn.execute("DELETE FROM kg_nodes WHERE id = ANY(%s)", (missing_ids,))
            assert load_pg.load_new_course_notes(conn) == len(missing_ids)
            assert load_pg.load_new_course_notes(conn) == 0
            row = conn.execute("SELECT note_text FROM kg_notes WHERE id = %s", (old_id,)).fetchone()
            assert row == ("edited copy",)
        finally:
            conn.rollback()


def test_out_of_range_note_pages_are_not_claimed_as_citations():
    citation = sources._note_source({
        "graph": "common", "pages": [1, 19], "page_count": 1, "course_code": "COURSE",
        "document_id": "document", "sha256": "a" * 64, "doc_type": "note",
    })
    assert citation["recorded"] and citation["pages"] == []
    assert citation["label"] == "COURSE notes"


def test_v33_bank_upgrade_quarantines_stale_keys_and_advances_active_rows(client):
    from kg import release

    previous = course_notes.read_json(release.OUT / "bank_v33.json")
    current = course_notes.read_json(release.OUT / "bank_v34.json")
    stale, human_checked, *_ = current["g3_receipts"]["quarantined_item_ids"]
    with psycopg.connect(get_p1_settings().database_url) as conn:
        try:
            load_pg.record_bank_release(conn, 33, previous)
            conn.execute("UPDATE kg_questions SET bank_version = 33 WHERE id = ANY(%s)", ([stale, human_checked],))
            conn.execute("UPDATE kg_questions SET trust = 'machine-checked' WHERE id = %s", (stale,))
            conn.execute("UPDATE kg_questions SET trust = 'person-checked' WHERE id = %s", (human_checked,))
            load_pg.apply_g3_quarantine(conn)
            load_pg.apply_g3_quarantine(conn)
            rows = conn.execute(
                "SELECT id, trust, bank_version FROM kg_questions WHERE id = ANY(%s)", ([stale, human_checked],)
            ).fetchall()
            assert set(rows) == {(stale, "proposed", 34), (human_checked, "person-checked", 34)}
            assert conn.execute("SELECT sha FROM bank_releases WHERE version = 34").fetchone() == (current["bank_sha"],)
        finally:
            conn.rollback()
