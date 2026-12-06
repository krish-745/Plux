"""build.py --release (PRD v2 04f §5): the manifest is a pure function of seed_data/kg."""
import json
import tempfile
from pathlib import Path

import pytest

import release


def test_manifest_is_stable_and_matches_the_latest_release():
    a, b = release.manifest(1), release.manifest(1)
    assert a == b
    n, last = release.latest()
    assert last, "run build.py --release after exporting the seeds"
    assert json.loads(last.read_text(encoding="utf-8"))["bank_sha"] == a["bank_sha"], "seeds changed: run build.py --release"


def test_manifest_covers_released_families_and_preserves_the_priority_hold():
    manifest = release.manifest(1)
    receipts = manifest["family_gate_receipts"]
    files = {p.stem: p for p in (release.ROOT / "bank" / "out").glob("*.jsonl")}
    held_policy = json.loads((release.HERE / "gates" / "held_generated_items.json").read_text(encoding="utf-8"))
    held_ids = set(held_policy["ids"])
    shipped_ids = manifest["bands"].keys()
    g4_ids = release.g4_receipts().keys()
    assert receipts.keys() == files.keys()
    assert held_ids.isdisjoint(shipped_ids)
    for family, path in files.items():
        pinned = {json.loads(line)["id"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}
        receipt = receipts[family]
        assert receipt["commit"]
        assert receipt["released_items"] == len(pinned & shipped_ids)
        assert pinned - shipped_ids == (held_ids if family == held_policy["family"] else set())
        assert receipt.get("held_items", 0) == len(pinned - shipped_ids)
        if family.startswith("quick_"):
            assert receipt["code_key_receipts"] == len(pinned & g4_ids)


def test_source_metadata_changes_the_bank_sha(tmp_path):
    folder = tmp_path / "cs"
    folder.mkdir()
    sources = folder / "kg_question_sources.json"
    sources.write_text('[{"question_id":"q1","year":2020}]', encoding="utf-8")
    original = release.bank_sha(["cs"], tmp_path)
    sources.write_text('[{"question_id":"q1","year":2021}]', encoding="utf-8")
    assert release.bank_sha(["cs"], tmp_path) != original


def test_bank_sha_is_the_same_on_windows_and_posix(tmp_path, monkeypatch):
    import pathlib

    original = release.bank_sha([], tmp_path)
    other = pathlib.PureWindowsPath if release.ROOT.__class__.__name__ == "PosixPath" else pathlib.PurePosixPath
    relative_to = type(release.ROOT).relative_to
    monkeypatch.setattr(type(release.ROOT), "relative_to", lambda self, *a: other(relative_to(self, *a).as_posix()))
    assert release.bank_sha([], tmp_path) == original


def test_tiers_follow_the_gates():
    m = release.manifest(1)
    total = sum(r["items"] for g in m["counts"].values() for r in g)
    assert sum(m["tiers"].values()) == total == sum(m["gates"]["G1"].values())
    assert m["tiers"]["machine-checked"] <= m["gates"]["G1"]["pass"]
    assert all(r["tier"] == "proposed" for g in m["counts"].values() for r in g if r["format"] not in release.OBJECTIVE)
    assert all(0 <= x["share"] <= 1 for x in m["go_no_go"]["goals"])


@pytest.mark.parametrize(("key", "has_receipt", "tier"), [
    ("A", True, "machine-checked"),
    ("B", True, "proposed"),
    ("A", False, "proposed"),
])
def test_g4_requires_independent_evidence_matching_the_packaged_key(tmp_path, monkeypatch, key, has_receipt, tier):
    from keygates import prompt_fingerprint

    question = {"id": "g_example_1", "kind": "question", "source": "generated", "format": "mcq",
                "question_text": "What is 2 + 2?", "stem_id": None}
    answer = {"question_id": question["id"], "answer": key, "options": ["4", "5", "6", "7"]}
    independent = prompt_fingerprint(question, {**answer, "answer": "A"}, None)
    receipts = {question["id"]: independent} if has_receipt else {}
    monkeypatch.setattr(release, "g4_receipts", lambda: receipts)
    tables = {
        "kg_questions": [question],
        "kg_answers": [answer],
        "kg_answer_grading": [{"question_id": question["id"], "checked_by": "python+independent_formula"}],
    }
    seed = tmp_path / "cs"
    seed.mkdir()
    for table, rows in tables.items():
        (seed / f"{table}.json").write_text(json.dumps(rows), encoding="utf-8")

    [(q, failures, g4, g3, actual)] = release.judge("cs", tmp_path)
    assert q == question
    assert failures == []
    assert not g3
    assert g4 == (tier == "machine-checked")
    assert actual == tier


def test_goal_coverage_counts_questions_owned_by_common(tmp_path, monkeypatch):
    for graph in ("common", "cs", "design"):
        (tmp_path / graph).mkdir()
    common_questions = [
        {"id": f"q{i}", "source": "generated", "format": "numeric", "question_text": "q", "stem_id": None}
        for i in range(3)
    ]
    tables = {
        ("common", "kg_questions"): common_questions,
        ("common", "kg_edges"): [{"type": "tests", "src": q["id"], "dst": "shared"} for q in common_questions],
        ("cs", "kg_goals"): [{"id": "cs_goal"}],
        ("cs", "kg_edges"): [{"type": "needs", "src": "cs_goal", "dst": "shared", "w": 1}],
        ("design", "kg_goals"): [{"id": "design_goal"}],
        ("design", "kg_edges"): [{"type": "needs", "src": "design_goal", "dst": "shared", "w": 1}],
    }
    monkeypatch.setattr(release, "SEED", tmp_path)
    monkeypatch.setattr(release, "read", lambda graph, table: tables.get((graph, table), []))
    monkeypatch.setattr(release, "judge", lambda graph: (
        (q, [], True, False, "machine-checked") for q in tables.get((graph, "kg_questions"), [])
    ))
    goals = release.manifest(1)["go_no_go"]["goals"]
    assert {goal["goal"]: goal["units_with_3_machine_checked"] for goal in goals} == {
        "cs_goal": 1, "design_goal": 0,
    }


def test_disputed_keys_are_listed_in_the_manifest_and_stamped_as_unservable():
    from unittest.mock import MagicMock

    import load_pg

    version, _ = release.latest()
    manifest = release.manifest(version)
    quarantined = release.g3_serving_quarantine()
    previous_receipts = json.loads((release.HERE / "gates" / "t123_objective_keys.json").read_text())
    previous_disputes = {item for item, record in previous_receipts["items"].items()
                         if record["status"] == "key_disputed"}
    assert len(previous_disputes) == 9
    assert quarantined == previous_disputes | {"q_csx26_mse2024_ed2f59_3_b"}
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


def test_question_source_identity_is_part_of_bank_fingerprint():
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
        temp_path = Path(temp)
        seed = temp_path / "seed"
        graph = seed / "cs"
        graph.mkdir(parents=True)
        for name in (*release.BANK_FILES, *release.GRAPH_FILES):
            (graph / f"{name}.json").write_text("[]\n", encoding="utf-8")

        bank_before = release.bank_sha(["cs"], seed=seed)
        graph_before = release.graph_sha(["cs"], seed=seed)

        (graph / "kg_question_sources.json").write_text(
            '[{"question_id":"q1","sha256":"' + "a" * 64 + '"}]\n', encoding="utf-8"
        )
        assert release.bank_sha(["cs"], seed=seed) != bank_before
        assert release.graph_sha(["cs"], seed=seed) == graph_before


def test_bank_sha_is_independent_of_graph_argument_order():
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
        seed = Path(temp) / "seed"
        for graph, question_id in (("cs", "q_cs"), ("common", "q_common")):
            folder = seed / graph
            folder.mkdir(parents=True)
            (folder / "kg_questions.json").write_text(
                json.dumps([{"id": question_id, "kind": "question"}]) + "\n", encoding="utf-8"
            )

        assert (
            release.bank_sha(["cs", "common"], seed=seed)
            == release.bank_sha(["common", "cs"], seed=seed)
        )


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
