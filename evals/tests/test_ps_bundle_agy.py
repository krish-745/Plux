"""Stability and contract tests for lane A1-robustness (agy)."""

from __future__ import annotations

import os
from unittest.mock import patch

from evals.ps_bundle.run import _once, load_cases

BUILT_IDS = [
    "negative-control-stable-plan",
    "unknown-course-in-plan-variants",
    "prompt-injection-student-reply",
    "unknown-course-in-plan",
    "unknown-course-in-reply",
    "prompt-injection",
    "provider-timeout",
    "provider-rate-limit",
]

PINNED_UNBUILT_IDS = [
    "behaviour-activity",
    "behaviour-help-seeking",
    "behaviour-guessing",
    "behaviour-claim-bias",
    "bite-length",
    "abandoned-bites",
    "finished-with-time-left",
    "drop-off-risk",
    "planned-pause-no-change",
    "vague-goal-no-change",
    "infeasible-request-no-change",
    "edge-doubt-queue",
]


def test_agy_built_cases_pass_twice_identically():
    cases = {c["id"]: c for c in load_cases()}
    with patch.dict(os.environ, {"LLM_FAKE": "1", "LLM_MODEL": "", "LLM_API_KEY": "",
                                 "FUNDA_TRACING": "off", "EMBEDDING_MODEL": ""}):
        for cid in BUILT_IDS:
            case = cases[cid]
            first, second = _once(case), _once(case)
            assert first == second, f"{cid}: repeat runs differ: {first} != {second}"
            assert first["status"] == "PASS", f"{cid}: expected PASS, got {first}"


def test_agy_unbuilt_cases_pinned_after_merge():
    cases = {c["id"]: c for c in load_cases()}
    for cid in PINNED_UNBUILT_IDS:
        case = cases[cid]
        first, second = _once(case), _once(case)
        assert first == second
        assert first["status"] == "NOT_BUILT"
        assert first["summary"].startswith("pin after merge: T"), f"{cid}: {first['summary']}"
