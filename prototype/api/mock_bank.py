"""Bind DATA's mock and level policies to the active server release."""

import hashlib
import json
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache
from pathlib import Path

from fastapi import HTTPException

from bank.mocks import bands, build, supply
from bank.scripts.framing_cases import check as framing
from kg import release as packaged
from prototype.api import db, grading


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True, eq=False)
class ActiveBank:
    version: int
    supply: supply.Supply

    @cached_property
    def policy(self):
        return bands.level_policy()

    @cached_property
    def receipts(self):
        return bands.band_receipts(self.supply, self.policy)["goals"]

    @lru_cache(maxsize=64)
    def form(self, goal, seed):
        return build.build_form(goal, seed, self.supply)

    def grade(self, goal, seed, responses, *, market_quotes=None):
        return build.grade_form(goal, seed, self.supply, responses, market_quotes=market_quotes)

    def fingerprint(self, form):
        return _digest([self.version, _policy_digest(), form])

    def question(self, qid):
        return _public_items()[qid]


@lru_cache(maxsize=1)
def _policy_digest():
    # The active bank hash covers keys and prompts. Grader, blueprint and simulation changes also invalidate attempts.
    files = (Path(build.__file__), Path(bands.__file__), Path(supply.__file__), Path(grading.__file__), build.MARKET_SCENARIOS,
             build.MARKET_SCENARIOS.with_name("engine.py"), Path(framing.__file__),
             *sorted(framing.HERE.glob("cases_*.json")), *sorted(supply.BLUEPRINTS.glob("*.json")))
    return _digest([(path.name, hashlib.sha256(path.read_bytes()).hexdigest()) for path in files])


@lru_cache(maxsize=1)
def _public_items():
    result = {}
    for folder in sorted(packaged.SEED.iterdir()):
        if not folder.is_dir():
            continue
        graph = folder.name
        questions = {q["id"]: q for q in packaged.read(graph, "kg_questions")}
        options = {row["question_id"]: row.get("options") for row in packaged.read(graph, "kg_answers")}
        for qid, q in questions.items():
            if q["kind"] == "question":
                stem = questions.get(q.get("stem_id"), {})
                fmt = q["format"]
                result[qid] = {"id": qid, "format": fmt, "text": q["question_text"], "stem": stem.get("question_text"),
                               "options": options.get(qid) if fmt in ("mcq", "msq") else None}
    return result


@lru_cache(maxsize=2)
def _packaged_bank(version, sha):
    path = packaged.OUT / f"bank_v{version}.json"
    if not path.is_file():
        raise HTTPException(503, "the active bank release is missing from this server build")
    try:
        loaded = supply.load_supply(path)
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503, "the packaged seed does not match the active bank release") from exc
    if loaded.bank_sha != sha:
        raise HTTPException(503, "the packaged seed does not match the active bank release")
    return loaded


@lru_cache(maxsize=8)
def _active(version, sha, excluded):
    loaded = _packaged_bank(version, sha)
    return ActiveBank(version, replace(loaded, items={qid: item for qid, item in loaded.items.items()
                                                       if qid not in excluded}))


def active_bank(*, held=()):
    with db.cursor() as cur:
        cur.execute("""SELECT version, sha, ARRAY(SELECT question_id FROM p1_retired_questions) AS retired
                       FROM bank_releases ORDER BY version DESC LIMIT 1""")
        row = cur.fetchone()
    if row is None:
        raise HTTPException(503, "there is no active bank release")
    return _active(row["version"], row["sha"], frozenset(row["retired"]) | frozenset(held))
