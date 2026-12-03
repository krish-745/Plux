"""FP-8: d017 is the live default. P1_PRESET=confident still selects Proof-3."""

from experiments.prototype_1_3 import settings as engine_settings
from prototype.api.config import get_p1_settings


def test_d017_is_the_default_preset(monkeypatch):
    monkeypatch.delenv("P1_PRESET", raising=False)
    assert get_p1_settings().preset == "d017"
    assert engine_settings.PRESETS["d017"]["proof_rule"] == "bar_elo"


def test_confident_is_one_switch_away(monkeypatch):
    monkeypatch.setenv("P1_PRESET", "confident")
    assert get_p1_settings().preset == "confident"
    assert engine_settings.PRESETS["confident"]["proof_rule"] == "confident_elo"


def test_admin_status_shows_the_live_rule(client):
    from prototype.api.engine import world

    got = client.get("/api/admin/status").json()["engine"]
    assert got == {"preset": world().preset, "proof_rule": engine_settings.PRESETS[world().preset]["proof_rule"]}
