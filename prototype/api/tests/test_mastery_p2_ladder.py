from datetime import UTC, datetime, timedelta

from experiments.prototype_2.mastery import PROVEN, PRACTISING, SkillState
from prototype.api.mastery_p2 import ladder_step


def _state(status=PROVEN, due_at=None):
    return SkillState("st", "s", 0.0, 1.0, 0.0, status=status, due_at=due_at)


def test_first_proof_uses_one_day_ladder():
    at = datetime(2026, 7, 1, tzinfo=UTC)
    out, rung = ladder_step(_state(PRACTISING), _state(PROVEN), at, True)
    assert rung == 0 and out.due_at == at + timedelta(days=1)


def test_due_pass_moves_up_and_due_miss_drops_two_rungs():
    at = datetime(2026, 7, 10, tzinfo=UTC)
    before = _state(PROVEN, at)
    out, rung = ladder_step(before, _state(PROVEN), at, True, 0)
    assert rung == 1 and out.due_at == at + timedelta(days=3)
    due = out.due_at
    out, rung = ladder_step(_state(PROVEN, due), _state(PROVEN), due, False, rung)
    assert rung == 0 and out.due_at == due + timedelta(days=1)
