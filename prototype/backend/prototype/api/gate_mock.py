"""Timed, server-graded GATE CS draft session. Enabled only with external eval artifacts."""

from __future__ import annotations

from prototype.api.teaching_sources import wrong_reviews

import hashlib
import json
import os
import re
import time
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints

from prototype.api import db, grading
from prototype.api.config import ROOT
from prototype.api.engine import world

router = APIRouter(prefix="/api/students/{sid}/mock/gate", tags=["GATE draft mock"])
FormId = Literal["1", "2", "3"]
FORM_IDS = ("1", "2", "3")
DURATION_S = 180 * 60
SECTIONS = (("General Aptitude", 10, 15), ("Technical", 55, 85))
DRAFT_LABEL = "unshipped original-only draft"
NUMBER = re.compile(r"-?[0-9]+(?:\.([0-9]+))?")


@dataclass(frozen=True)
class Question:
    section: str
    format: str
    marks: int
    text: str
    options: tuple[str, ...] | None
    key: grading.Key | Fraction
    min_decimals: int = 0
    max_decimals: int = 0
    item_id: str = ""

    def public(self, position: int) -> dict:
        return {"position": position, "section": self.section, "format": self.format,
                "text": self.text, "options": self.options, "marks": self.marks}


@dataclass(frozen=True)
class Form:
    id: FormId
    name: str
    questions: tuple[Question, ...]
    fingerprint: str

    def summary(self) -> dict:
        return {"id": self.id, "name": self.name, "label": DRAFT_LABEL, "duration_s": DURATION_S,
                "max_marks": 100, "sections": [{"name": name, "questions": count, "marks": marks}
                                               for name, count, marks in SECTIONS]}


def _question(section: str, spec: dict, q: dict, a: dict, stem: dict | None) -> Question:
    fmt, marks = spec["format"], spec["marks"]
    text = q["question_text"]
    if stem is not None:
        if stem["source"] != "generated":
            raise ValueError("expected an original question stem")
        text = f"{stem['question_text']}\n\n{text}"
    if q["format"] != fmt or not isinstance(text, str) or not text.strip() or type(marks) is not int or marks not in (1, 2):
        raise ValueError("invalid question")
    answer = a["answer"]
    if fmt in ("mcq", "msq"):
        options = a["options"]
        if not isinstance(options, list) or len(options) != 4 or not all(isinstance(option, str) and option for option in options):
            raise ValueError("expected four options")
        if fmt == "msq":
            if (not isinstance(answer, list) or not answer
                    or not all(choice in ("A", "B", "C", "D") for choice in answer)
                    or len(set(answer)) != len(answer)):
                raise ValueError("invalid MSQ key")
            answer = ", ".join(answer)
        key = grading.parse_key(fmt, answer, options)
        if not key.gradable:
            raise ValueError("ungradable key")
        return Question(section, fmt, marks, text, tuple(options), key, item_id=spec["id"])
    if fmt != "numeric" or not isinstance(answer, str) or not (match := NUMBER.fullmatch(answer)):
        raise ValueError("invalid NAT key")
    # The released originals selected by the draft use integer keys. Some prompts also allow
    # a rounded decimal. The proposed fixed-point question explicitly requires three places.
    prompt = text.casefold()
    decimals = len(match[1] or "")
    if decimals and (decimals != 3 or "to three decimal places" not in prompt):
        raise ValueError("unsupported NAT precision")
    max_decimals = 3 if "or round to 3 decimal places" in prompt else decimals
    return Question(section, "nat", marks, text, None, Fraction(answer), decimals, max_decimals, spec["id"])


def _read(path: Path) -> dict | list:
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def _load_forms(paths: tuple[Path, ...], revisions: tuple[tuple[int, ...], ...]) -> dict[FormId, Form]:
    # The cache key includes every source file's revision so in-process replacement is detected.
    questions_file, answers_file, proposals_file, *form_files = paths
    questions = {row["id"]: row for row in _read(questions_file)}
    answers = {row["question_id"]: row for row in _read(answers_file)}
    bundle = _read(proposals_file)
    proposals = {row["id"]: row for row in bundle["items"]}
    if bundle["status"] != "unshipped draft" or len(bundle["items"]) != 9 or len(proposals) != 9 or questions.keys() & proposals.keys():
        raise ValueError("expected the nine standalone draft proposals")

    forms = {}
    seen = set()
    for form_id, form_file in zip(FORM_IDS, form_files, strict=True):
        raw = _read(form_file)
        if (
            raw["label"] != DRAFT_LABEL
            or raw["name"] != f"GATE CS Mock Form {form_id}"
            or raw["total_marks"] != 100
            or len(raw["sections"]) != len(SECTIONS)
        ):
            raise ValueError("expected a regenerated GATE draft")
        items = []
        candidate_ids = set()
        key_content = []
        for section, (name, count, marks) in zip(raw["sections"], SECTIONS, strict=True):
            specs = section["items"]
            if (
                section["name"] != name
                or len(specs) != count
                or sum(spec["marks"] for spec in specs) != marks
                or Counter(spec["marks"] for spec in specs) != {1: 2 * count - marks, 2: marks - count}
            ):
                raise ValueError("incorrect GATE section blueprint")
            if name == "Technical" and sum(
                spec["marks"] for spec in specs if spec.get("section") == "Engineering Mathematics"
            ) != 13:
                raise ValueError("incorrect Engineering Mathematics allocation")
            for spec in specs:
                item_id = spec["id"]
                if item_id in seen:
                    raise ValueError("duplicate question")
                seen.add(item_id)
                if item_id in proposals:
                    q = a = proposals[item_id]
                    if name != "Technical" or q["checked_by"] != "two_independent_exact_methods" or q["proposal_marks"] != spec["marks"]:
                        raise ValueError("unexpected draft question")
                    stem = None
                    candidate_ids.add(item_id)
                else:
                    q, a = questions[item_id], answers[item_id]
                    if q["source"] != "generated" or q["kind"] != "question":
                        raise ValueError("expected an original question")
                    stem = questions[q["stem_id"]] if q.get("stem_id") else None
                question = _question(name, spec, q, a, stem)
                items.append(question)
                key_content.append([question.public(len(items)), a["answer"]])
        if len(candidate_ids) != 3 or sum(item.format == "msq" for item in items) != 1:
            raise ValueError("incomplete draft form")
        # Include resolved prompts and keys and an explicit scoring-rules version.
        content = [1, DURATION_S, raw, key_content]
        fingerprint = hashlib.sha256(json.dumps(content, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        forms[form_id] = Form(form_id, raw["name"], tuple(items), fingerprint)
    return forms


def _forms() -> dict[FormId, Form]:
    directory = os.environ.get("GATE_DRAFT_FORMS_DIR")
    if not directory:
        raise HTTPException(404, "GATE draft mock is disabled")
    try:
        source = Path(directory).resolve()
        if source.is_relative_to(ROOT) or any((parent / ".git").exists() for parent in (source, *source.parents)):
            raise ValueError("use an external draft directory")
        seed = ROOT / "seed_data" / "kg" / "cs"
        paths = (seed / "kg_questions.json", seed / "kg_answers.json", source / "draft_items.json",
                 *(source / f"gate_form_{index}.json" for index in FORM_IDS))
        revisions = []
        for path in paths:
            info = path.stat()
            revisions.append((info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns))
        return _load_forms(paths, tuple(revisions))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise HTTPException(503, "GATE draft artifacts are unavailable or invalid") from exc



def available() -> bool:
    try:
        return bool(_forms())
    except HTTPException:
        return False


class AttemptRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempt_id: UUID


OptionList = Annotated[list[StrictInt], Field(min_length=1, max_length=4)]
Keypad = Annotated[str, StringConstraints(max_length=80, strict=True)]


class Answer(AttemptRef):
    response: StrictInt | OptionList | Keypad | None


def _answer_value(question: Question, response):
    if question.format == "mcq" and isinstance(response, int) and 0 <= response < 4:
        return response
    if (question.format == "msq" and isinstance(response, list) and len(set(response)) == len(response)
            and all(0 <= index < 4 for index in response)):
        return response
    if question.format == "nat" and isinstance(response, str) and (match := NUMBER.fullmatch(response)):
        decimals = len(match[1] or "")
        if question.min_decimals <= decimals <= question.max_decimals:
            return Fraction(response)
    raise HTTPException(422, "response does not match this question's choices or numeric entry format")


def _marks(points: Fraction) -> dict:
    return {"numerator": points.numerator, "denominator": points.denominator}


def _score(form: Form, responses: dict) -> dict:
    sections = {name: {"max_marks": max_marks, "correct": 0, "wrong": 0, "unanswered": 0}
                for name, _, max_marks in SECTIONS}
    points = {name: Fraction(0) for name in sections}
    wrong = {}
    for position, question in enumerate(form.questions, 1):
        summary = sections[question.section]
        response = responses.get(str(position))
        if response is None:
            summary["unanswered"] += 1
            continue
        answer = _answer_value(question, response)
        correct = answer == question.key if question.format == "nat" else grading.grade(question.key, answer)
        if correct:
            summary["correct"] += 1
            points[question.section] += question.marks
        else:
            summary["wrong"] += 1
            wrong[question.item_id] = False
            if question.format == "mcq":
                points[question.section] -= Fraction(question.marks, 3)
    reviews = wrong_reviews(wrong)
    return {"marks": _marks(sum(points.values())), "max_marks": 100,
            **({"wrong_items": reviews} if reviews else {}),
            **{field: sum(section[field] for section in sections.values()) for field in ("correct", "wrong", "unanswered")},
            "sections": [{"name": name, "marks": _marks(points[name]), **summary} for name, summary in sections.items()]}


def _outcomes(form: Form, responses: dict) -> dict:
    """question id -> right or wrong for each answered question (the same test as `_score`; unanswered are left out)."""
    out = {}
    for position, question in enumerate(form.questions, 1):
        response = responses.get(str(position))
        if response is None:
            continue
        answer = _answer_value(question, response)
        out[question.item_id] = bool(answer == question.key if question.format == "nat" else grading.grade(question.key, answer))
    return out


def _now() -> float:
    return time.time()


@contextmanager
def _student(sid: str):
    w = world()
    # The admin reset uses this same lock when clearing attempts and student records.
    with w.lock:
        if sid not in w.student_ids:
            raise HTTPException(404, f"unknown student {sid}")
        yield


def _state(form: Form, attempt: dict | None, now: float) -> dict:
    summary = form.summary()
    if attempt is None:
        return {**summary, "status": "ready"}
    deadline = attempt["started_at"] + DURATION_S
    public = {**summary, "attempt_id": str(attempt["attempt_id"]), "started_at": attempt["started_at"],
              "deadline_at": deadline, "responses": attempt["responses"]}
    if attempt["result"] is not None:
        return {**public, "status": "complete", "remaining_s": 0, "reason": attempt["reason"],
                "submitted_at": attempt["submitted_at"], "result": attempt["result"]}
    return {**public, "status": "in_progress", "remaining_s": max(0, deadline - now),
            "questions": [question.public(position) for position, question in enumerate(form.questions, 1)]}


def _operate(sid: str, form: Form, *, start: bool = False, ref: AttemptRef | None = None,
             answer: tuple[int, Answer] | None = None, submit: bool = False) -> dict:
    params = (sid, int(form.id))
    late_answer = False
    graded_now = None
    with _student(sid), db.connect(autocommit=False) as conn:
        if start:
            conn.execute(
                "INSERT INTO p1_gate_mock (student_id, form_id, attempt_id, started_at, form_fingerprint) "
                "VALUES (%s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
                (*params, uuid4(), _now(), form.fingerprint),
            )
        attempt = conn.execute(
            "SELECT attempt_id, started_at, form_fingerprint, responses, submitted_at, reason, result "
            "FROM p1_gate_mock WHERE student_id = %s AND form_id = %s FOR UPDATE", params,
        ).fetchone()
        if ref is not None and (attempt is None or attempt["attempt_id"] != ref.attempt_id):
            raise HTTPException(409, "reload the current GATE draft attempt")
        if attempt is not None and attempt["form_fingerprint"] != form.fingerprint:
            raise HTTPException(409, "this GATE draft changed after the attempt started")

        now = _now()
        if attempt is not None:
            deadline = attempt["started_at"] + DURATION_S
            expired = now >= deadline
            if attempt["result"] is None and (expired or submit):
                reason = "time_limit" if expired else "submitted"
                submitted_at = deadline if expired else now
                result = _score(form, attempt["responses"])
                conn.execute(
                    "UPDATE p1_gate_mock SET submitted_at = %s, reason = %s, result = %s "
                    "WHERE student_id = %s AND form_id = %s",
                    (submitted_at, reason, Jsonb(result), *params),
                )
                attempt.update(submitted_at=submitted_at, reason=reason, result=result)
                graded_now = _outcomes(form, attempt["responses"])
            if answer is not None:
                late_answer = attempt["result"] is not None
                if not late_answer:
                    position, entry = answer
                    response = entry.response
                    if response is None:
                        attempt["responses"].pop(str(position), None)
                    else:
                        _answer_value(form.questions[position - 1], response)
                        attempt["responses"][str(position)] = response
                    conn.execute("UPDATE p1_gate_mock SET responses = %s WHERE student_id = %s AND form_id = %s",
                                 (Jsonb(attempt["responses"]), *params))
        state = _state(form, attempt, now)
    if graded_now:  # after the transaction: answers given inside the time limit are timed evidence for the core loop
        from prototype.api import mock_bank

        mock_bank.bridge_results(sid, "gate_mock", f"gate{form.id}:{attempt['attempt_id']}", graded_now)
    if late_answer:
        raise HTTPException(409, "this GATE draft attempt is complete")
    return state


@router.get("")
def form_list(sid: str) -> list[dict]:
    forms = _forms()
    with _student(sid):
        return [form.summary() for form in forms.values()]


@router.get("/{form_id}")
def get_attempt(sid: str, form_id: FormId) -> dict:
    return _operate(sid, _forms()[form_id])


@router.post("/{form_id}")
def start_attempt(sid: str, form_id: FormId) -> dict:
    return _operate(sid, _forms()[form_id], start=True)


@router.put("/{form_id}/answers/{position}")
def save_answer(sid: str, form_id: FormId, position: Annotated[int, Field(ge=1, le=65)], answer: Answer) -> dict:
    return _operate(sid, _forms()[form_id], ref=answer, answer=(position, answer))


@router.post("/{form_id}/submit")
def submit_attempt(sid: str, form_id: FormId, attempt: AttemptRef) -> dict:
    return _operate(sid, _forms()[form_id], ref=attempt, submit=True)
