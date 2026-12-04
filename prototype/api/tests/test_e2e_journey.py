"""P0 e2e: the student journey eval on the agent path, on this run's own test DB (never funda_conv)."""
import functools
import os

STEP7_ASK = "i can only give 5 hours a week now"  # evals/journey/run.py, step 7


def _script_step7(monkeypatch):
    """The fake model never calls a tool, so step 7 (change the plan by chat) scripts the agent for that one message:
    it saves the hours the student stated (update_profile), as a live model does, then replies. The agent's
    propose_change has no hours kind; the cut-over turns a stated weekly-hours change into the set_hours Change card
    (main._plux_changes). Every other turn, and the "go ahead" that approves the card, runs as before."""
    from prototype.api.plux import agent

    real = agent._default_model
    seen = []

    class Step7:
        def __init__(self, inner):
            self.inner = inner

        def next(self, offered, messages):
            user = next((m for m in reversed(messages) if m.get("role") == "user"), {})
            if STEP7_ASK not in str(user.get("content") or "").lower():
                return self.inner.next(offered, messages)
            if any(m.get("role") == "tool" for m in messages):
                return {"text": "I've set that up as a change to your plan for you to check."}
            seen.append(sorted(offered))
            return {"tool": "update_profile", "args": {"goal": None, "programme": None, "semesters_done": None,
                                                       "hours_per_week": 5}}

    monkeypatch.setattr(agent, "_default_model", lambda lane: Step7(real(lane)))
    return seen


def test_journey_on_agent_path(monkeypatch):
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    monkeypatch.setenv("PLUX_CUTOVER", os.environ.get("E2E_CUTOVER", "1"))
    db = os.environ["P1_TEST_DB"]
    monkeypatch.setenv("P1_TEST_DB_ADMIN", "postgresql://funda:funda@db:5432/postgres")
    import evals.conversation_db as cdb
    import evals.journey.run as run

    monkeypatch.setattr(cdb, "setup", functools.partial(cdb.setup, database=db, fake=True))
    seen = _script_step7(monkeypatch)
    rc = run.main(["--goals", "GOAL_SDE,GOAL_FOUNDER,GOAL_DESIGNER"])
    assert seen and all("update_profile" in offered for offered in seen)  # the script ran, with the tool on offer
    assert rc == 0
