"""T267 B2, B3, B5: whole-notebook restore, mixes and search stay private, append-only and student-scoped."""

import pytest


def _note(text, **changes):
    return {"kind": "own words", "author": "student", "skill_id": "Heaps", "content": {"text": text, "home": "ds"}, **changes}


@pytest.fixture
def urls(client):
    from prototype.api.engine import world

    owner, other = world().student_ids[-2:]  # the session shares one database: start these two from an empty notebook
    urls = f"/api/students/{owner}/notebook", f"/api/students/{other}/notebook"
    for url in urls:
        for block in client.get(url).json():
            client.delete(f"{url}/{block['block_id']}")
        for mix in client.get(f"{url}/mixes").json():
            client.delete(f"{url}/mixes/{mix['id']}")
    return urls


def _ok(response):
    assert response.status_code in (200, 201), response.text
    return response.json()


def test_restore_appends_a_version_and_removes_later_blocks(client, urls):
    url, other = urls
    first = _ok(client.post(url, json=_note("heapify is bottom-up")))  # history 1
    _ok(client.post(url, json=_note("heapify is O(n)", block_id=first["block_id"])))  # history 2
    later = _ok(client.post(url, json=_note("a later block")))  # history 3

    start = len(_ok(client.get(f"{url}/history")))  # everything before this test's rows is shared state
    assert client.post(f"{url}/restore", json={"to_version": start + 5}).status_code == 404
    assert client.post(f"{url}/restore", json={"to_version": 0}).status_code == 422
    assert client.post(f"{url}/restore", json={"to_version": 1, "x": 1}).status_code == 422
    assert client.post(f"{other}/restore", json={"to_version": 1}).status_code == 404  # its own empty history

    n = start - 2  # the position of `first` v1 in History
    out = _ok(client.post(f"{url}/restore", json={"to_version": n}))
    assert out["removed"] == [later["block_id"]]
    assert [(r["block_id"], r["version"]) for r in out["restored"]] == [(first["block_id"], 3)]
    assert out["restored"][0]["content"]["text"] == "heapify is bottom-up"
    assert [r["version"] for r in _ok(client.get(f"{url}/{first['block_id']}/versions"))] == [1, 2, 3]
    assert later["block_id"] not in {b["block_id"] for b in _ok(client.get(url))}


def test_mixes_are_membership_only_unique_and_private(client, urls):
    url, other = urls
    made = _ok(client.post(f"{url}/mixes", json={"of": ["ds", "os"]}))
    assert (made["kind"], made["of"]) == ("mix", ["ds", "os"])
    assert client.post(f"{url}/mixes", json={"of": ["os", "ds"]}).status_code == 409
    assert client.post(f"{url}/mixes", json={"of": ["ds"]}).status_code == 422
    assert client.post(f"{url}/mixes", json={"of": ["ds", "ds"]}).status_code == 422
    assert [m["id"] for m in _ok(client.get(f"{url}/mixes"))] == [made["id"]]
    assert _ok(client.get(f"{other}/mixes")) == []
    assert client.delete(f"{other}/mixes/{made['id']}").status_code == 404
    assert client.delete(f"{url}/mixes/{made['id']}").status_code == 200
    assert _ok(client.get(f"{url}/mixes")) == []


def test_search_matches_own_blocks_with_filters_and_mix_scope(client, urls):
    url, other = urls
    ds = _ok(client.post(url, json=_note("zyzzyva heaps note", source_id="src-1")))
    _ok(client.post(url, json=_note("zyzzyva os note", content={"text": "zyzzyva os note", "home": "os"}, skill_id="Paging")))
    _ok(client.post(other, json=_note("zyzzyva of someone else")))

    def find(**params):
        return _ok(client.get(f"{url}/search", params=params))["results"]

    assert len(find(q="zyzzyva")) == 2
    assert find(q="z") == []
    assert [r["block_id"] for r in find(q="ZYZZYVA", skill="Heaps")] == [ds["block_id"]]
    assert [r["block_id"] for r in find(q="zyzzyva", source="src-1")] == [ds["block_id"]]
    assert [r["book"] for r in find(q="zyzzyva", book="os")] == ["os"]
    hit = find(q="zyzzyva", book="ds")[0]
    assert set(hit) == {"block_id", "version", "kind", "skill_id", "book", "snippet", "source_id"}
    assert find(q="100%_") == []  # wildcards are matched literally
    mix = _ok(client.post(f"{url}/mixes", json={"of": ["ds", "os"]}))
    assert len(find(q="zyzzyva", book=mix["id"])) == 2
