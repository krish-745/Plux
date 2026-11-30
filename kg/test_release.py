"""build.py --release (PRD v2 04f §5): the manifest is a pure function of seed_data/kg."""
import json

import release


def test_manifest_is_stable_and_matches_the_latest_release():
    a, b = release.manifest(1), release.manifest(1)
    assert a == b
    n, last = release.latest()
    assert last, "run build.py --release after exporting the seeds"
    assert json.loads(last.read_text(encoding="utf-8"))["bank_sha"] == a["bank_sha"], "seeds changed: run build.py --release"


def test_tiers_follow_the_gates():
    m = release.manifest(1)
    total = sum(r["items"] for g in m["counts"].values() for r in g)
    assert sum(m["tiers"].values()) == total == sum(m["gates"]["G1"].values())
    assert m["tiers"]["machine-checked"] <= m["gates"]["G1"]["pass"]
    assert all(r["tier"] == "proposed" for g in m["counts"].values() for r in g if r["format"] not in release.OBJECTIVE)
    assert all(0 <= x["share"] <= 1 for x in m["go_no_go"]["goals"])
