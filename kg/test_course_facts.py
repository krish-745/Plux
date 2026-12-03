import json
from pathlib import Path

import pytest

from kg.course_facts import fact, is_known

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "seed_data" / "kg"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


@pytest.fixture(scope="module")
def catalogue():
    return {
        row["course_code"]: (path.parent.name, row)
        for path in SEED.glob("*/kg_courses.json")
        for row in read(path)
    }


@pytest.fixture(scope="module")
def facts():
    rows = read(SEED.parent / "course_facts.json")
    by_code = {row["course_code"]: row for row in rows}
    assert len(rows) == len(by_code)
    return by_code


def test_semester_offer_includes_basis():
    assert fact("CSX06", "semester_offered") == {
        "value": "Odd",
        "basis": "derived from curriculum semester",
    }


def test_prerequisites_include_requirements_owned_by_a_shared_course():
    assert fact("CSX07", "prerequisites") == {
        "value": ["CSX02", "EEX02"],
        "basis": "derived from skill prerequisites",
    }


def test_unpublished_fields_for_every_internal_course(catalogue):
    for code, (_, row) in catalogue.items():
        if row["course_type"] != "External":
            assert fact(code, "delivery_mode") == "not published", code
            assert fact(code, "effective_date") == "not published", code


def test_unknown_course_is_distinct_from_an_unpublished_fact():
    with pytest.raises(KeyError, match="unknown course"):
        fact("NOPE999", "anything")


def test_catalogue_accepts_every_packaged_code_and_rejects_unknown(catalogue):
    assert {graph for graph, _ in catalogue.values()} == {"common", "cs", "design", "econ", "founder", "me"}
    assert all(is_known(code) for code in catalogue)
    assert not is_known("NOPE999")


def test_alias_must_resolve_to_a_catalogue_code():
    case = {"synthetic": True, "aliases": {"TEST-ALIAS": "CSX06", "TEST-BROKEN-ALIAS": "NOPE999"}}
    aliases = case["aliases"]
    assert is_known("TEST-ALIAS", aliases=aliases)
    assert not is_known("TEST-BROKEN-ALIAS", aliases=aliases)
    assert fact("TEST-ALIAS", "semester_offered", aliases=aliases) == fact("CSX06", "semester_offered")


def test_fact_rows_have_registry_ids_and_fact_bases(catalogue, facts):
    internal_codes = {code for code, (_, row) in catalogue.items() if row["course_type"] != "External"}
    assert facts.keys() == internal_codes
    registries = {
        path.parent.name: read(path) for path in (ROOT / "kg").glob("*/sources.json")
    }
    for code, row in facts.items():
        graph, course = catalogue[code]
        assert isinstance(row["registry_source_ids"], list)
        assert row["registry_source_ids"] == sorted({
            source["id"] for source in registries.get(graph, []) if source["course_id"] == course["id"]
        })
        assert "synthetic" not in row
        assert set(row) == {
            "course_code", "semester", "semester_offered", "delivery_mode", "effective_date",
            "prerequisites", "registry_source_ids", "basis",
        }
        assert row["semester"] == course["semester"]
        assert type(row["semester"]) is int and row["semester"] > 0
        assert row["semester_offered"] == ("Odd" if row["semester"] % 2 else "Even")
        assert row["delivery_mode"] == row["effective_date"] == "not published"
        published = {
            field for field, value in row.items()
            if field not in {"course_code", "registry_source_ids", "basis"} and value != "not published"
        }
        assert set(row["basis"]) == published
        assert all(isinstance(basis, str) and basis.strip() for basis in row["basis"].values())
        prerequisites = row["prerequisites"]
        if prerequisites != "not published":
            assert isinstance(prerequisites, list) and prerequisites == sorted(set(prerequisites))
            assert prerequisites
            assert row["basis"]["prerequisites"] == "derived from skill prerequisites"
            assert all(facts[other]["semester"] < row["semester"] for other in prerequisites)


def test_seed_is_reproducible():
    from kg.build_course_facts import render_course_facts

    assert (SEED.parent / "course_facts.json").read_bytes() == render_course_facts().encode("utf-8")
