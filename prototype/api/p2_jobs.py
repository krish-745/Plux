"""Phase 3 of the tech-2 integration: prototype 2's three nightly learning jobs as rows in the jobs table (jobs.py).

- p2_calibrate: question difficulties from the answers in p2_answer_log (experiments/prototype_2/calibrate.py)
- p2_tune: FSRS-6 weights from real reviews, adopted only if they beat the active set (tuner.py)
- p2_prior_fit: the starting-guess settings from students' first answers (prior_fit.py)

Each run saves a new numbered version only when its own guard says so; otherwise it records why it kept the old one.
After any run, mastery_p2.reload() makes the next answer use the active versions. Each job queues itself for the next
night (one pending row per kind and date, so a restart never doubles it). They only run under P1_BELIEF=p2.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta

from prototype.api import jobs

log = logging.getLogger("funda.p2_jobs")

KINDS = ("p2_calibrate", "p2_tune", "p2_prior_fit")
RUN_AT_HOUR_UTC = 21  # 02:30 in India: after the evening's study, before the morning's
LAST: dict[str, dict] = {}  # kind -> the last run's result, for the admin page


def _seconds_until_next_run(now: datetime | None = None) -> float:
    now = now or datetime.now(UTC)
    nxt = now.replace(hour=RUN_AT_HOUR_UTC, minute=0, second=0, microsecond=0)
    if nxt <= now:
        nxt += timedelta(days=1)
    return (nxt - now).total_seconds()


def enqueue_nightly() -> None:
    """At start-up: tonight's run of each job (a no-op if it is already queued)."""
    key = (datetime.now(UTC) + timedelta(seconds=_seconds_until_next_run())).date().isoformat()
    for kind in KINDS:
        jobs.enqueue(kind, key, delay_s=_seconds_until_next_run())


def run_now() -> list[str]:
    """The admin button: each job once, now (its key is the time, so it never merges with tonight's row)."""
    key = "now-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    return [kind for kind in KINDS if jobs.enqueue(kind, key)]


def _run(kind: str, key: str) -> dict:
    from experiments.prototype_2 import calibrate, prior_fit, tuner
    from prototype.api import mastery_p2

    fn = {"p2_calibrate": calibrate.run, "p2_tune": tuner.tune, "p2_prior_fit": prior_fit.fit}[kind]
    b = mastery_p2.bridge()
    out = fn(b.conn)
    LAST[kind] = {"at": datetime.now(UTC).isoformat(), "key": key, **{k: v for k, v in out.items() if _plain(v)}}
    log.info("%s %s: %s", kind, key, out.get("action"))
    mastery_p2.reload()
    if not key.startswith("now-"):  # the nightly chain: queue tomorrow's run
        nxt = (date.fromisoformat(key) + timedelta(days=1)).isoformat()
        jobs.enqueue(kind, nxt, delay_s=_seconds_until_next_run())
    return out


def _plain(v) -> bool:
    return isinstance(v, (str, int, float, bool)) or v is None


@jobs.handler("p2_calibrate")
def _calibrate(key: str, payload: dict):
    return _run("p2_calibrate", key)


@jobs.handler("p2_tune")
def _tune(key: str, payload: dict):
    return _run("p2_tune", key)


@jobs.handler("p2_prior_fit")
def _prior_fit(key: str, payload: dict):
    return _run("p2_prior_fit", key)


# ---------------------------------------------------------------------------------------- admin

from fastapi import APIRouter  # noqa: E402

router = APIRouter()


@router.get("/api/admin/engine")
def engine_status() -> dict:
    """Which belief engine is live, and under p2 the active versions and each learning job's last run."""
    from prototype.api.config import get_p1_settings

    s = get_p1_settings()
    out = {"belief": s.belief, "preset": s.preset}
    if s.belief != "p2":
        return out
    from prototype.api import mastery_p2

    b = mastery_p2.bridge()
    out.update(config_version=b.config_version, fsrs_version=b.fsrs_version, item_version=b.item_version,
               last_runs=LAST)
    return out


@router.post("/api/admin/engine/relearn")
def relearn() -> dict:
    """Re-learn question difficulty, memory weights and starting guesses now (the same jobs as the nightly run)."""
    from prototype.api.config import get_p1_settings

    if get_p1_settings().belief != "p2":
        return {"queued": [], "why": "the learning jobs belong to prototype 2; P1_BELIEF is p1"}
    return {"queued": run_now()}
