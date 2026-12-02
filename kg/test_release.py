"""build.py --release (PRD v2 04f §5): the manifest is a pure function of seed_data/kg."""
import json

import release


def test_manifest_is_stable_and_matches_the_latest_release():
    a, b = release.manifest(1), release.manifest(1)
    assert a == b
    n, last = release.latest()
    assert last, "run build.py --release after exporting the seeds"
    assert json.loads(last.read_text(encoding="utf-8"))["bank_sha"] == a["bank_sha"], "seeds changed: run build.py --release"


def test_source_metadata_changes_the_bank_sha(tmp_path):
    folder = tmp_path / "cs"
    folder.mkdir()
    sources = folder / "kg_question_sources.json"
    sources.write_text('[{"question_id":"q1","year":2020}]', encoding="utf-8")
    original = release.bank_sha(["cs"], tmp_path)
    sources.write_text('[{"question_id":"q1","year":2021}]', encoding="utf-8")
    assert release.bank_sha(["cs"], tmp_path) != original


def test_tiers_follow_the_gates():
    m = release.manifest(1)
    total = sum(r["items"] for g in m["counts"].values() for r in g)
    assert sum(m["tiers"].values()) == total == sum(m["gates"]["G1"].values())
    assert m["tiers"]["machine-checked"] <= m["gates"]["G1"]["pass"]
    assert all(r["tier"] == "proposed" for g in m["counts"].values() for r in g if r["format"] not in release.OBJECTIVE)
    assert all(0 <= x["share"] <= 1 for x in m["go_no_go"]["goals"])


def test_disputed_keys_are_listed_in_the_manifest_and_stamped_as_unservable():
    from unittest.mock import MagicMock

    import load_pg

    manifest = release.manifest(39)
    quarantined = release.g3_serving_quarantine()
    assert len(quarantined) == 9
    assert quarantined <= set(manifest["g3_receipts"]["quarantined_item_ids"])

    conn = MagicMock()
    load_pg.stamp(conn, load_pg.SEED_ORDER)
    updates = conn.cursor.return_value.__enter__.return_value.executemany.call_args.args[1]
    assert {row[4]: row[:2] for row in updates if row[4] in quarantined} == dict.fromkeys(
        quarantined, ("proposed", True)
    )


def test_bands_frozen_when_items_are_added(monkeypatch):
    """R-133: adding 100 items does not move any existing item's band in that version."""
    import load_pg
    monkeypatch.delenv("FUNDA_REBAND", raising=False)
    _, last = release.latest()
    bands = json.loads(last.read_text(encoding="utf-8"))["bands"]
    old = dict(list(bands.items())[:500])
    raw = {k: v for k, v in old.items()}  # any raw scores: frozen ids ignore them
    before = load_pg.frozen_ranks(raw)
    raw.update({f"new_{i}": 1 + i % 16 for i in range(100)})  # 100 new items, mostly easier or harder
    after = load_pg.frozen_ranks(raw)
    assert {k: after[k] for k in old} == {k: before[k] for k in old} == old
    assert all(1 <= after[f"new_{i}"] <= 10 for i in range(100))
    assert load_pg.frozen_ranks({}, include_unrated=True) == bands
