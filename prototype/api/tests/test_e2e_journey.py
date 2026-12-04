"""P0 e2e: the student journey eval on the agent path, on this run's own test DB (never funda_conv)."""
import functools
import os


def test_journey_on_agent_path(monkeypatch):
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    monkeypatch.setenv("PLUX_CUTOVER", os.environ.get("E2E_CUTOVER", "1"))
    db = os.environ["P1_TEST_DB"]
    monkeypatch.setenv("P1_TEST_DB_ADMIN", "postgresql://funda:funda@db:5432/postgres")
    import evals.conversation_db as cdb
    import evals.journey.run as run

    monkeypatch.setattr(cdb, "setup", functools.partial(cdb.setup, database=db, fake=True))
    rc = run.main(["--goals", "GOAL_SDE,GOAL_FOUNDER,GOAL_DESIGNER"])
    assert rc == 0
