"""T167: notebook storage is private to a student and cannot write proof or plans."""

from concurrent.futures import ThreadPoolExecutor

import pytest


NOTE = {"kind": "own words", "author": "student", "content": {"text": "A synthetic study note"}}


@pytest.fixture
def notebook_urls(client):
    from prototype.api.engine import world

    owner, other = world().student_ids[:2]
    return f"/api/students/{owner}/notebook", f"/api/students/{other}/notebook"


def _save(client, url, **changes):
    response = client.post(url, json={**NOTE, **changes})
    assert response.status_code == 200, response.text
    return response.json()


def _get(client, url):
    response = client.get(url)
    assert response.status_code == 200, response.text
    return response.json()


def test_latest_blocks_and_version_history(client, notebook_urls):
    url, _ = notebook_urls
    first = _save(client, url)
    second = _save(client, url, kind="scene", source_id="synthetic-scene", skill_id="synthetic-skill",
                   author="verbatim", content={"component": "Tree", "props": {"keys": [2, 1, 3]}})
    revised = _save(client, url, block_id=first["block_id"], content={"text": "A revised study note"})

    assert revised["block_id"] == first["block_id"]
    assert (first["version"], revised["version"]) == (1, 2)
    assert first["content"] == NOTE["content"]
    assert second["content"]["props"]["keys"] == [2, 1, 3]
    assert (second["source_id"], second["skill_id"]) == ("synthetic-scene", "synthetic-skill")
    blocks = [block for block in _get(client, url) if block["block_id"] in {first["block_id"], second["block_id"]}]
    assert blocks == [revised, second]
    assert _get(client, f"{url}/{first['block_id']}/versions") == [first, revised]


def test_history_lists_every_version_and_delete_removes_one_block(client, notebook_urls):
    mine, other = notebook_urls
    first = _save(client, mine)
    _save(client, mine, block_id=first["block_id"], content={"text": "edited"})
    keep = _save(client, mine)
    assert [r["version"] for r in _get(client, f"{mine}/history")] == [1, 2, 1]
    assert client.delete(f"{other}/{first['block_id']}").status_code == 404
    assert client.delete(f"{mine}/{first['block_id']}").status_code == 200
    assert client.delete(f"{mine}/{first['block_id']}").status_code == 404
    assert [r["block_id"] for r in _get(client, mine)] == [keep["block_id"]]


def test_another_student_cannot_read_or_append_to_a_block(client, notebook_urls):
    owner_url, other_url = notebook_urls
    block = _save(client, owner_url)
    block_id = block["block_id"]

    assert block_id not in {row["block_id"] for row in _get(client, other_url)}
    assert client.get(f"{other_url}/{block_id}/versions").status_code == 404
    assert client.post(other_url, json={**NOTE, "block_id": block_id}).status_code == 404
    assert _get(client, f"{owner_url}/{block_id}/versions") == [block]
    assert client.get("/api/students/nonexistent-notebook-student/notebook").status_code == 404


def test_concurrent_saves_keep_every_version(client, notebook_urls):
    url, _ = notebook_urls
    block_id = _save(client, url)["block_id"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        changes = list(pool.map(lambda text: _save(client, url, block_id=block_id, content={"text": text}),
                                ("First concurrent edit", "Second concurrent edit")))

    history = _get(client, f"{url}/{block_id}/versions")
    assert [row["version"] for row in history] == [1, 2, 3]
    assert history[1:] == sorted(changes, key=lambda row: row["version"])


def test_forget_all_keeps_notebook_by_default_while_clearing_memories(client, notebook_urls):
    owner_url, _ = notebook_urls
    block = _save(client, owner_url)
    _save(client, owner_url, block_id=block["block_id"], content={"text": "New version of private note"})
    history_url = f"{owner_url}/{block['block_id']}/versions"
    before_blocks = _get(client, owner_url)
    before_history = _get(client, history_url)
    sid = owner_url.split("/")[3]
    created = client.post(f"/api/students/{sid}/memory", json={"type": "learning", "description": "Likes short steps."})
    assert created.status_code == 200, created.text

    response = client.post(owner_url.removesuffix("/notebook") + "/memory/forget-all")

    assert response.status_code == 200, response.text
    assert client.get(f"/api/students/{sid}/memory").json()["active"] == []
    assert _get(client, owner_url) == before_blocks
    assert _get(client, history_url) == before_history


def test_forget_all_deletes_every_version_when_requested(client, notebook_urls):
    from prototype.api import db

    owner_url, other_url = notebook_urls
    owner = _save(client, owner_url)
    _save(client, owner_url, block_id=owner["block_id"], content={"text": "New version of private note"})
    other = _save(client, other_url)

    response = client.post(owner_url.removesuffix("/notebook") + "/memory/forget-all",
                           params={"include_notebook": "true"})
    assert response.status_code == 200, response.text
    assert _get(client, owner_url) == []
    assert client.get(f"{owner_url}/{owner['block_id']}/versions").status_code == 404
    assert _get(client, f"{other_url}/{other['block_id']}/versions") == [other]
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_notebook_versions WHERE block_id=%s", (owner["block_id"],))
        assert cur.fetchone()["n"] == 0


def test_notebook_never_writes_evidence_skill_state_or_plans(client, notebook_urls):
    from prototype.api import db
    from prototype.api.engine2 import events_v2, store

    url, _ = notebook_urls
    sid = url.split("/")[3]
    with store.connect() as conn:
        store.migrate(conn)
    with db.cursor() as cur:
        cur.execute(events_v2.SCHEMA)

    engine_tables = (("evidence_log", "event_id"), ("student_skill_state", "skill_id"), ("plan_versions", "version"))
    shadow_tables = (("answer_log", "id"), ("attempt_events", "id"), ("topic_state", "skill_id"), ("unit_state", "unit_id"))
    tables = [(f"engine.{name}", order) for name, order in engine_tables]
    # Only this test reads the shadow tables. The notebook route must never query them.
    shadow_prefix = "p2"
    tables.extend((f"{shadow_prefix}_{name}", order) for name, order in shadow_tables)

    def snapshot():
        with db.cursor() as cur:
            result = {}
            for table, order in tables:
                cur.execute(f"SELECT * FROM {table} WHERE student_id=%s ORDER BY {order}", (sid,))
                result[table] = cur.fetchall()
            return result

    before = snapshot()
    assert before["engine.student_skill_state"] and before["engine.plan_versions"]
    note = _save(client, url)
    saved_question = _save(client, url, kind="question", author="verbatim", source_id="synthetic-item",
                           content={"prompt": "What is 2 + 2?", "student_answer": "5", "correct_answer": "4"})
    assert note in _get(client, url)
    assert saved_question in _get(client, url)
    history = _get(client, f"{url}/{saved_question['block_id']}/versions")
    assert history[0]["content"]["correct_answer"] == "4"

    assert snapshot() == before



def test_notebook_storage_isolation_guard():
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    allowed = {
        "prototype/api/notebook.py",
        "prototype/api/forget.py",
        "prototype/api/db.py",
        "prototype/api/main.py",
    }
    module_refs = (
        "p1_notebook_versions",
        "prototype.api.notebook",
        "from prototype.api import notebook",
        "import notebook",
    )
    violations = []
    for tree in ("prototype/api", "experiments/prototype_1_3", "app"):
        for path in (root / tree).rglob("*.py"):
            relative = path.relative_to(root).as_posix()
            if relative in allowed or "/tests/" in f"/{relative}/":
                continue
            text = path.read_text(encoding="utf-8")
            if any(marker in text for marker in module_refs):
                violations.append(relative)

    assert violations == []
