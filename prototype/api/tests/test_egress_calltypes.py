"""Pending 04g §1 entry points. Prototype turn and side coverage is in test_egress.py."""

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
        pending("roleplay", "tech-3"),
        pending("narrator", "tech-3"),  # session start and checkpoint narration
        pending("onboarding_parse", "tech-3"),
        pending("summary", "tech-3"),  # after-reply summary
        pending("session_note", "tech-3"),
        pending("arc", "tech-3"),
        pending("scene", "tech-3"),
        pending("todo_card", "tech-2"),
        pending("grade_open", "tech-2"),
        pending("embed_query", "tech-1"),
        pending("stt", "tech-3"),
        pending("tts", "tech-3"),
        pending("qgen", "tech-1"),
        pending("gate_solve", "tech-1"),
        pending("gate_judge", "tech-1"),
        pending("examinee", "tech-1"),
        pending("red_team", "tech-pm"),
        pending("judge", "tech-pm"),
    ],
)
def test_pending_egress_call_type(call_type):
    # Wire each lane's real entry point to the egress guard as it lands.
    raise NotImplementedError(call_type)
