"""DBE-KT22 answers -> memory cards, the way the core loop builds them (README.md section 3).

Reads the CSV zip in place (it never enters the repo: the licence forbids redistribution). One card per
(student, skill). Each answer gets a grade from the core loop's rule (experiments/core_loop_final/reviews.py):
Again (wrong), Hard (right with a hint, or slower than 1.5x the question's median time), Good. A target is the
first answer on a later calendar day (Sydney time): those are the reviews every model is scored on.
"""

from __future__ import annotations

import csv
import hashlib
import io
import statistics
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

DEFAULT_ZIP = Path.home() / "Downloads" / "Data4FSRS" / "2_DBE_KT22_datafiles_100102_csv.zip"
LOCAL_TZ = ZoneInfo("Australia/Sydney")  # the students' clock; the file stores US Pacific server time
SLOW_RATIO = 1.5  # config.py slow_ratio
SLIP = 0.05  # engine/fsrs.py SLIP
AGAIN, HARD, GOOD = 1, 2, 3


@dataclass
class Answer:
    student: str
    question: str
    at: datetime  # Sydney local time, tz-aware
    correct: bool
    hint: bool
    seconds: float | None  # None when end <= start


@dataclass
class Dataset:
    answers: list[Answer]
    q_kcs: dict[str, list[str]]
    n_options: dict[str, int]
    first_year: dict[str, int]
    sha256: str
    dropped_hidden: int
    stats: dict = field(default_factory=dict)


def _parse(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S.%f %z").astimezone(LOCAL_TZ)


def load(zip_path: Path = DEFAULT_ZIP) -> Dataset:
    raw = Path(zip_path).read_bytes()
    z = zipfile.ZipFile(io.BytesIO(raw))

    def rows(name):
        return csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8"))

    q_kcs: dict[str, list[str]] = defaultdict(list)
    for r in rows("Question_KC_Relationships.csv"):
        q_kcs[r["question_id"]].append(r["knowledgecomponent_id"])
    n_options: dict[str, int] = defaultdict(int)
    for r in rows("Question_Choices.csv"):
        n_options[r["question_id"]] += 1

    answers, hidden = [], 0
    for r in rows("Transaction.csv"):
        if r["is_hidden"] == "true":  # 21 accounts answering all 212 questions in a minute: staff/test accounts
            hidden += 1
            continue
        start, end = _parse(r["start_time"]), _parse(r["end_time"])
        sec = (end - start).total_seconds()
        answers.append(
            Answer(
                r["student_id"],
                r["question_id"],
                start,
                r["answer_state"] == "true",
                r["hint_used"] == "true",
                sec if sec > 0 else None,
            )
        )
    answers.sort(key=lambda a: (a.student, a.at))
    first_year: dict[str, int] = {}
    for a in answers:
        first_year[a.student] = min(first_year.get(a.student, 9999), a.at.year)
    return Dataset(answers, dict(q_kcs), dict(n_options), first_year, hashlib.sha256(raw).hexdigest(), hidden)


def median_seconds(answers: list[Answer], students: set[str]) -> tuple[dict[str, float], float]:
    """Each question's median answer time over the given (training) students only, plus a global fallback."""
    by_q: dict[str, list[float]] = defaultdict(list)
    for a in answers:
        if a.student in students and a.seconds is not None:
            by_q[a.question].append(a.seconds)
    every = [x for v in by_q.values() for x in v]
    return {q: statistics.median(v) for q, v in by_q.items()}, statistics.median(every)


def grade(a: Answer, med: dict[str, float], fallback: float) -> int:
    if not a.correct:
        return AGAIN
    slow = a.seconds is not None and a.seconds > SLOW_RATIO * med.get(a.question, fallback)
    return HARD if (a.hint or slow) else GOOD


@dataclass
class Batch:
    """Cards padded to one array each. Column 0 is the card's first answer; `active` marks real events.

    t: days since the previous event on the card; same_day: that previous event was the same local date;
    target: first answer of a later day (scored); y: that answer was right; guess: 1 / number of options."""

    students: np.ndarray  # (n,) student id per card
    grades: np.ndarray  # (n, L) int
    t: np.ndarray  # (n, L) float days
    same_day: np.ndarray  # (n, L) bool
    target: np.ndarray  # (n, L) bool
    y: np.ndarray  # (n, L) float 0/1
    guess: np.ndarray  # (n, L) float
    active: np.ndarray  # (n, L) bool
    histories: list  # per card: list of (local datetime, grade, correct) for the engine cross-check


def build(ds: Dataset, students: set[str], med: dict[str, float], fallback: float, same_day: bool) -> Batch:
    """same_day=False: only each day's first answer (the core loop's card). True: every answer feeds the model
    (FSRS-7's strength); targets are identical in both modes."""
    cards: dict[tuple[str, str], list[Answer]] = defaultdict(list)
    for a in ds.answers:
        if a.student in students:
            for kc in ds.q_kcs.get(a.question, []):
                cards[(a.student, kc)].append(a)
    seqs = []
    for (stu, _), ans in cards.items():
        ans.sort(key=lambda a: a.at)
        days = {a.at.date() for a in ans}
        if len(days) < 2:
            continue  # nothing to score
        ev, last_day = [], None
        for a in ans:
            first_of_day = a.at.date() != last_day
            if same_day or first_of_day:
                ev.append((a, first_of_day and last_day is not None))
            last_day = a.at.date()
        seqs.append((stu, ev))
    n, L = len(seqs), max(len(e) for _, e in seqs)
    G = np.ones((n, L), dtype=np.int64)
    T = np.zeros((n, L))
    SD = np.zeros((n, L), dtype=bool)
    TG = np.zeros((n, L), dtype=bool)
    Y = np.zeros((n, L))
    GU = np.full((n, L), 0.25)
    A = np.zeros((n, L), dtype=bool)
    hist, studs = [], []
    for i, (stu, ev) in enumerate(seqs):
        studs.append(stu)
        h = []
        for j, (a, is_target) in enumerate(ev):
            G[i, j] = grade(a, med, fallback)
            A[i, j] = True
            if j:
                prev = ev[j - 1][0].at
                T[i, j] = (a.at - prev).total_seconds() / 86400
                SD[i, j] = a.at.date() == prev.date()
            TG[i, j] = is_target
            Y[i, j] = float(a.correct)
            GU[i, j] = 1.0 / max(ds.n_options.get(a.question, 4), 1)
            h.append((a.at.replace(tzinfo=None), int(G[i, j]), a.correct))
        hist.append(h)
    return Batch(np.array(studs), G, T, SD, TG, Y, GU, A, hist)


def p_correct(recall: np.ndarray, guess: np.ndarray) -> np.ndarray:
    """Chance of a right answer: a forgotten skill can still be guessed, a known one can slip (engine/fsrs.py)."""
    return guess + (1 - guess - SLIP) * recall
