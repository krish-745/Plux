from copy import deepcopy
from datetime import date
from itertools import permutations
import runpy

import pytest

from kg import release as bank_release
from kg.packs.build import (
    HERE, MAP, NOTE_GROUPS, RUBRIC_ONLY_ASSET_PATHS, build_packs, front_matter, note_catalogue,
    read_json, read_yaml, validate_pack,
)


@pytest.fixture(scope="module")
def source_map():
    return read_yaml(MAP)


@pytest.fixture(scope="module")
def packs():
    return build_packs()


def test_tracked_packs_rebuild_and_cover_the_frozen_cards(packs):
    assert set(packs) == {"quant", "designer", "founder", "upsc", "ms", "gate"}
    assert sum(len(pack["cards"]) for pack in packs.values()) == 42
    for goal, pack in packs.items():
        assert read_json(HERE / f"{goal}.json") == pack
        assert pack["labels"]["labelled_by"] is None
        assert all(card["labelled_by"] is None for card in pack["cards"].values())


def test_tracked_packs_bind_to_the_active_bank_release():
    version, manifest_path = bank_release.latest()
    manifest = read_json(manifest_path)
    for goal in ("quant", "designer", "founder", "upsc", "ms", "gate"):
        pack = read_json(HERE / f"{goal}.json")
        assert pack["bank_version"] == version, goal
        assert pack["bank_sha"] == manifest["bank_sha"], goal


def test_rejects_unlisted_source_licence(packs, source_map):
    pack = deepcopy(packs["quant"])
    next(iter(pack["sources"].values()))["licence"] = "All rights reserved"
    with pytest.raises(ValueError, match="licence is not allowed"):
        validate_pack(pack, source_map)


@pytest.mark.parametrize(("goal", "key"), [
    ("upsc", "upsc_question_papers"), ("gate", "gate_official_papers"), ("upsc", "nios_material"),
])
def test_link_only_source_cannot_be_redistributed(packs, source_map, goal, key):
    pack = deepcopy(packs[goal])
    pack["links"][key]["redistributed"] = True
    with pytest.raises(ValueError, match="link-only"):
        validate_pack(pack, source_map)
    pack = deepcopy(packs[goal])
    allowed = next(iter(pack["sources"].values()))
    pack["sources"]["relabelled"] = {**allowed, "map_key": key}
    with pytest.raises(ValueError, match="link-only source cannot enter"):
        validate_pack(pack, source_map)


def test_external_source_metadata_is_verbatim(packs, source_map):
    pack = deepcopy(packs["quant"])
    source = next(row for row in pack["sources"].values() if row["kind"] == "resource")
    source["licence"] = "CC BY 4.0" if source["licence"] != "CC BY 4.0" else "CC BY 2.5 CA"
    with pytest.raises(ValueError, match="metadata differs"):
        validate_pack(pack, source_map)


def test_studio_prove_pointers_resolve_to_existing_assets(packs):
    for pack in packs.values():
        for card in pack["cards"].values():
            if card["prove"]["status"] != "covered":
                continue
            studio_skills = set()
            for source_id in card["prove"]["sources"]:
                source = pack["sources"][source_id]
                if source["kind"] != "studio_code_asset":
                    continue
                rows = read_json(HERE.parents[1] / source["path"])
                assert source["asset_id"] in {row["id"] for row in rows}
                row = next(row for row in rows if row["id"] == source["asset_id"])
                assert source["skill_ids"] == sorted(row["skill_ids"])
                assert source.get("goal_ids") == row.get("goal_ids")
                studio_skills.update(source["skill_ids"])
            if studio_skills:
                assert card["prove"]["skill_ids"]
                assert set(card["prove"]["skill_ids"]) <= studio_skills


def test_rubric_only_asset_is_never_a_prove_source(packs, source_map):
    for pack in packs.values():
        for card in pack["cards"].values():
            if card["prove"]["status"] == "covered":
                assert all(
                    pack["sources"][source_id]["path"] not in RUBRIC_ONLY_ASSET_PATHS
                    for source_id in card["prove"]["sources"]
                )
    pack = deepcopy(packs["founder"])
    pitch_source = next(
        key for key, source in pack["sources"].items()
        if source["path"] == "bank/scripts/pitch/panel.json"
    )
    pack["cards"]["pitching"]["prove"] = {"status": "covered", "sources": [pitch_source]}
    with pytest.raises(ValueError, match="rubric-only asset cannot be a prove source"):
        validate_pack(pack, source_map)


@pytest.mark.parametrize(("goal", "card", "groups", "gate"), [
    ("designer", "framing_a_problem", {"design_framing", "framing_cases"}, "STU-03"),
    ("upsc", "u_gs_prelims", {"gs_prelims"}, None),
])
def test_t179_code_checks_are_scoped_to_the_assessed_skills(packs, goal, card, groups, gate):
    pack = packs[goal]
    prove = pack["cards"][card]["prove"]
    assert prove["status"] == "covered"
    assert prove["assessment_scope"]
    assert {pack["sources"][source]["asset_group"] for source in prove["sources"]} == groups
    if gate:
        assert prove["human_gate"].startswith(gate)


@pytest.mark.parametrize(("goal", "card", "group"), [
    ("upsc", "u_mains_writing", "mains_writing"),
    ("ms", "h_research_and_sop", "sop_structure"),
])
def test_rubric_gated_writing_assets_are_practice_only(packs, source_map, goal, card, group):
    pack = deepcopy(packs[goal])
    prove = pack["cards"][card]["prove"]
    assert prove["status"] == "deferred"
    assert prove["human_gate"].startswith("STU-03 κ-gated")
    assert prove["assessment_scope"]
    writing_sources = [
        source_id for source_id in prove["practice_sources"]
        if pack["sources"][source_id].get("asset_group") == group
    ]
    assert len(writing_sources) == 2
    for source_id in writing_sources:
        assert pack["sources"][source_id]["kind"] == "studio_practice_asset"
        pack["cards"][card]["prove"] = {"status": "covered", "sources": [source_id]}
        with pytest.raises(ValueError, match="rubric-only asset cannot be a prove source"):
            validate_pack(pack, source_map)

    source_id = writing_sources[0]
    pack["cards"][card]["prove"] = {"status": "covered", "sources": [source_id]}
    source = pack["sources"][source_id]
    source["kind"] = "practice_asset"
    with pytest.raises(ValueError, match="rubric-only asset cannot be a prove source"):
        validate_pack(pack, source_map)

    source["kind"] = "studio_code_asset"
    with pytest.raises(ValueError, match="malformed studio asset metadata"):
        validate_pack(pack, source_map)


@pytest.mark.parametrize(("goal", "card", "gate"), [
    ("designer", "case_study", "STU-03"),
    ("founder", "mock_investor_round", "STU-03"),
    ("founder", "pitching", "STU-03"),
    ("upsc", "u_interview", "STU-03"),
])
def test_t179_deferred_cards_name_the_required_human_gate(packs, goal, card, gate):
    prove = packs[goal]["cards"][card]["prove"]
    assert prove["status"] == "deferred"
    assert prove["human_gate"].startswith(gate)


@pytest.mark.parametrize(("goal", "card", "group", "gate"), [
    ("designer", "design_tool", "design_ranges", "STU-04"),
    ("founder", "first_version", "first_version", "STU-04"),
    ("founder", "framing_a_problem", "framing_cases", "STU-03"),
])
def test_new_studio_proof_has_scoped_code_checks(packs, goal, card, group, gate):
    pack = packs[goal]
    proof = pack["cards"][card]["prove"]
    assert proof["status"] == "covered"
    assert proof["human_gate"].startswith(gate)
    assert proof["assessment_scope"]
    sources = [pack["sources"][source] for source in proof["sources"]
               if pack["sources"][source]["asset_group"] == group]
    assert sources
    assert all(source["goal_ids"] == [f"goal_{goal}"] and source["skill_ids"] for source in sources)
    if card == "design_tool":
        assert any(source["asset_id"] == "design_reusable_control" for source in sources)


@pytest.mark.parametrize("path", sorted((HERE / "notes").glob("*.md")), ids=lambda path: path.stem)
def test_original_note_structure(path):
    meta, body = front_matter(path)
    assert meta["id"] == f"note_{path.stem}"
    assert meta["licence"] == "CC BY 4.0"
    assert meta["title"]
    date.fromisoformat(str(meta["as_of"]))
    headings = ["\n## Worked example\n", "\n## Check yourself\n", "\n### Answers\n"]
    positions = [body.index(heading) for heading in headings]
    assert positions == sorted(positions)
    assert 220 <= len(body.split()) <= 450
    assert "https://" not in body


def test_original_numeric_notes():
    for checker in sorted((HERE / "notes").glob("check_*.py")):
        runpy.run_path(str(checker), run_name="__main__")
    orders = [order for order in permutations("PQR") if order[0] == "Q" and order.index("P") < order.index("R")]
    assert orders == [("Q", "P", "R")]
    order = front_matter(HERE / "notes/csat_ordering_constraints.md")[1]
    assert "A. Q, P, R satisfies both rules" in order
    counts = [(red, 12 - red) for red in range(13) if red == 2 * (12 - red)]
    assert counts == [(8, 4)]
    sufficiency = front_matter(HERE / "notes/csat_sufficiency.md")[1]
    assert "the red count is 8" in sufficiency


def test_note_reconcile_uses_each_map_group(source_map):
    catalogue = note_catalogue()
    expected = {key: int(row["items"].split()[0]) for key, row in source_map["gen"].items() if key.startswith("notes_")}
    assert sum(len(catalogue[key]) for key in NOTE_GROUPS.values()) == 20
    assert {key: len(catalogue[key]) for key in expected} == expected
    assert sum(expected.values()) == 31
    ids = [key for group in catalogue.values() for key in group]
    assert len(ids) == len(set(ids))
