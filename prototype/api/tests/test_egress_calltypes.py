"""Pending 04g §1 entry points. Prototype turn and side coverage is in test_egress.py.

04g §4 says voice on; voice is not built yet (T053), so the voice placeholders stand in until it lands.
"""

import pytest


def pending(call_type, lane):
    return pytest.param(
        call_type,
        id=f"{call_type}-{lane}",
        marks=pytest.mark.xfail(reason=f"{call_type} awaits {lane}", strict=False, raises=NotImplementedError),
    )


@pytest.mark.parametrize(
    "call_type",
    [
        pending("roleplay", "tech-3 (plux)"),
        pending("narrator", "tech-3 (plux)"),  # session start and checkpoint narration
        pending("onboarding_parse", "tech-3 (plux)"),
        pending("summary", "tech-3 (plux)"),  # after-reply summary
        pending("session_note", "tech-3 (plux)"),
        pending("arc", "tech-3 (plux)"),
        pending("scene", "nobody today (Board cut)"),
        pending("todo_card", "tech-3 (plux)"),
        pending("grade_open", "tech-2"),
        pending("embed_query", "tech-1 (ground)"),
        pending("stt", "tech-3 (voice, T053)"),
        pending("tts", "tech-3 (voice, T053)"),
        pending("qgen", "tech-1 (offline)"),
        pending("gate_solve", "tech-1 (offline)"),
        pending("gate_judge", "tech-1 (offline)"),
        pending("examinee", "tech-1 (offline)"),
        pending("red_team", "tech-pm"),
        pending("judge", "tech-pm"),
    ],
)
def test_pending_egress_call_type(call_type):
    # Wire each lane's real entry point to the egress guard as it lands.
    raise NotImplementedError(call_type)
