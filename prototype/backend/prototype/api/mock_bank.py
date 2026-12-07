"""Bind DATA's mock and level policies to the active server release."""

import hashlib
import json
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache
from pathlib import Path

from fastapi import HTTPException

from bank.families.gre_quant import select as gre_selector
from bank.mocks import bands, build, gre, supply
from bank.scripts.framing_cases import check as framing
from kg import release as packaged
from prototype.api import canvas_grading, db, grading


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

    def form(self, goal, seed):
        return self._form(goal, seed, canvas_grading.enabled())

    @lru_cache(maxsize=64)
    def _form(self, goal, seed, canvas):
        form = build.build_form(goal, seed, self.supply)
        if not canvas:
            return form
        declarations = build.load_blueprint(goal).get("canvas_range_checks", [])
        existing_ids = {item["id"] for section in form["sections"] for item in section["items"]}
        try:
            practical = canvas_grading.practical_section(goal, declarations, existing_ids)
        except canvas_grading.CanvasPolicyError as exc:
            raise HTTPException(503, {"code": "canvas_policy_invalid", "message": str(exc)}) from exc
        if not practical["items"]:
            return form
        return {**form, "sections": [*form["sections"], practical],
                "max_marks": form["max_marks"] + practical["max_marks"],
                "available_marks": form["available_marks"] + practical["max_marks"]}

    def grade(self, goal, seed, responses, *, market_quotes=None):
        form = self.form(goal, seed)
        practical = next((section for section in form["sections"]
                          if section["modality"] == canvas_grading.MODALITY), None)
        if practical is None:
            return build.grade_form(goal, seed, self.supply, responses, market_quotes=market_quotes)
        task_ids = {item["id"] for item in practical["items"]}
        other = {qid: response for qid, response in responses.items() if qid not in task_ids}
        result = build.grade_form(goal, seed, self.supply, other, market_quotes=market_quotes)
        return canvas_grading.add_practical_result(result, practical, responses)

    def fingerprint(self, form):
        policy = [self.version, _policy_digest(), form]
        if isinstance(form, dict) and any(
            section["modality"] == canvas_grading.MODALITY for section in form.get("sections", ())
        ):
            policy.append(canvas_grading.policy_digests())
        return _digest(policy)

    def question(self, qid):
        return _public_items()[qid]


@lru_cache(maxsize=1)
def _policy_digest():
    # The active bank hash covers keys and prompts. Grader, blueprint and simulation changes also invalidate attempts.
    files = (Path(build.__file__), Path(bands.__file__), Path(supply.__file__), Path(grading.__file__),
             Path(gre.__file__), Path(gre_selector.__file__), build.MARKET_SCENARIOS,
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


def bridge_results(sid: str, source: str, attempt_key: str, results: dict, *, timed: bool = True) -> None:
    """Record each graded item of a finished goal mock in the core loop (`results`: question id -> True, False or None).
    The answers were given inside the attempt's time limit (a late answer is refused), so they count as timed. Items
    that are not in the core loop's bank record nothing; unanswered items (None) are skipped. Never raises."""
    import logging

    from prototype.api import core_loop_runtime as cl

    if not cl.enabled():
        return
    try:
        from prototype.api.engine import world

        w = world()
        for qid, correct in results.items():
            if correct is None:
                continue
            with db.cursor() as cur:
                cur.execute("SELECT item_id FROM cl_item WHERE active AND right(item_id, %s) = %s LIMIT 1",
                            (len(cl.SEP) + len(qid), f"{cl.SEP}{qid}"))
                row = cur.fetchone()
            if not row:
                continue
            cl.bridge(w, sid, row["item_id"].split(cl.SEP, 1)[0], qid, source=source,
                      key=f"{attempt_key}:{qid}", correct=bool(correct), timed=timed)
    except Exception:  # noqa: BLE001 - the grade is saved; a page never breaks on the core loop
        logging.getLogger(__name__).warning("core loop: could not record %s answers", source, exc_info=True)
