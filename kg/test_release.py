"""build.py --release (PRD v2 04f §5): the manifest is a pure function of seed_data/kg."""
import json

import release

from bank.common import OUT as FAMILY_OUT
from bank.test_families import FAMS


def test_manifest_is_stable_and_matches_the_latest_release():
    a, b = release.manifest(1), release.manifest(1)
    assert a == b
    n, last = release.latest()
    assert last, "run build.py --release after exporting the seeds"
    assert json.loads(last.read_text(encoding="utf-8"))["bank_sha"] == a["bank_sha"], "seeds changed: run build.py --release"


def test_manifest_covers_released_family_items_and_gate_receipts():
    m = release.manifest(1)
    receipts = m["family_gate_receipts"]
    files = {path.stem: path for path in FAMILY_OUT.glob("*.jsonl")}
    generator_families = {family for family, _ in FAMS}
    assert generator_families <= receipts.keys()
    assert files.keys() == receipts.keys()
    for family, path in files.items():
        ids = {json.loads(line)["id"] for line in path.read_text(encoding="utf-8").splitlines()}
        receipt = receipts[family]
        assert ids <= m["bands"].keys()
        assert receipt["released_items"] == len(ids)
        assert receipt["commit"]
        if family in generator_families:
            assert all(receipt[gate] == "pass" for gate in ("seeds_20", "seed_zero", "seeds_1000", "no_network"))


def test_tiers_follow_the_gates():
    m = release.manifest(1)
    total = sum(r["items"] for g in m["counts"].values() for r in g)
    assert sum(m["tiers"].values()) == total == sum(m["gates"]["G1"].values())
    assert m["tiers"]["machine-checked"] <= m["gates"]["G1"]["pass"]
    assert all(r["tier"] == "proposed" for g in m["counts"].values() for r in g if r["format"] not in release.OBJECTIVE)
    assert all(0 <= x["share"] <= 1 for x in m["go_no_go"]["goals"])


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
