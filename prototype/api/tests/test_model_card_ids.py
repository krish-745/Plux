"""Every /model topic row names its kg/cards.json card (exact, crosswalk/alias, or the strong word band), else null."""

from prototype.api import card_ids


def test_exact_card_id():
    cid = card_ids.cards()[0]["id"]
    assert card_ids.card_for(cid, "anything", {}) == cid


def test_crosswalk_member_takes_its_card():
    cid = card_ids.cards()[0]["id"]
    member = card_ids.membership({cid: ["leaf_x"], "not_a_card": ["leaf_x"]})
    assert member == {"leaf_x": {cid}}
    assert card_ids.card_for("leaf_x", "Unrelated words", member) == cid


def test_weak_name_gets_null():
    assert card_ids.card_for("zz_leaf", "Qwerty zxcvb", {}) is None


def test_strong_band_needs_a_margin():
    c = card_ids.cards()[0]
    # the card's own name and definition score high against itself and lead the rest
    assert card_ids.card_for("zz_leaf", f"{c['name']} {c.get('definition', '')}", {}) == c["id"]


def test_outside_row_takes_majority_founder_card():
    ids = [c["id"] for c in card_ids.cards()[:2]]
    co = {ids[0]: ["s1", "s2"], ids[1]: ["s3"]}
    assert card_ids.card_for_outside("Some topic", ["s1", "s2", "s3"], co) == ids[0]
    assert card_ids.card_for_outside(card_ids.cards()[1]["name"], ["s1"], co) == ids[1]


def test_reviewed_crosswalk_names_real_cards_and_comes_before_the_word_band():
    import json

    rows = json.loads(card_ids.REVIEWED.read_text(encoding="utf-8"))
    known = {c["id"] for c in card_ids.cards()}
    assert len(rows) >= 800 and all(r["card"] in known and r["why"] for r in rows)
    assert len({r["topic"] for r in rows}) == len(rows)  # one card per topic
    picks = {r["topic"]: r["card"] for r in rows}
    # the coordinator's examples, judged by hand
    assert picks["x_sql_joins"] == "databases" and picks["x_react_next_js_hooks"] == "deployed_project"
    assert picks["x_big_o"] == "timed_sets" and picks["amortized_analysis"] == "timed_sets"
    assert picks["c_bitwise_operators"] and picks["c_pointer_basics"] == "arrays"
    for t in ("riemann_integral", "tenses", "ups_ir_theory"):  # no matching skill: left out, never stretched
        assert t not in picks
    assert card_ids.card_for("x_sql_joins", "Qwerty zxcvb", {}) == "databases"


def test_outside_parent_takes_its_skills_reviewed_card():
    assert card_ids.card_for_outside("Complexity", ["x_big_o", "x_space_time_trade_offs"], {}) == "timed_sets"
