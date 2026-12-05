import pytest


@pytest.fixture(autouse=True)
def _no_background_nightly(monkeypatch):
    """Requests in tests must not start the real nightly batch (scheduler.py); test_nightly_schedule turns it on."""
    monkeypatch.setenv("CORE_LOOP_AUTO_NIGHTLY", "0")
