"""T225: the agent tool catalog stays at the tech lead's approved 14 names."""
from __future__ import annotations

from prototype.api.plux import lanes, tools


APPROVED = {
    "update_profile", "propose_change", "start_check", "search_notes", "remember", "recall", "forget",
    "show_cards", "open_lesson", "ask_choice", "start_modality", "explain_path", "rehearse_switch",
    "end_roleplay",
    "attach_figure",  # T223: reviewed cited figures; offered only with the figures flag on and search_notes offered
}


def test_agent_tool_catalog_and_turn_caps(monkeypatch):
    monkeypatch.setenv(lanes.AGENT_FLAG, "1")

    schemas = {schema["function"]["name"] for schema in tools.ALL_TOOLS}
    unexpected = schemas - APPROVED
    assert not unexpected, (
        f"new agent tool {sorted(unexpected)[0]}: needs the tech lead's OK (T225, D1.3)"
    )
    assert len(schemas) <= 15
    assert schemas == APPROVED

    main_offered = lanes.agent_offered("main")
    assert len(main_offered) <= 14
    assert main_offered <= APPROVED
    assert lanes.agent_offered("main", roleplay=True) == {"end_roleplay"}
