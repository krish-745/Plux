"""6.5: the course-data change pipeline (prototype/api/course_changes.py). Needs the compose db, like every contract test.

Each test undoes what it applied (revert), newest first, so the shared test database ends as it started."""

from __future__ import annotations

import copy
import json

import pytest

from prototype.api import db

API = "/api/admin/course-changes"


def _one(sql, args=()):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone()


def _rows(sql, args=()):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def _restore_course_snapshot(snapshot):
    from psycopg.types.json import Jsonb

    with db.cursor() as cur:
        cur.execute("INSERT INTO kg_nodes SELECT * FROM jsonb_populate_record(NULL::kg_nodes, %s)", (Jsonb(snapshot["node"]),))
        cur.execute("INSERT INTO kg_courses SELECT * FROM jsonb_populate_record(NULL::kg_courses, %s)", (Jsonb(snapshot["course"]),))
        if snapshot["skills"]:
            cur.execute("UPDATE kg_skills SET course_id = %s WHERE id = ANY(%s)",
                        (snapshot["course"]["id"], snapshot["skills"]))
        for row in snapshot["edges"]:
            cur.execute("INSERT INTO kg_edges SELECT * FROM jsonb_populate_record(NULL::kg_edges, %s)", (Jsonb(row),))
        for row in snapshot["slots"]:
            cur.execute("INSERT INTO kg_programme_slots SELECT * FROM jsonb_populate_record(NULL::kg_programme_slots, %s)",
                        (Jsonb(row),))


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
            "5-a-refused-change", "6-move-course-to-another-semester", "7-new-course-reusing-skills"} <= set(ex)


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
    ([{"op": "remove_course", "id": "CSX98"}], "No course"),
    ([{"op": "set_available", "id": "CSX98", "available": False}], "No course"),
    ([{"op": "set_available", "id": "CSX13", "available": True}], "already available"),
    ([{"op": "add_ref", "topic_id": "linear_time_sorting", "skill": "no_such_skill"}], "no skill has that id"),
    ([{"op": "add_ref", "topic_id": "linear_time_sorting", "skill": "counting_sort"}], "already under"),
    # a semester move is re-checked both ways, topics included: CSX14 (semester 4) has a skill that requires the topic
    # sql_basic of CSX12, so CSX12 can't move to semester 5 (only that topic-level prerequisite stops it)
    ([{"op": "set_course", "id": "CSX12", "semester": 5}], "android_databases_content_providers"),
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


def _where(sid, code):
    """The semester a student's latest plan puts a course in, or None."""
    from prototype.api.engine import world
    latest = world().store.latest_plan(sid)
    if not latest:
        return None
    return next((int(s) for s, cs in latest[1].get("semesters", {}).items() if code in cs), None)


def _future_where(sid, code):
    from prototype.api.engine import world

    w = world()
    latest = w.store.latest_plan(sid)
    if not latest:
        return []
    current = w.store.profile(sid).current_semester
    return [int(s) for s, courses in latest[1].get("semesters", {}).items() if int(s) >= current and code in courses]


def _registered_this_semester(course_id):
    from prototype.api.engine import world

    w = world()
    semester = _one("SELECT semester FROM kg_courses WHERE id = %s", (course_id,))["semester"]
    return next(sid for sid in w.student_ids if
                course_id in (w.store.profile(sid).registered_courses or []) and
                w.store.profile(sid).current_semester == semester and _where(sid, course_id) == semester)


def test_new_course_takes_effect_everywhere_then_reverts(client):
    from prototype.api import jobs, retrieve
    from prototype.api.engine import world

    cs = _examples(client)["1-new-course"]
    r = client.post(API + "/apply", json=cs)
    assert r.status_code == 200, r.text
    out = r.json()
    cid = out["id"]
    placed = []
    try:
        # Adobe's check (docs/product/why.md): add a course, ask for a plan, see the course used. The cse students who
        # haven't reached semester 6 are re-planned, and the new course is in their plans.
        replans = out["follow_up"].get("replans") or {}
        assert replans, out["follow_up"]
        placed = [sid for sid in replans if _where(sid, "CSX90")]
        assert placed, {sid: replans[sid] for sid in list(replans)[:5]}
        # the twin-skill warning: example 1 re-creates skills Cyber Security already has
        assert any("aes_internals" in w and "ref" in w for w in out["warnings"]), out["warnings"]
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
    assert not any(_where(sid, "CSX90") for sid in placed)  # undone in the plans too


def test_move_a_course_to_another_semester(client):
    assert _one("SELECT semester FROM kg_courses WHERE id = 'CSX13'")["semester"] == 4
    r = client.post(API + "/apply", json=_examples(client)["6-move-course-to-another-semester"])
    assert r.status_code == 200, r.text
    out = r.json()
    try:
        assert out["planner"]["moved"] == [{"course": "CSX13", "from": 4, "to": 5}]
        assert _one("SELECT semester FROM kg_courses WHERE id = 'CSX13'")["semester"] == 5
        replans = out["follow_up"].get("replans") or {}
        moved = [sid for sid, x in replans.items() if x.get("status") == "replanned" and _where(sid, "CSX13")]
        assert moved, replans  # some student who plans it got a new plan
        assert all(_where(sid, "CSX13") >= 5 for sid in moved), {sid: _where(sid, "CSX13") for sid in moved}
    finally:
        _revert(client, out["id"])
    assert _one("SELECT semester FROM kg_courses WHERE id = 'CSX13'")["semester"] == 4


def test_remove_course_replans_students_who_had_it_and_reverts(client):
    from prototype.api.engine import world

    registered_sid = _registered_this_semester("CSX13")
    registered_plan = copy.deepcopy(world().store.latest_plan(registered_sid)[1])
    cs = {"graph": "cs", "title": "remove course", "ops": [{"op": "remove_course", "id": "CSX13"}]}
    preview = client.post(API + "/preview", json=cs)
    assert preview.status_code == 200, preview.text
    targeted = preview.json()["planner"]["students_to_replan"]
    assert targeted and registered_sid not in targeted
    kept = preview.json()["planner"]["kept_registered"]
    assert registered_sid in kept and not set(kept) & set(targeted)  # every student registered this semester is kept
    out = client.post(API + "/apply", json=cs)
    assert out.status_code == 200, out.text
    out = out.json()
    try:
        assert registered_sid in out["planner"]["kept_registered"]
        assert out["planner"]["students_to_replan"] == targeted
        assert _one("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX13'") is None
        replans = out["follow_up"].get("replans") or {}
        assert replans and registered_sid not in replans
        assert set(replans) <= set(targeted)
        assert "CSX13" in world().store.profile(registered_sid).registered_courses
        assert world().store.latest_plan(registered_sid)[1] == registered_plan
        remaining = [(sid, _future_where(sid, "CSX13"), replans[sid]) for sid in replans if _future_where(sid, "CSX13")]
        assert not remaining, remaining[:5]
        undo = _one("SELECT undo FROM p1_course_changes WHERE id = %s", (out["id"],))["undo"]
        _restore_course_snapshot(next(step[1] for step in undo if step[0] == "restore_course"))
        replayed = client.post(API + "/replay?graph=cs")
        assert replayed.status_code == 200 and out["id"] in replayed.json()["replayed"]
        assert _one("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX13'") is None
        assert world().store.latest_plan(registered_sid)[1] == registered_plan
    finally:
        rev = _revert(client, out["id"])
    assert _one("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX13'")
    assert rev["follow_up"].get("replans")
    assert any(_where(sid, "CSX13") is not None for sid in targeted)


def test_set_available_false_hides_course_and_can_be_reverted_or_restored(client):
    from prototype.api.engine import world

    registered_sid = _registered_this_semester("CSX13")
    registered_plan = copy.deepcopy(world().store.latest_plan(registered_sid)[1])
    disabled_cs = {"graph": "cs", "title": "unavailable course", "ops": [
        {"op": "set_available", "id": "CSX13", "available": False}]}
    preview = client.post(API + "/preview", json=disabled_cs)
    assert preview.status_code == 200, preview.text
    targeted = preview.json()["planner"]["students_to_replan"]
    assert targeted and registered_sid not in targeted
    kept = preview.json()["planner"]["kept_registered"]
    assert registered_sid in kept and not set(kept) & set(targeted)  # every student registered this semester is kept
    disabled = client.post(API + "/apply", json=disabled_cs)
    assert disabled.status_code == 200, disabled.text
    disabled = disabled.json()
    enabled = None
    try:
        assert registered_sid in disabled["planner"]["kept_registered"]
        assert _one("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX13'") is None
        state = _one("SELECT available FROM p1_course_availability WHERE course_id = 'CSX13'")
        assert state["available"] is False
        replans = disabled["follow_up"].get("replans") or {}
        assert replans and registered_sid not in replans and set(replans) <= set(targeted)
        assert "CSX13" in world().store.profile(registered_sid).registered_courses
        assert world().store.latest_plan(registered_sid)[1] == registered_plan
        remaining = [(sid, _future_where(sid, "CSX13"), replans[sid]) for sid in replans if _future_where(sid, "CSX13")]
        assert not remaining, remaining[:5]
        snapshot = _one("SELECT snapshot FROM p1_course_availability WHERE course_id = 'CSX13'")["snapshot"]
        _restore_course_snapshot(snapshot)
        replayed = client.post(API + "/replay?graph=cs")
        assert replayed.status_code == 200 and disabled["id"] in replayed.json()["replayed"]
        assert _one("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX13'") is None
        assert world().store.latest_plan(registered_sid)[1] == registered_plan

        enable_cs = {"graph": "cs", "title": "available course", "ops": [
            {"op": "set_available", "id": "CSX13", "available": True}]}
        enabled_response = client.post(API + "/apply", json=enable_cs)
        assert enabled_response.status_code == 200, enabled_response.text
        enabled = enabled_response.json()
        assert _one("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX13'")
        assert _one("SELECT available FROM p1_course_availability WHERE course_id = 'CSX13'")["available"] is True
        _revert(client, enabled["id"])
        enabled = None
        assert _one("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX13'") is None
        assert _one("SELECT available FROM p1_course_availability WHERE course_id = 'CSX13'")["available"] is False
    finally:
        if enabled:
            _revert(client, enabled["id"])
        _revert(client, disabled["id"])
    assert _one("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX13'")
    assert _one("SELECT 1 AS x FROM p1_course_availability WHERE course_id = 'CSX13'") is None
    assert any(_where(sid, "CSX13") is not None for sid in targeted)
    assert world().store.latest_plan(registered_sid)[1] == registered_plan


def test_reuse_an_existing_skill_with_ref(client):
    q = "SELECT dst, w FROM kg_edges WHERE src = 'public_key_basics' AND type = 'part_of'"
    weights = {r["dst"]: r["w"] for r in _rows(q)}
    r = client.post(API + "/apply", json=_examples(client)["7-new-course-reusing-skills"])
    assert r.status_code == 200, r.text
    out = r.json()
    try:
        assert "public_key_basics" not in out["created"]  # reused, not copied
        assert not any("looks like the existing" in w for w in out["warnings"]), out["warnings"]
        topic = _rows("SELECT src, w FROM kg_edges WHERE dst = 'smsg_foundations' AND type = 'part_of'")
        assert {t["src"] for t in topic} == {"public_key_basics", "diffie_hellman", "aes_internals"}
        assert abs(sum(t["w"] for t in topic) - 1) < 1e-6
    finally:
        _revert(client, out["id"])
    assert {r["dst"]: r["w"] for r in _rows(q)} == weights


DRAFT = {"graph": "cs", "id": "CSX93", "name": "Secure Systems Design", "semester": 8, "credits": 3,
         "programmes": ["cse"], "ltpc": "3-0-0-3",
         "syllabus": "Unit 1: key exchange and public-key encryption revisited. Unit 2: secure channels, forward "
                     "secrecy, the double ratchet. Unit 3: threat modelling for messaging systems."}


def test_draft_a_course_from_its_syllabus(client, monkeypatch):
    from prototype.api import course_changes

    seen = {}

    def fake(system, user):
        seen["user"] = user
        return json.dumps({"topics": [
            {"id": "ssd_foundations", "name": "Foundations", "skills": [
                {"id": "", "name": "", "ref": "diffie_hellman", "requires": []},
                {"id": "", "name": "", "ref": "public_key_basics", "requires": []},
                {"id": "ssd_threat_models", "name": "Threat models for messaging", "ref": "", "requires": []}]},
            {"id": "ssd_channels", "name": "Secure channels", "skills": [
                {"id": "ssd_forward_secrecy", "name": "Forward secrecy", "ref": "", "requires": ["diffie_hellman"]},
                {"id": "ssd_ratchet", "name": "The double ratchet", "ref": "", "requires": ["ssd_forward_secrecy"]},
                {"id": "ssd_signatures", "name": "Digital signature schemes", "ref": "", "requires": []}]}]})

    monkeypatch.setattr(course_changes, "_draft_call", fake)
    logged = _one("SELECT count(*) AS n FROM p1_course_changes")["n"]
    r = client.post(API + "/draft", json=DRAFT)
    assert r.status_code == 200, r.text
    out = r.json()
    assert "diffie_hellman" in seen["user"] and "<syllabus>" in seen["user"]  # the model saw what it may reuse
    op = out["change_set"]["ops"][0]
    assert op["op"] == "add_course" and op["topics"][0]["skills"][0] == {"ref": "diffie_hellman"}
    pv = out["preview"]  # the same checks and preview as a hand-written change set
    assert "ssd_ratchet" in pv["created"] and "diffie_hellman" not in pv["created"]
    assert any("6 skills" in w for w in pv["warnings"]), pv["warnings"]  # tech-1's size rule: 20 to 30 for 3 credits
    assert _one("SELECT 1 AS x FROM kg_nodes WHERE id = 'CSX93'") is None  # a draft is never applied
    assert _one("SELECT count(*) AS n FROM p1_course_changes")["n"] == logged


def test_draft_without_a_model_says_so(client, monkeypatch):
    from prototype.api import llm

    monkeypatch.setattr(llm, "get_llm", lambda: None)
    r = client.post(API + "/draft", json=DRAFT)
    assert r.status_code == 503 and "LLM_MODEL" in r.json()["detail"]["message"]


def test_reembed_touches_only_the_changed_rows(client):
    """PS: a changed course updates its embeddings. With a fake embedder: after a first full pass, applying a change
    embeds exactly the rows its preview said would go stale, nothing else."""
    from prototype.api import course_changes

    model, texts = "test-fake@4", []

    def embed(batch):
        texts.extend(batch)
        return [[0.1, 0.2, 0.3, 0.4] for _ in batch]

    try:
        course_changes.reembed(embed=embed, model=model)  # first pass: every row
        texts.clear()
        r = client.post(API + "/apply", json=_examples(client)["3-change-course-data"])
        assert r.status_code == 200, r.text
        out = r.json()
        try:
            got = course_changes.reembed(embed=embed, model=model)
            assert got["embedded"] == out["search"]["vectors_to_embed"] > 0, (got, out["search"])
            assert any("Hashing and hash tables" in t for t in texts)
        finally:
            _revert(client, out["id"])
    finally:
        with db.cursor() as cur:
            cur.execute("DELETE FROM kg_vectors WHERE model = %s", (model,))
            cur.execute("DELETE FROM kg_part_vectors WHERE model = %s", (model,))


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


def test_reset_undoes_changes_and_empties_the_log(client):
    """DECISIONS Reset-1 (replaces F10): a reset undoes every applied change set and empties the log."""
    out = client.post(API + "/apply", json=_examples(client)["2-add-skill-and-prerequisite"]).json()
    r = client.post("/api/admin/reset").json()
    assert out["id"] in r["course_changes_undone"]
    assert _one("SELECT count(*) AS n FROM p1_course_changes")["n"] == 0
    assert _one("SELECT 1 AS x FROM kg_nodes WHERE id = ANY(%s)", (out["created"],)) is None
