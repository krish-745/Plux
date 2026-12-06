"""6.5: reusing existing skills and topics (`ref`), required L-T-P-C, and mapping new topics (course_map.py). Needs the
compose db. The model and the embedder are fakes; each test reverts what it applied."""

from __future__ import annotations

import json

import numpy as np
import pytest

from prototype.api import course_map, db

API = "/api/admin/course-changes"


def _all(sql, args=()):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def _one(sql, args=()):
    rows = _all(sql, args)
    return rows[0] if rows else None


def _course(topics, cid="CSX93", **kw):
    return {"graph": "cs", "title": "t", "ops": [{"op": "add_course", "id": cid, "name": "Mapped course", "semester": 6,
            "credits": 3, "ltpc": "3-0-0-3", "programmes": ["cse"], "topics": topics, **kw}]}


def _post(client, path, body):
    r = client.post(API + path, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def _refusal(client, body):
    r = client.post(API + "/preview", json=body)
    assert r.status_code == 422, r.text
    return " | ".join(e["message"] for e in r.json()["detail"]["errors"])


def _parents(skill):
    return {r["dst"] for r in _all("SELECT dst FROM kg_edges WHERE src = %s AND type = 'part_of'", (skill,))}


@pytest.fixture
def two_skills(client):
    """Two cs skills and one existing topic (with its skills) that none of them sits under."""
    topic = _all("""SELECT e.dst AS id FROM kg_edges e JOIN kg_nodes s ON s.id = e.src AND s.kind = 'skill'
                    JOIN kg_nodes t ON t.id = e.dst AND t.kind = 'topic' AND t.graph = 'cs'
                    WHERE e.type = 'part_of' ORDER BY e.dst LIMIT 1""")[0]["id"]
    rows = _all("""SELECT s.id, s.name FROM kg_skills s JOIN kg_nodes n ON n.id = s.id AND n.kind = 'skill' AND n.graph = 'cs'
                   WHERE NOT EXISTS (SELECT 1 FROM kg_edges e WHERE e.src = s.id AND e.dst = %s) ORDER BY s.id LIMIT 2""",
                (topic,))
    return rows[0], rows[1], topic


def test_a_course_needs_ltpc(client):
    for bad in (None, "", "3-0-3", "3-0-x-4", "a-b-c-d"):
        assert "L-T-P-C" in _refusal(client, _course([], ltpc=bad))


def test_ltpc_with_lab_is_accepted(client):
    out = _post(client, "/apply", _course([], ltpc="3-0-2-4", cid="CSX94"))
    try:
        row = _all("SELECT has_lab, ltpc FROM kg_courses WHERE id = 'CSX94'")[0]
        assert row["has_lab"] is True and row["ltpc"] == "3-0-2-4"
    finally:
        _post(client, f"/{out['id']}/revert", None)


def test_unmapped_topics_are_durable_reviewable_and_replayed(client, monkeypatch):
    monkeypatch.setattr(course_map, "map_topics", lambda _graph, _course, topics: {
        tid: {"skills": [], "how": "unmapped", "why": "no reliable match"} for tid, _ in topics})
    cs = _course([{"id": "map_pending", "name": "No match"}], cid="CSX95")
    out = _post(client, "/apply", cs)
    try:
        row = _one("SELECT graph, course_id, mapping_state, reason, review_state FROM p1_unmapped_topics WHERE topic_id = 'map_pending'")
        assert row == {"graph": "cs", "course_id": "CSX95", "mapping_state": "unmapped",
                       "reason": "no reliable match", "review_state": "pending"}
        reviewed = client.post(API + "/unmapped/map_pending/review")
        assert reviewed.status_code == 200 and reviewed.json()["review_state"] == "reviewed"
        with db.cursor() as cur:
            cur.execute("DELETE FROM kg_nodes WHERE id = ANY(%s)", (out["created"],))
        replayed = _post(client, "/replay?graph=cs", None)
        assert out["id"] in replayed["replayed"]
        row = _one("SELECT reason, review_state FROM p1_unmapped_topics WHERE topic_id = 'map_pending'")
        assert row == {"reason": "no reliable match", "review_state": "reviewed"}
    finally:
        _post(client, f"/{out['id']}/revert", None)
    assert _one("SELECT 1 AS x FROM p1_unmapped_topics WHERE topic_id = 'map_pending'") is None


def test_lab_calls_out_unmapped_topics_and_escapes_the_reason(client):
    html = client.get(API + "/lab").text
    assert "not linked to any skill yet" in html
    assert "${esc(m.why)}" in html


def test_refs_link_existing_nodes_and_revert_restores_them(client, two_skills):
    a, b, topic = two_skills
    before = {a["id"]: _parents(a["id"])}
    weights = _all("SELECT src, w FROM kg_edges WHERE dst = %s AND type = 'part_of' ORDER BY src", (topic,))
    out = _post(client, "/apply", _course(
        [{"id": "map_new_topic", "name": "Reuse", "skills": [{"ref": a["id"]}, {"ref": b["id"]}]}, {"ref": topic}]))
    try:
        assert _parents(a["id"]) == before[a["id"]] | {"map_new_topic"}
        assert out["created"] == ["CSX93", "map_new_topic"]  # nothing duplicated
        assert [float(r["w"]) for r in _all("SELECT w FROM kg_edges WHERE dst = 'map_new_topic' AND type = 'part_of'")] \
            == [0.5, 0.5]
        assert _all("SELECT 1 AS x FROM kg_edges WHERE src = %s AND dst = 'CSX93'", (topic,))
        assert "error" not in out["follow_up"]  # the planner reloads with a shared topic and shared skills
        extra = _post(client, "/apply", {"graph": "cs", "title": "one more", "ops": [
            {"op": "add_ref", "parent_id": topic, "ref": a["id"]}]})
        assert topic in _parents(a["id"])
        _post(client, f"/{extra['id']}/revert", None)
        assert _all("SELECT src, w FROM kg_edges WHERE dst = %s AND type = 'part_of' ORDER BY src", (topic,)) == weights
    finally:
        _post(client, f"/{out['id']}/revert", None)
    assert _parents(a["id"]) == before[a["id"]]


def test_bad_refs_are_refused(client, two_skills):
    a, _, topic = two_skills
    one = lambda parent, ref: _refusal(client, {"graph": "cs", "title": "t",
                                                "ops": [{"op": "add_ref", "parent_id": parent, "ref": ref}]})
    assert "no skill has that id" in one(topic, "no_such_skill")
    assert "no skill has that id" in one(topic, topic)  # a topic never goes inside a topic
    assert "no topic has that id" in one("CSX06", a["id"])
    assert "already under" in one(topic, _all(
        "SELECT src FROM kg_edges e JOIN kg_nodes n ON n.id = e.src AND n.kind = 'skill' WHERE dst = %s", (topic,))[0]["src"])
    me = _all("SELECT id FROM kg_nodes WHERE graph = 'me' AND kind = 'skill' LIMIT 1")[0]["id"]
    assert "can't reach" in one(topic, me)


def test_topic_ref_bad_ids_graph_and_parent_kind_are_refused(client, two_skills):
    a, _, topic = two_skills
    one = lambda parent, ref: _refusal(client, {"graph": "cs", "title": "t",
                                                "ops": [{"op": "add_ref", "parent_id": parent, "ref": ref}]})
    assert "no topic has that id" in one("CSX06", "no_such_topic")
    assert "no topic has that id" in one("CSX06", a["id"])  # wrong kind
    assert "no skill has that id" in one(topic, "hashing")  # wrong kind
    home = _one("SELECT dst FROM kg_edges WHERE src = %s AND type = 'part_of' AND dst IN (SELECT id FROM kg_courses) LIMIT 1", (topic,))["dst"]
    assert "already under" in one(home, topic)


def test_refs_replay_restores_only_the_removed_links(client, two_skills):
    a, _, topic = two_skills
    course = _all("""SELECT c.id FROM kg_courses c JOIN kg_nodes n ON n.id = c.id AND n.graph = 'cs'
                    WHERE NOT EXISTS (SELECT 1 FROM kg_edges e WHERE e.src = %s AND e.dst = c.id AND e.type = 'part_of')
                    ORDER BY c.id LIMIT 1""", (topic,))[0]["id"]
    ids = [a["id"], topic]
    baseline = _all("SELECT src, dst, w FROM kg_edges WHERE type = 'part_of' AND (src = ANY(%s) OR dst = ANY(%s)) ORDER BY src, dst",
                    (ids, ids))
    out = _post(client, "/apply", {"graph": "cs", "title": "ref replay", "ops": [
        {"op": "add_ref", "parent_id": course, "ref": topic},
        {"op": "add_ref", "parent_id": topic, "ref": a["id"]},
    ]})
    try:
        assert _one("SELECT 1 AS x FROM kg_edges WHERE src = %s AND dst = %s AND type = 'part_of'", (topic, course))
        assert _one("SELECT 1 AS x FROM kg_edges WHERE src = %s AND dst = %s AND type = 'part_of'", (a["id"], topic))
        # Remove only the two added edges to model a graph reload, then replay the logged refs.
        with db.cursor() as cur:
            cur.execute("DELETE FROM kg_edges WHERE (src = %s AND dst = %s OR src = %s AND dst = %s) AND type = 'part_of'",
                        (topic, course, a["id"], topic))
            for r in baseline:  # a reload brings the seed weights back too
                cur.execute("UPDATE kg_edges SET w = %s WHERE src = %s AND dst = %s AND type = 'part_of'", (r["w"], r["src"], r["dst"]))
        replayed = _post(client, "/replay?graph=cs", None)
        assert out["id"] in replayed["replayed"]
        assert _one("SELECT 1 AS x FROM kg_edges WHERE src = %s AND dst = %s AND type = 'part_of'", (topic, course))
        assert _one("SELECT 1 AS x FROM kg_edges WHERE src = %s AND dst = %s AND type = 'part_of'", (a["id"], topic))
    finally:
        _post(client, f"/{out['id']}/revert", None)
    after = _all("SELECT src, dst, w FROM kg_edges WHERE type = 'part_of' AND (src = ANY(%s) OR dst = ANY(%s)) ORDER BY src, dst",
                 (ids, ids))
    assert after == baseline


def _fake_embed(close_to: dict[str, str]):
    """Skill texts and queries become one-hot vectors: a query is close to the skill its topic name is mapped to."""
    names: list[str] = []

    def embed(texts):
        out = np.zeros((len(texts), 4096 * 4), dtype=np.float32)
        for i, t in enumerate(texts):
            topic = t.split(": ", 1)[-1]
            key = close_to.get(topic, t.split(" · ")[0])
            if key not in names:
                names.append(key)
            out[i, names.index(key)] = 1.0
        return out

    return embed


def test_empty_topics_are_mapped_and_the_rest_reported_unmapped(client, two_skills, monkeypatch):
    a, b, _ = two_skills
    asked = []

    def ask(body):
        asked.append(body)
        return "```\n" + json.dumps({"topic": "map_known", "reason": "same idea", "picks": [
            {"skill": a["id"], "score": 3}, {"skill": b["id"], "score": 2}, {"skill": "invented", "score": 3}]}) + "\n```"

    monkeypatch.setattr(course_map, "_embed", _fake_embed({"Known thing": a["name"]}))
    monkeypatch.setattr(course_map, "_ask", ask)
    cs = _course([{"id": "map_known", "name": "Known thing"}, {"id": "map_alien", "name": "Pottery glazes"}])

    seen = _post(client, "/preview", cs)
    assert [m["skills"] for m in seen["mapping"]] == [[a["id"]], []]  # score 2 and the invented id are dropped
    assert any("map_alien" in w and "unmapped" in w for w in seen["warnings"])
    assert any("no skill is close enough" in w for w in seen["warnings"])
    assert "map_alien" not in asked[0]  # below the gate: never sent to the model
    assert not _all("SELECT 1 AS x FROM kg_nodes WHERE id = 'CSX93'")

    out = _post(client, "/apply", cs)
    try:
        assert "map_known" in _parents(a["id"])
        logged = _all("SELECT ops FROM p1_course_changes WHERE id = %s", (out["id"],))[0]["ops"]
        assert logged[0]["topics"][0]["skills"] == [{"ref": a["id"]}]  # replay needs no model
    finally:
        _post(client, f"/{out['id']}/revert", None)


def test_a_course_that_fits_nothing_is_saved_and_says_so(client, monkeypatch):
    monkeypatch.setattr(course_map, "_embed", _fake_embed({}))
    monkeypatch.setattr(course_map, "_ask", lambda body: pytest.fail("nothing passes the gate"))
    out = _post(client, "/preview", _course([{"id": "map_alien", "name": "Pottery glazes"}]))
    assert out["warnings"][0].startswith("CSX93: none of its new topics")
    assert "CSX93" in out["created"]


def test_without_a_model_only_an_exact_name_links(client, two_skills):
    a, _, _ = two_skills  # the test app has no LLM_MODEL and no EMBEDDING_MODEL
    out = _post(client, "/preview", _course(
        [{"id": "map_exact", "name": a["name"].upper()}, {"id": "map_alien", "name": "Pottery glazes"}]))
    assert out["mapping"][0]["how"] == "exact name" and a["id"] in out["mapping"][0]["skills"]
    assert out["mapping"][1]["how"] == "unmapped"


def test_topics_a_later_op_fills_are_left_alone(client, monkeypatch):
    monkeypatch.setattr(course_map, "map_topics", lambda *a: pytest.fail("the teacher gives the skill"))
    cs = _course([{"id": "map_later", "name": "Filled below"}])
    cs["ops"].append({"op": "add_skill", "topic_id": "map_later", "id": "map_later_skill", "name": "A new skill"})
    assert _post(client, "/preview", cs)["mapping"] == []


def test_a_later_skill_keeps_the_topic_out_of_mapping(client, monkeypatch):
    monkeypatch.setattr(course_map, "map_topics", lambda *a: pytest.fail("the later op fills the topic"))
    cs = _course([{"id": "map_later", "name": "Filled below"}])
    cs["ops"].append({"op": "add_skill", "topic_id": "map_later", "id": "map_later_skill", "name": "A new skill"})
    assert _post(client, "/preview", cs)["mapping"] == []


def test_a_topic_with_skills_is_not_mapped(client, monkeypatch):
    monkeypatch.setattr(course_map, "map_topics", lambda *a: pytest.fail("the topic already has a skill"))
    cs = _course([{"id": "map_filled", "name": "Already filled", "skills": [
        {"id": "map_filled_skill", "name": "Given skill"}]}])
    assert _post(client, "/preview", cs)["mapping"] == []


def test_a_later_ref_keeps_the_topic_out_of_mapping(client, two_skills, monkeypatch):
    a, _, _ = two_skills
    monkeypatch.setattr(course_map, "map_topics", lambda *a: pytest.fail("the later op fills the topic"))
    cs = _course([{"id": "map_later_ref", "name": "Filled by ref"}])
    cs["ops"].append({"op": "add_ref", "parent_id": "map_later_ref", "ref": a["id"]})
    assert _post(client, "/preview", cs)["mapping"] == []


def test_preview_and_apply_fill_all_topics_with_one_call_per_course(client, two_skills, monkeypatch):
    a, b, _ = two_skills
    calls = []

    def ask(body):
        calls.append(body)
        return "\n".join(json.dumps({"topic": tid, "picks": [{"skill": sid, "score": 3}], "reason": "clearly taught"})
                         for tid, sid in (("map_one", a["id"]), ("map_two", b["id"])))

    monkeypatch.setattr(course_map, "_embed", _fake_embed({"One": a["name"], "Two": b["name"]}))
    monkeypatch.setattr(course_map, "_ask", ask)
    cs = _course([{"id": "map_one", "name": "One"}, {"id": "map_two", "name": "Two"},
                  {"id": "map_alien", "name": "No match"}])
    preview = _post(client, "/preview", cs)
    assert len(calls) == 1
    applied = _post(client, "/apply", cs)
    try:
        assert len(calls) == 2  # one whole-course request for preview and one for apply
        assert preview["mapping"] == applied["mapping"]
        assert [m["skills"] for m in applied["mapping"]] == [[a["id"]], [b["id"]], []]
    finally:
        _post(client, f"/{applied['id']}/revert", None)


def test_invalid_and_partial_model_replies_stay_unmapped_with_reasons(client, two_skills, monkeypatch):
    a, _, _ = two_skills

    def ask(_body):
        return "\n".join([
            json.dumps({"topic": "map_invalid", "picks": [{"skill": "invented", "score": 3}], "reason": "not a candidate"}),
            "not json",
        ])

    monkeypatch.setattr(course_map, "get_llm", lambda: object())  # a model is configured; its reply is the fake
    monkeypatch.setattr(course_map, "_embed", _fake_embed({"Invalid": a["name"], "Partial": a["name"]}))
    monkeypatch.setattr(course_map, "_ask", ask)
    out = _post(client, "/preview", _course([{"id": "map_invalid", "name": "Invalid"},
                                               {"id": "map_partial", "name": "Partial"}]))
    by_id = {m["topic"]: m for m in out["mapping"]}
    assert by_id["map_invalid"]["skills"] == [] and by_id["map_invalid"]["why"] == "not a candidate"
    assert by_id["map_partial"]["skills"] == [] and "did not answer" in by_id["map_partial"]["why"]


def test_model_down_uses_exact_name_fallback(client, two_skills, monkeypatch):
    a, _, _ = two_skills
    monkeypatch.setattr(course_map, "get_llm", lambda: object())
    monkeypatch.setattr(course_map, "_embed", _fake_embed({a["name"]: a["name"]}))
    monkeypatch.setattr(course_map, "_ask", lambda _body: None)
    out = _post(client, "/preview", _course([{"id": "map_down", "name": a["name"]}]))
    assert out["mapping"][0]["skills"] == [a["id"]]
    assert out["mapping"][0]["how"] == "exact name" and out["mapping"][0]["why"] == "model reply unavailable"


def test_a_topic_added_to_a_course_of_the_same_set_is_mapped(client, monkeypatch):
    seen = []
    monkeypatch.setattr(course_map, "map_topics", lambda graph, course, topics: seen.append(course) or {
        t: {"skills": [], "how": "unmapped", "why": "none"} for t, _ in topics})
    cs = _course([])
    cs["ops"].append({"op": "add_topic", "course_id": "CSX93", "id": "map_added", "name": "Added after"})
    assert [m["topic"] for m in _post(client, "/preview", cs)["mapping"]] == ["map_added"]
    assert seen == ["Mapped course"]


def test_skill_name_seed_is_read_without_calling_the_embedder(tmp_path, monkeypatch):
    import base64, struct

    import numpy as np
    from kb import vectors

    model = "m@3"
    monkeypatch.setattr(vectors, "PART_SEED_DIR", tmp_path)
    monkeypatch.setattr(vectors, "model_key", lambda *a, **k: model)
    monkeypatch.setattr(course_map, "_cache", {})
    monkeypatch.setattr(course_map, "_seeded", set())
    (tmp_path / model).mkdir()
    seed_vec = np.asarray([1, 0, 0], dtype=np.float32).astype(np.float16)
    path = course_map.seed_path(model)
    path.write_text(json.dumps({"model": model, "vectors": {
        vectors.sha("Known"): base64.b64encode(struct.pack("<3e", *seed_vec)).decode(),
    }}), encoding="utf-8")
    calls = []
    from prototype.api import retrieve

    def door_embedder(call_type, timeout_s, max_chars):
        assert (call_type, timeout_s, max_chars) == ("kb_rows", 60.0, vectors.MAX_CHARS)
        return lambda texts: calls.append(texts) or [[0, 1, 0]] * len(texts)

    monkeypatch.setattr(retrieve, "door_embedder", door_embedder)
    out = course_map._embed(["Known"])
    assert calls == [] and np.array_equal(out[0], seed_vec.astype(np.float32))
    out = course_map._embed(["Known", "New"])  # only the text the seed lacks is embedded
    assert calls == [["New"]] and np.allclose(out[1], [0, 1, 0])


def test_a_seed_for_another_model_is_ignored(tmp_path, monkeypatch, caplog):
    import json

    from kb import vectors

    monkeypatch.setattr(vectors, "PART_SEED_DIR", tmp_path)
    monkeypatch.setattr(course_map, "_seeded", set())
    assert course_map._load_seed("absent@3") == 0
    assert "no skill-name vector seed" in caplog.text
    mismatch = course_map.seed_path("expected@3")
    mismatch.parent.mkdir()
    mismatch.write_text(json.dumps({"model": "other@3", "vectors": {}}), encoding="utf-8")
    assert course_map._load_seed("expected@3") == 0
    assert "is not for expected@3" in caplog.text


def test_a_course_says_which_goals_need_its_skills_and_when_none_do(client):
    needed = _one("""SELECT e.dst AS id FROM kg_edges e JOIN kg_nodes n ON n.id = e.dst AND n.graph = 'cs'
                     WHERE e.type = 'needs' ORDER BY e.dst LIMIT 1""")["id"]
    unneeded = _one("""SELECT s.id FROM kg_skills s JOIN kg_nodes n ON n.id = s.id AND n.kind = 'skill' AND n.graph = 'cs'
                       WHERE NOT EXISTS (SELECT 1 FROM kg_edges e WHERE e.dst = s.id AND e.type = 'needs')
                       ORDER BY s.id LIMIT 1""")["id"]
    cs = _course([{"id": "goal_t1", "name": "Needed", "skills": [{"ref": needed}]}], cid="CSX91")
    out = _post(client, "/preview", cs)
    fit = out["goal_fit"][0]
    assert fit["course"] == "CSX91" and fit["skills"] == 1 and fit["goals"] and fit["goals"][0]["skills"] == 1
    assert {"new_reach", "moved"} <= out["planner"].keys()
    assert not any("fits no goal" in w for w in out["warnings"])
    applied = _post(client, "/apply", cs)
    try:
        assert applied["goal_fit"] == out["goal_fit"]
        assert {"new_reach", "moved"} <= applied["planner"].keys()
    finally:
        _post(client, f"/{applied['id']}/revert", None)
    out = _post(client, "/preview", _course([{"id": "goal_t2", "name": "Unneeded", "skills": [{"ref": unneeded}]}], cid="CSX92"))
    assert out["goal_fit"][0]["goals"] == []
    assert any("CSX92 fits no goal: none of its 1 skills is needed by any goal" in w for w in out["warnings"])


def test_a_course_with_no_skills_fits_no_goal_and_a_graph_without_goal_needs_says_so(client):
    out = _post(client, "/preview", _course([{"id": "goal_t3", "name": "Bare", "skills": []}], cid="CSX94"))
    assert any("CSX94 fits no goal: it has no skills linked" in w for w in out["warnings"])
    me = {"graph": "me", "title": "t", "ops": [{"op": "add_course", "id": "MEX94", "name": "Mech", "semester": 5,
          "credits": 3, "ltpc": "3-0-0-3", "programmes": ["me"], "topics": [
              {"id": "goal_t4", "name": "Lonely", "skills": [{"id": "goal_s4", "name": "A new skill"}]}]}]}
    out = _post(client, "/preview", me)
    assert any("MEX94 fits no goal: no goal in the me graph lists the skills" in w for w in out["warnings"])


def test_the_shipped_skill_name_seed_loads_every_row(monkeypatch, caplog):
    """Every row of the committed seed is a whole 768-wide vector, so a start never falls back to embedding names."""
    from kb import vectors

    path = next(vectors.PART_SEED_DIR.glob("*/skill_name_vectors.*.json"))
    seed = json.loads(path.read_text(encoding="utf-8"))
    model = seed["model"]
    assert course_map.seed_path(model) == path
    monkeypatch.setattr(course_map, "_cache", {})
    monkeypatch.setattr(course_map, "_seeded", set())
    assert course_map._load_seed(model) == len(seed["vectors"]) > 4000
    assert "did not decode" not in caplog.text
    for h in seed["vectors"]:
        v = course_map._cache[(model, h)]
        assert v.shape == (768,) and np.isfinite(v).all(), h


def test_a_seed_row_that_does_not_decode_is_skipped_and_counted(tmp_path, monkeypatch, caplog):
    import base64, struct

    from kb import vectors

    monkeypatch.setattr(vectors, "PART_SEED_DIR", tmp_path)
    monkeypatch.setattr(course_map, "_cache", {})
    monkeypatch.setattr(course_map, "_seeded", set())
    good = base64.b64encode(struct.pack("<4e", 1, 0, 0, 0)).decode()
    path = course_map.seed_path("m@4")
    path.parent.mkdir()
    path.write_text(json.dumps({"model": "m@4", "vectors": {"a": good, "b": good + "Q", "c": good[:-3]}}),
                    encoding="utf-8")
    assert course_map._load_seed("m@4") == 1
    assert ("m@4", "a") in course_map._cache and ("m@4", "b") not in course_map._cache
    assert "2 of 3 rows" in caplog.text


def test_seed_data_holds_no_compressed_files():
    """.gitattributes marks seed_data/** as text with eol=lf, so git rewrites line endings inside any binary file kept
    there. That is how the old skill_name_vectors .gz broke (its row 94 came out 2049 characters long)."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[3] / "seed_data"
    if not root.is_dir():
        pytest.skip("no seed_data checkout here")
    binary = [p for p in root.rglob("*") if p.suffix in {".gz", ".zip", ".npy", ".npz", ".pkl", ".parquet", ".bin"}]
    assert binary == []
