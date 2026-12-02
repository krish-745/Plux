"""6.5: the course-data change pipeline (prototype/api/course_changes.py). Needs the compose db, like every contract test.

Each test undoes what it applied (revert), newest first, so the shared test database ends as it started."""

from __future__ import annotations

import copy

import pytest

from prototype.api import db

API = "/api/admin/course-changes"


def _one(sql, args=()):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone()


def _examples(client):
    r = client.get(API + "/examples")
    assert r.status_code == 200
    return r.json()


def _errors(r):
    assert r.status_code == 422, r.text
    return " | ".join(e["message"] for e in r.json()["detail"]["errors"])


def _revert(client, cid):
    r = client.post(f"{API}/{cid}/revert")
    assert r.status_code == 200, r.text
    return r.json()


def test_lab_page_and_examples(client):
    assert "Course changes lab" in client.get(API + "/lab").text
    ex = _examples(client)
    assert {"1-new-course", "2-add-skill-and-prerequisite", "3-change-course-data", "4-add-material",
            "5-a-refused-change"} <= set(ex)


def test_preview_checks_everything_and_writes_nothing(client):
    cs = _examples(client)["1-new-course"]
    logged = _one("SELECT count(*) AS n FROM p1_course_changes")["n"]
    r = client.post(API + "/preview", json=cs)
    assert r.status_code == 200, r.text
    out = r.json()
    assert {"CSX90", "crypto_symmetric", "crypto_aes", "crypto_rsa"} <= set(out["created"])
    assert out["search"]["counts"]["added"] >= 7  # a course, two topics, four skills: all searchable
    assert out["planner"]["reload"] is True and out["planner"]["new_courses"] == ["CSX90"]
    assert any("no questions" in w for w in out["warnings"])
    assert _one("SELECT 1 AS x FROM kg_nodes WHERE id = 'CSX90'") is None  # rolled back
    assert _one("SELECT count(*) AS n FROM p1_course_changes")["n"] == logged  # a preview logs nothing


@pytest.mark.parametrize("ops, says", [
    ([{"op": "add_course", "id": "CS90", "name": "X", "semester": 3, "credits": 3}], "two capitals, X, two digits"),
    ([{"op": "add_course", "id": "CSX06", "name": "X", "semester": 3, "credits": 3}], "already in the graph"),
    ([{"op": "add_course", "id": "CSX91", "name": "X", "semester": 3, "credits": 3, "programmes": ["me"]}], "not in the cs graph"),
    ([{"op": "add_course", "id": "CSX91", "name": "X", "semester": 9, "credits": 3}], "Semester must be 1 to 8"),
    ([{"op": "add_skill", "topic_id": "no_such_topic", "id": "t_x", "name": "X"}], "No topic"),
    ([{"op": "add_skill", "topic_id": "linear_time_sorting", "id": "Bad Id", "name": "X"}], "lowercase snake_case"),
    ([{"op": "add_skill", "topic_id": "linear_time_sorting", "id": "t_loop_a", "name": "Loop A"},
      {"op": "add_skill", "topic_id": "linear_time_sorting", "id": "t_loop_b", "name": "Loop B", "requires": ["t_loop_a"]},
      {"op": "add_requires", "skill": "t_loop_a", "requires": "t_loop_b"}], "loop"),
    ([{"op": "add_course", "id": "CSX92", "name": "Early course", "semester": 1, "credits": 3, "ltpc": "3-0-0-3",
       "topics": [{"id": "t_early", "name": "Early", "skills": [{"id": "t_early_skill", "name": "Early skill",
                                                                 "requires": ["sorting"]}]}]}], "same or an earlier semester"),
    ([{"op": "rename", "id": "hashing", "name": "Hashing CS301"}], "real-looking course code"),
    ([{"op": "set_course", "id": "CSX06"}], "Nothing to change"),
])
def test_bad_change_sets_are_refused_whole(client, ops, says):
    r = client.post(API + "/apply", json={"graph": "cs", "title": "bad", "ops": ops})
    assert says in _errors(r)
    for o in ops:  # nothing from the set was written, not even the ops before the refused one
        if o.get("id", "").startswith(("t_", "CSX9")):
            assert _one("SELECT 1 AS x FROM kg_nodes WHERE id = %s", (o["id"],)) is None


def test_a_goal_graph_is_refused(client):
    assert "Graph must be one of" in _errors(client.post(API + "/apply", json={
        "graph": "founder", "title": "x", "ops": [{"op": "rename", "id": "x", "name": "y"}]}))


def test_new_course_takes_effect_everywhere_then_reverts(client):
    from prototype.api import jobs, retrieve
    from prototype.api.engine import world

    cs = _examples(client)["1-new-course"]
    r = client.post(API + "/apply", json=cs)
    assert r.status_code == 200, r.text
    out = r.json()
    cid = out["id"]
    try:
        # the catalogue, Adminer's view of it, and the log
        row = _one("SELECT name, semester, credits, programmes FROM kg_courses WHERE id = 'CSX90'")
        assert row["name"] == "Applied Cryptography" and row["semester"] == 6 and list(row["programmes"]) == ["cse"]
        assert _one("SELECT w FROM kg_edges WHERE src = 'crypto_aes' AND dst = 'crypto_symmetric' AND type = 'part_of'")["w"] == 0.5
        assert _one("SELECT 1 AS x FROM kg_edges WHERE src = 'crypto_rsa' AND dst = 'big_o' AND type = 'requires'")
        # search: word match finds the new skill by its alias at once
        assert any(s["id"] == "crypto_aes" for s in retrieve.find_skills("cs", "Rijndael"))
        # the planner reloaded the catalogue
        assert out["follow_up"]["planner"]["reloaded"] is True
        assert "CSX90" in world().buddy.kg.courses
        # vectors: a re-embed job for the graph (a no-op with no EMBEDDING_MODEL, as in tests)
        assert _one("SELECT 1 AS x FROM p1_jobs WHERE kind = 'kg_reembed' AND key = 'cs'")
        jobs.run_pending(ignore_delay=True)
    finally:
        rev = _revert(client, cid)
    assert rev["status"] == "reverted"
    assert _one("SELECT 1 AS x FROM kg_nodes WHERE id = ANY(%s)", (out["created"],)) is None
    assert "CSX90" not in world().buddy.kg.courses


def test_existing_course_change_replans_and_reverts(client):
    before = _one("SELECT credits FROM kg_courses WHERE id = 'CSX06'")["credits"]
    name = _one("SELECT name FROM kg_topics WHERE id = 'hashing'")["name"]
    queued = _one("SELECT count(*) AS n FROM p1_edit_queue")["n"]
    r = client.post(API + "/apply", json=_examples(client)["3-change-course-data"])
    assert r.status_code == 200, r.text
    out = r.json()
    try:
        assert float(_one("SELECT credits FROM kg_courses WHERE id = 'CSX06'")["credits"]) == 4.0
        assert _one("SELECT name FROM kg_topics WHERE id = 'hashing'")["name"] == "Hashing and hash tables"
        assert out["planner"]["courses_changed"] == ["CSX06"]
        assert out["follow_up"]["planner"]["reloaded"] is True
        assert _one("SELECT count(*) AS n FROM p1_edit_queue")["n"] == queued  # our writes don't feed the Adminer queue
    finally:
        _revert(client, out["id"])
    assert _one("SELECT credits FROM kg_courses WHERE id = 'CSX06'")["credits"] == before
    assert _one("SELECT name FROM kg_topics WHERE id = 'hashing'")["name"] == name


def test_material_is_cleaned_cut_tagged_and_searchable(client):
    cs = copy.deepcopy(_examples(client)["4-add-material"])
    cs["ops"][0]["text"] += "\n\nContact: someone" + "@" + "example.org, roll " + "2101" + "CS" + "42."
    r = client.post(API + "/apply", json=cs)
    assert r.status_code == 200, r.text
    out = r.json()
    try:
        notes = out["material"]
        assert len(notes) == 2  # cut at its two headings
        text = _one("SELECT note_text FROM kg_notes WHERE id = %s", (notes[-1]["note_id"],))["note_text"]
        assert "[email]" in text and "[roll]" in text and "example.org" not in text
        tagged = {s["id"] for n in notes for s in n["skills"]}
        assert tagged, "the handout names sorting skills of CSX06"
        with db.cursor() as cur:
            cur.execute("""SELECT s.src AS id FROM kg_edges t JOIN kg_edges s ON s.dst = t.src AND s.type = 'part_of'
                           WHERE t.dst = 'CSX06' AND t.type = 'part_of'""")
            under = {r["id"] for r in cur.fetchall()}
        assert tagged <= under  # only skills of the course itself
        for n in notes:
            assert not n["skills"] or abs(sum(s["w"] for s in n["skills"]) - 1) < 0.01
            # the notes index sees it at once
            assert _one("SELECT 1 AS x FROM p1_note_fts WHERE note_id = %s", (n["note_id"],))
        # the same text twice is refused
        assert "already in the graph" in _errors(client.post(API + "/apply", json=cs))
    finally:
        _revert(client, out["id"])
    assert _one("SELECT 1 AS x FROM kg_notes WHERE id = ANY(%s)", ([n["note_id"] for n in notes],)) is None
    assert _one("SELECT 1 AS x FROM documents WHERE title = %s", ("Handout: sorting in practice",)) is None


def test_replay_after_a_reload_and_revert_order(client):
    cs = {"graph": "cs", "title": "replay test", "ops": [
        {"op": "add_skill", "topic_id": "linear_time_sorting", "id": "t_replay_skill", "name": "Sorting networks", "requires": ["big_o"]}]}
    a = client.post(API + "/apply", json=cs).json()
    b = client.post(API + "/apply", json=_examples(client)["2-add-skill-and-prerequisite"]).json()
    try:
        assert "Revert" in _errors(client.post(f"{API}/{a['id']}/revert"))  # only the newest is undone
        # `build.py --load --reset` would empty the graph: drop what the two sets created
        with db.cursor() as cur:
            cur.execute("DELETE FROM kg_nodes WHERE id IN ('t_replay_skill', 'sorting_stability')")
        out = client.post(API + "/replay?graph=cs").json()
        assert a["id"] in out["replayed"] and b["id"] in out["replayed"]
        assert _one("SELECT 1 AS x FROM kg_edges WHERE src = 'sorting_stability' AND dst = 'big_o' AND type = 'requires'")
        again = client.post(API + "/replay?graph=cs").json()
        assert a["id"] in again["already_present"] and b["id"] in again["already_present"]
        ex = client.get(API + "/export?graph=cs").json()
        assert ex["format"] == "funda-course-changes/v1" and any(c["id"] == b["id"] for c in ex["changes"])
    finally:
        _revert(client, b["id"])
        _revert(client, a["id"])
    assert _one("SELECT 1 AS x FROM kg_nodes WHERE id IN ('t_replay_skill', 'sorting_stability')") is None


def test_material_replays_after_a_reload(client):
    """A reload empties kg_* but keeps documents: replay reuses the material's document row instead of refusing it."""
    out = client.post(API + "/apply", json=_examples(client)["4-add-material"]).json()
    try:
        with db.cursor() as cur:
            cur.execute("DELETE FROM kg_nodes WHERE id = ANY(%s)", (out["created"],))
        r = client.post(API + "/replay?graph=cs").json()
        assert out["id"] in r["replayed"], r
        assert _one("SELECT count(*) AS n FROM kg_edges WHERE src = ANY(%s) AND type = 'covers'", (out["created"],))["n"] >= 2
    finally:
        _revert(client, out["id"])
    assert _one("SELECT 1 AS x FROM documents WHERE bucket = 'admin_change'") is None


def test_lab_reset_keeps_the_change_log(client):
    from prototype.api import db as d

    assert "p1_course_changes" not in d.P1_TABLES
