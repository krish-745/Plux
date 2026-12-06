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
