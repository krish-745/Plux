"""Datalab key swap: a dead key pauses the run, a new key resumes it, nothing is done twice."""
import io
import threading
import time
from pathlib import Path

import pytest
from datalab_sdk.exceptions import (DatalabAuthenticationError, DatalabPaymentRequiredError,
                                    DatalabRateLimitError)

from kb.extract import ocr
from kb.extract.keys import KeyRing, read_key_file, write_key_file

KEY_A = "sk_test_AAAAAAAAAAAAAAAA1111"
KEY_B = "sk_test_BBBBBBBBBBBBBBBB2222"


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(ocr, "_render", lambda path, page: b"png")
    key_file = tmp_path / "keys" / ".env"
    key_file.parent.mkdir()
    key_file.write_text(f"# datalab\nDATALABS_SECRET_KEY={KEY_A}\nOTHER=1\n")
    out = io.StringIO()
    ring = KeyRing(key_file, tmp_path / "work" / "ocr" / "_spent_keys", interactive=False,
                   poll_seconds=0.05, out=out)
    jobs = [(f"sha{i}", "x.pdf", 1) for i in range(10)]
    return tmp_path / "work", key_file, ring, jobs, out


def _client(key):
    return {"key": key}


def _swap_file_later(key_file, key, delay=0.3):
    def go():
        time.sleep(delay)
        write_key_file(key_file, key)
    threading.Thread(target=go, daemon=True).start()


def test_out_of_credit_pauses_then_resumes_with_new_key(setup):
    work, key_file, ring, jobs, out = setup
    calls = []

    async def convert(client, png):
        calls.append((client["key"], png.name))
        if client["key"] == KEY_A and len(calls) >= 3:
            raise DatalabPaymentRequiredError("Out of credits", 402)
        return "text", 0.3

    _swap_file_later(key_file, KEY_B)
    stats = ocr.run_chandra(jobs, work, ring, concurrency=1, make_client=_client, convert=convert,
                            backoff=0.01)
    assert stats["done"] == 10 and stats["failed"] == 0
    assert all((work / "ocr" / f"sha{i}" / "1.json").exists() for i in range(10))
    succeeded = [c for c in calls if not (c[0] == KEY_A and calls.index(c) >= 2)]
    assert len({name for _, name in succeeded}) == len(succeeded)  # no page succeeded twice
    log = out.getvalue()
    assert "Paused" in log and "…1111" in log and "…2222" in log
    assert KEY_A not in log and KEY_B not in log


def test_auth_error_also_counts_as_exhausted(setup):
    work, key_file, ring, jobs, _ = setup

    async def convert(client, png):
        if client["key"] == KEY_A:
            raise DatalabAuthenticationError("Invalid API key", 401)
        return "t", 0

    _swap_file_later(key_file, KEY_B)
    stats = ocr.run_chandra(jobs, work, ring, concurrency=4, make_client=_client, convert=convert)
    assert stats["done"] == 10 and stats["failed"] == 0


def test_plain_rate_limit_retries_same_key_without_pausing(setup):
    work, _, ring, jobs, out = setup
    seen = {"n": 0}

    async def convert(client, png):
        seen["n"] += 1
        if seen["n"] == 2:
            raise DatalabRateLimitError("Too many requests", 429)
        if seen["n"] == 5:
            raise DatalabRateLimitError("Rate limit exceeded, retry later", 429)
        return "t", 0

    stats = ocr.run_chandra(jobs, work, ring, concurrency=1, make_client=_client, convert=convert,
                            backoff=0.001)
    assert stats["done"] == 10
    assert "Paused" not in out.getvalue()
    assert not ring.is_spent(KEY_A)


def test_429_naming_credits_counts_as_exhausted(setup):
    work, key_file, ring, jobs, _ = setup

    async def convert(client, png):
        if client["key"] == KEY_A:
            raise DatalabRateLimitError("Monthly credit quota used up", 429)
        return "t", 0

    _swap_file_later(key_file, KEY_B)
    stats = ocr.run_chandra(jobs[:3], work, ring, concurrency=1, make_client=_client, convert=convert)
    assert stats["done"] == 3 and ring.is_spent(KEY_A)


def test_other_errors_are_logged_not_silent(setup):
    work, _, ring, jobs, _ = setup

    async def convert(client, png):
        raise ValueError("bad page")

    stats = ocr.run_chandra(jobs[:2], work, ring, concurrency=1, make_client=_client, convert=convert)
    assert stats["failed"] == 2
    assert len((work / "ocr" / "_failed.jsonl").read_text().splitlines()) == 2


def test_spent_key_is_refused_and_file_keeps_other_lines(setup):
    _, key_file, ring, _, _ = setup
    ring.mark_spent(KEY_A)
    _swap_file_later(key_file, KEY_B, delay=0.2)
    assert ring.current() == KEY_B  # A was spent, so it waited for B
    assert read_key_file(key_file) == ("DATALABS_SECRET_KEY", KEY_B)
    assert "OTHER=1" in key_file.read_text()
    assert oct(key_file.stat().st_mode)[-3:] == "600"


def test_pasted_key_is_saved_to_file(setup):
    _, key_file, ring, _, _ = setup
    ring.mark_spent(KEY_A)
    ring._reader = object()  # pretend the stdin reader is running
    ring._typed.put(KEY_A)  # spent: refused
    ring._typed.put(KEY_B)
    ring.interactive = False
    assert ring.wait_for_new("test") == KEY_B
    assert read_key_file(key_file)[1] == KEY_B
