"""Parity fixtures (P1-BRIEF §4): the frontend's Zod schema must give the same verdict on the same files."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from prototype.api.board import blocks
from prototype.api.board.gen.catalog import COMPONENT_ADAPTER
from prototype.api.board.gen.compile import COMMAND

FIX = Path(__file__).resolve().parents[1] / "fixtures"


def cases(name: str) -> list[dict]:
    return json.loads((FIX / name).read_text(encoding="utf-8"))


ADAPTERS = {"compose": COMPONENT_ADAPTER, "commands": COMMAND}


@pytest.mark.parametrize("kind", ["compose", "commands"])
def test_valid_fixtures_pass(kind):
    for case in cases(f"{kind}.valid.json"):
        ADAPTERS[kind].validate_python(case["value"])


@pytest.mark.parametrize("kind", ["compose", "commands"])
def test_invalid_fixtures_fail_with_their_rule(kind):
    for case in cases(f"{kind}.invalid.json"):
        with pytest.raises(ValidationError) as err:
            ADAPTERS[kind].validate_python(case["value"])
        if case["rule"] != "schema":
            assert f"{case['rule']}:" in str(err.value), case["name"]


def test_every_rule_and_block_type_is_covered():
    rules = {c["rule"] for c in cases("compose.invalid.json")}
    assert {f"R{i}" for i in range(1, 12)} <= rules
    used = {b["type"] for c in cases("compose.valid.json") for b in c["value"]["blocks"]}
    declared = {m.model_fields["type"].annotation.__args__[0] for m in blocks.Block.__origin__.__args__}
    assert declared <= used
    assert {c["value"]["template"] for c in cases("compose.valid.json")} == set(blocks.TEMPLATE_BLOCKS)


def test_every_valid_compose_lays_out_without_overlap():
    for case in cases("compose.valid.json"):
        out = blocks.layout(COMPONENT_ADAPTER.validate_python(case["value"]), "main")
        assert out["boxes"], case["name"]


def test_text_that_cannot_fit_a_small_slot_is_an_l3_lint():
    data = COMPONENT_ADAPTER.validate_python({"component": "compose", "template": "chain", "blocks": [
        {"type": "node", "id": f"n{i}", "label": "Extraordinarily"} for i in range(6)]})
    with pytest.raises(blocks.LayoutError, match="L3"):
        blocks.layout(data, "a")
