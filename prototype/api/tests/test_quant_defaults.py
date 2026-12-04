from types import SimpleNamespace

from prototype.api.plux import modality


def test_quant_defaults_match_prd_order_and_carry_launch_routes(monkeypatch):
    from prototype.api.assessment_formats import assessment_formats

    monkeypatch.setenv("PLUX_LANES_L", "1")
    monkeypatch.setenv("FUNDA_STUDIO", "1")
    profile = SimpleNamespace(goal_id="GOAL_QUANT")
    offers = assessment_formats(profile.goal_id, "S026")
    assert [row["modality"] for row in offers if row["priority"] == "first"] == ["M21", "M3", "M20", "M5"]
    assert [row["modality"] for row in offers if row["priority"] == "also"] == ["M22", "M4", "M11"]
    assert modality.offered(profile.goal_id) == [row["modality"] for row in offers]
    offer = modality.start("S026", profile.goal_id, "M21", None, "")
    assert offer["launch_url"] == "/api/students/S026/arena/mental-maths"
    assert modality.asked_for("I want a proof problem and a mental maths sprint") == {"M22", "M21"}
    assert not assessment_formats("GOAL_FOUNDER", "S026")
