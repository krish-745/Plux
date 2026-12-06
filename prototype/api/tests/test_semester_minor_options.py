from types import SimpleNamespace

from experiments.prototype_1_3.tests.test_real_rules import ME, world
from prototype.api.views import minor_options


def test_minor_options_follow_cgpa_and_do_not_confirm_registration():
    buddy, profile = world(programme=ME, cgpa=7.4)
    w = SimpleNamespace(buddy=buddy)
    before = minor_options(w, profile)
    after = minor_options(w, profile.model_copy(update={"cgpa": 7.6}))
    unknown = minor_options(w, profile.model_copy(update={"cgpa_known": False}))
    assert before["minors"] and not any(row["eligible"] for row in before["minors"])
    assert any(row["eligible"] for row in after["minors"])
    assert not any(row["eligible"] for row in unknown["minors"])
    assert "does not confirm admission or course registration" in after["note"]


def test_minor_options_are_unavailable_without_verified_rules():
    buddy, profile = world(programme=ME)
    buddy.rules["academic_rules"] = None
    assert minor_options(SimpleNamespace(buddy=buddy), profile) == {"status": "unavailable", "minors": []}
