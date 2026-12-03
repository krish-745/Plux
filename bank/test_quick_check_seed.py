import json

import pytest

from bank.common import check_item, item_graph
from bank.scripts.quick_check_seed import seed_rows
from kg import load_pg


def numeric_item(skill, family="quick_noncs_c00"):
    return {
        "id": f"g_{family}_{skill}",
        "family": family,
        "format": "numeric",
        "question_text": "A prototype has two tablet screens and one desktop screen. How many screens does it have?",
        "answer": "3",
        "answer_value": 3,
        "tolerance": 0,
        "solution": "Two tablet screens plus one desktop screen gives three screens.",
        "tests": [{"skill": skill, "w": 1}],
        "difficulty_parts": {"concepts": 1, "length": 1, "insight": 1, "calculation": 1},
        "difficulty_raw": 4,
        "checked_by": "screen_enumeration",
    }


@pytest.mark.parametrize("family", ["quick_noncs_c00", "quick_rest_c00", "quick_fd_c00"])
def test_mixed_quick_family_routes_and_packages_each_item(tmp_path, monkeypatch, family):
    targets = {
        "common": "normal_shear_stress",
        "design": "des_interactive_prototypes",
        "founder": "fnd_market_segmentation",
    }
    items = {graph: numeric_item(skill, family) for graph, skill in targets.items()}
    (tmp_path / f"{family}.jsonl").write_text(
        "".join(json.dumps(item) + "\n" for item in items.values()), encoding="utf-8"
    )
    monkeypatch.setattr(load_pg, "BANK", tmp_path)
    monkeypatch.setattr(load_pg, "hints", lambda: {
        item["id"]: ("Identify the groups.", "Add the counts.") for item in items.values()
    })

    for graph, item in items.items():
        assert not check_item(item)
        assert load_pg.bank_items(graph) == [item]
        rows = seed_rows(graph, load_pg.bank_items(graph), {item["id"]})
        assert all(len(table) == 1 for table in rows.values())
        assert rows["kg_nodes"][0]["graph"] == graph
        assert rows["kg_edges"] == [{"src": item["id"], "dst": targets[graph], "type": "tests", "w": 1}]
    for graph in ("cs", "me", "econ"):
        assert load_pg.bank_items(graph) == []


def test_legacy_quick_check_on_shared_leaf_routes_to_common(tmp_path, monkeypatch):
    shared = numeric_item("normal_shear_stress", "quick_v42_c00")
    cs = numeric_item("page_replacement", "quick_v42_c00")
    (tmp_path / "quick_v42_c00.jsonl").write_text(
        "".join(json.dumps(item) + "\n" for item in (shared, cs)), encoding="utf-8"
    )
    monkeypatch.setattr(load_pg, "BANK", tmp_path)

    assert load_pg.bank_items("common") == [shared]
    assert load_pg.bank_items("cs") == [cs]
    assert load_pg.bank_items("cs", include_common=True) == [shared, cs]


def test_mixed_quick_item_rejects_cross_graph_targets():
    item = numeric_item("des_interactive_prototypes")
    item["tests"] = [
        {"skill": "des_interactive_prototypes", "w": 0.5},
        {"skill": "fnd_market_segmentation", "w": 0.5},
    ]
    error = "tests must target leaf skills in a single graph"
    assert check_item(item) == [error]
    with pytest.raises(ValueError, match=error):
        item_graph(item)
