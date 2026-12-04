import json

import pytest

from bank.scripts.roleplay import check_probability as cp


def rows():
    return {r["id"]: r for r in json.loads(cp.BRIEFS.read_text(encoding="utf-8")) if r["kind"] == "probability"}


def test_fifteen_briefs():
    assert len(rows()) == 15 == len(cp.CHECKS)


@pytest.mark.parametrize("brief_id", sorted(cp.CHECKS))
def test_answer_checked_by_code(brief_id):
    cp.check(brief_id, rows()[brief_id])


@pytest.mark.parametrize("brief_id", sorted(cp.CHECKS))
def test_answer_triggers_cover_digit_forms_and_scenario_asks(brief_id):
    row = rows()[brief_id]
    exact = cp.CHECKS[brief_id]()[0]
    ans = next(p for p in row["points"] if p["id"] in ("answer", "result", "posterior"))
    trig = ans["triggers"]
    assert all(t == t.lower() for p in row["points"] for t in p["triggers"])
    assert str(exact) in trig, (brief_id, str(exact), trig)  # integer or simplified fraction
    if exact.denominator != 1:
        dec = [f"{float(exact):.3f}".rstrip("0").rstrip("."), f"{float(exact):.2f}".rstrip("0").rstrip(".")]
        assert any(t in trig for t in dec), (brief_id, dec, trig)
        assert any(t.endswith("%") for t in trig), (brief_id, trig)
    assert all(len(p["triggers"]) >= 4 for p in row["points"]), brief_id
    last = row["scenario"].rstrip().rstrip(".?").split(". ")[-1]
    assert last.startswith(("Find", "What")) or row["scenario"].rstrip().endswith("?"), row["scenario"]
