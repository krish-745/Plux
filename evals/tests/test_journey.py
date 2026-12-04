from contextlib import contextmanager

import pytest

from evals import conversation_db
from evals.journey import run


def test_journey_requires_all_goals_and_forwards_scratch_db(monkeypatch, tmp_path):
    class UnmappedClient:
        def get(self, path):
            assert path == "/api/goals"
            return self

        def json(self):
            return []

    @contextmanager
    def setup(real, *, fake, test_db):
        assert (real, fake, test_db) == (False, True, "funda_test_journey")
        yield UnmappedClient()

    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setenv("P1_TEST_DB", "funda_test_journey")
    monkeypatch.setattr(conversation_db, "setup", setup)
    monkeypatch.setattr(run, "OUT", tmp_path)
    assert run.main([]) == 1


def test_conversation_db_rejects_non_disposable_override():
    with pytest.raises(ValueError, match="disposable database"):
        conversation_db.setup(test_db="funda")
