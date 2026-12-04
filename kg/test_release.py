"""build.py --release (PRD v2 04f §5): the manifest is a pure function of seed_data/kg."""
import json
import tempfile
from pathlib import Path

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


def test_graph_only_seed_change_changes_graph_sha_not_bank_sha():
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
        temp_path = Path(temp)
        seed = temp_path / "seed"
        graph = seed / "cs"
        graph.mkdir(parents=True)
        for name in (*release.BANK_FILES, *release.GRAPH_FILES):
            (graph / f"{name}.json").write_text("[]\n", encoding="utf-8")

        bank_before = release.bank_sha(["cs"], seed=seed)
        graph_before = release.graph_sha(["cs"], seed=seed)

        (graph / "kg_edges.json").write_text(
            '[{"src":"skill_a","dst":"skill_b","type":"requires","w":1.0}]\n', encoding="utf-8"
        )
        assert release.bank_sha(["cs"], seed=seed) == bank_before
        assert release.graph_sha(["cs"], seed=seed) != graph_before


def test_summary_only_review_metadata_change_changes_graph_sha_not_bank_sha():
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
        temp_path = Path(temp)
        seed = temp_path / "seed"
        graph = seed / "cs"
        graph.mkdir(parents=True)
        for name in (*release.BANK_FILES, *release.GRAPH_FILES):
            (graph / f"{name}.json").write_text("[]\n", encoding="utf-8")
        summary_file = temp_path / "summaries.jsonl"
        summary_file.write_text(
            '{"id":"skill_a","summary":"A summary.","status":"proposed","by":""}\n', encoding="utf-8"
        )

        bank_before = release.bank_sha(["cs"], seed=seed)
        graph_before = release.graph_sha(["cs"], seed=seed, summary_file=summary_file)
        summary_file.write_text(
            '{"id":"skill_a","summary":"A summary.","status":"approved","by":"tech-pm"}\n',
            encoding="utf-8",
        )

        assert release.bank_sha(["cs"], seed=seed) == bank_before
        assert release.graph_sha(["cs"], seed=seed, summary_file=summary_file) != graph_before


def test_write_cuts_on_graph_sha_change_and_is_idempotent(monkeypatch):
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
        temp_path = Path(temp)
        output = temp_path / "releases"
        output.mkdir()
        previous = {"bank_sha": "same-bank", "graph_sha": "old-graph"}
        (output / "bank_v1.json").write_text(json.dumps(previous), encoding="utf-8")
        current = {"bank_sha": "same-bank", "graph_sha": "new-graph", "tiers": {}, "gates": {},
                   "go_no_go": {"goals": []}}
        monkeypatch.setattr(release, "OUT", output)
        monkeypatch.setattr(release, "ROOT", temp_path)
        monkeypatch.setattr(release, "manifest", lambda version: {**current, "version": f"bank v{version}"})

        release.write()
        second = json.loads((output / "bank_v2.json").read_text(encoding="utf-8"))
        assert second["bank_sha"] == previous["bank_sha"]
        assert second["graph_sha"] == current["graph_sha"]

        release.write()
        assert sorted(path.name for path in output.glob("bank_v*.json")) == ["bank_v1.json", "bank_v2.json"]
