import psycopg
import pytest

from kg import course_notes, load_pg
from prototype.api import retrieve, sources
from prototype.api.config import get_p1_settings


@pytest.mark.parametrize("graph, expected_count", [("cs", 14), ("me", 3), ("econ", 4)])
def test_supplied_course_notes_are_loaded_and_cited(client, graph, expected_count):
    seed = course_notes.SEED.parent / graph
    assert course_notes.synchronize(seed, check=True, graph=graph) == 0
    rows = course_notes.course_rows(seed, graph=graph)
    notes = rows["kg_notes"]
    documents = {doc["sha256"]: doc["course_code"] for doc in rows["documents"]}
    assert len(notes) == expected_count
    skill = {edge["src"]: edge["dst"] for edge in rows["kg_edges"]}
    for note in notes:
        result = retrieve.skill_materials(graph, skill[note["id"]], notes=100, text_chars=160)
        loaded = next(r for r in result["notes"] if r["id"] == note["id"])
        citation = loaded["sources"][0]
        assert loaded["text"]
        assert citation["recorded"] and citation["doc_sha"] == note["sha256"]
        assert citation["course_code"] == documents[note["sha256"]]
        assert citation["label"] == "Project learning note" and not citation["pages"]


@pytest.mark.parametrize("graph", course_notes.COURSE_GRAPHS)
def test_append_course_notes_to_old_graph_without_overwriting_existing_notes(client, graph):
    notes = course_notes.course_rows(course_notes.SEED.parent / graph, graph=graph)["kg_notes"]
    old_id, *missing_ids = (row["id"] for row in notes)
    with psycopg.connect(get_p1_settings().database_url) as conn:
        try:
            conn.execute("UPDATE kg_notes SET note_text = %s WHERE id = %s", ("edited copy", old_id))
            conn.execute("DELETE FROM kg_nodes WHERE id = ANY(%s)", (missing_ids,))
            assert load_pg.load_new_course_notes(conn, graph=graph) == len(missing_ids)
            assert load_pg.load_new_course_notes(conn, graph=graph) == 0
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


def test_seed_export_refuses_text_loss_without_replacing_files(client, tmp_path):
    dsn = get_p1_settings().database_url
    with psycopg.connect(dsn) as conn:
        load_pg.export_seed(conn, tmp_path)
    original = {p: p.read_bytes() for p in tmp_path.rglob("*.json")}
    assert original
    with pytest.raises(ValueError, match=r"kg_answers: 1 missing fields") as caught:
        with psycopg.connect(dsn) as conn:
            conn.execute(
                """UPDATE kg_answers SET solution = NULL WHERE question_id = (
                       SELECT question_id FROM kg_answers WHERE solution IS NOT NULL ORDER BY question_id LIMIT 1
                   )""",
            )
            conn.execute(
                """DELETE FROM kg_note_parts WHERE (note_id, ord) = (
                       SELECT note_id, ord FROM kg_note_parts ORDER BY note_id, ord LIMIT 1
                   )""",
            )
            load_pg.export_seed(conn, tmp_path)
    assert "kg_note_parts: 2 missing fields" in str(caught.value)
    assert all(path.read_bytes() == payload for path, payload in original.items())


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
            assert conn.execute("SELECT sha FROM bank_releases WHERE version = 34").fetchone() == (
                current["bank_sha"],
            )
        finally:
            conn.rollback()


def test_v34_pyq_review_upgrades_only_matching_runtime_items(client, tmp_path):
    from kg import release

    prior = course_notes.read_json(release.OUT / "bank_v34.json")
    followup = course_notes.read_json(release.OUT / "bank_v35.json")
    promoted, edited, *_ = followup["g3_receipts"]["prompt_bound_item_ids"]
    edited_context = "q_csx31_mse2014_2104a3_1_b"
    cleared = "q_csx23_ese_a062ac_2"
    trimmed = "q_csx07_mse2025_457873_7"
    assert {edited_context, cleared, trimmed} <= set(followup["context_reviewed_item_ids"])
    with psycopg.connect(get_p1_settings().database_url) as conn:
        try:
            load_pg.record_bank_release(conn, 34, prior)
            conn.execute(
                "UPDATE kg_questions SET bank_version = 34, trust = 'proposed', needs_figure = (id = ANY(%s)) "
                "WHERE id = ANY(%s)",
                ([cleared, edited_context, trimmed], [promoted, edited, cleared, edited_context, trimmed]),
            )
            conn.execute("UPDATE kg_answers SET answer = 'edited' WHERE question_id = %s", (edited,))
            conn.execute(
                "UPDATE kg_questions SET question_text = 'edited' "
                "WHERE id = (SELECT stem_id FROM kg_questions WHERE id = %s)", (edited_context,),
            )
            old_tail = ("\n\n$AB \\cdot A'C$\n\n$(A+C)(A'+B)$\n\n$A \\cdot A' + B + A'(C+B)$"
                        "\n\n$AB + A'C + BC + AB$\n\n<!-- page 2 -->\n\n*synchronous*\n\n-")
            corrected_text = next(q["question_text"] for q in release.read("cs", "kg_questions") if q["id"] == trimmed)
            conn.execute("UPDATE kg_questions SET question_text = %s WHERE id = %s",
                         (corrected_text + old_tail, trimmed))
            load_pg.apply_pyq_review(conn, path=tmp_path)
            assert conn.execute(
                "SELECT trust, bank_version FROM kg_questions WHERE id = %s", (promoted,),
            ).fetchone() == ("proposed", 34)
            load_pg.apply_pyq_review(conn)
            load_pg.apply_pyq_review(conn)
            rows = conn.execute(
                "SELECT id, trust, needs_figure, bank_version FROM kg_questions WHERE id = ANY(%s)",
                ([promoted, edited, cleared, edited_context, trimmed],),
            )
            assert set(rows) == {
                (promoted, "machine-checked", False, 35), (edited, "proposed", False, 34),
                (cleared, "proposed", False, 35), (edited_context, "proposed", True, 34),
                (trimmed, "proposed", False, 35),
            }
            prompt, = conn.execute("SELECT question_text FROM kg_questions WHERE id = %s", (trimmed,)).fetchone()
            assert prompt == corrected_text
            assert conn.execute("SELECT sha FROM bank_releases WHERE version = 35").fetchone() == (
                followup["bank_sha"],
            )
        finally:
            conn.rollback()
