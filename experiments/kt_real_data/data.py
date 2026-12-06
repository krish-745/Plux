"""DBE-KT22 as a stream of first-try answers per (student, skill) (README.md section 2).

Reads the CSV zip in place (never copied into the repo: the licence forbids redistribution). Same cleaning as
experiments/fsrs_real_data: hidden staff/test rows dropped, times in Sydney local time. A question tagged with several
skills gives one event per skill, as the core loop would (each skill has its own state); README section 2 also
reports the single-skill subset.
"""

from __future__ import annotations

import csv
import hashlib
import io
import random
import statistics
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

DEFAULT_ZIP = Path.home() / "Downloads" / "Data4FSRS" / "2_DBE_KT22_datafiles_100102_csv.zip"
LOCAL_TZ = ZoneInfo("Australia/Sydney")
SEED, N_FOLDS = 20261206, 5
# authored difficulty 1/2/3 -> the core loop's 1-10 authored scale (items.to_b maps that to a logit)
AUTHORED_TO_10 = {1: 3.0, 2: 5.5, 3: 8.0}


@dataclass(frozen=True)
class Event:
    student: str
    skill: str
    question: str
    at: datetime
    y: int  # 1 right on the first try
    hint: bool
    seconds: float | None
    changed: bool  # changed the selected option before submitting (selection_change > 1)
    n_options: int
    authored: int  # 1-3
    n_skills: int  # skills tagged on this question


@dataclass
class Data:
    events: list[Event]  # sorted by (student, at, skill)
    first_year: dict[str, int]
    median_s: dict[str, float]  # per question, all students (used only for "slow"; README section 3 explains)
    sha256: str
    dropped_hidden: int
    dropped_repeats: int


def _parse(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S.%f %z").astimezone(LOCAL_TZ)


def load(zip_path: Path = DEFAULT_ZIP) -> Data:
    raw = Path(zip_path).read_bytes()
    z = zipfile.ZipFile(io.BytesIO(raw))

    def rows(name):
        return csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8"))

    q_kcs: dict[str, list[str]] = defaultdict(list)
    for r in rows("Question_KC_Relationships.csv"):
        q_kcs[r["question_id"]].append(r["knowledgecomponent_id"])
    n_opt: dict[str, int] = defaultdict(int)
    for r in rows("Question_Choices.csv"):
        n_opt[r["question_id"]] += 1
    authored = {r["id"]: int(r["difficulty"]) for r in rows("Questions.csv")}

    tx, hidden = [], 0
    for r in rows("Transaction.csv"):
        if r["is_hidden"] == "true":
            hidden += 1
            continue
        start, end = _parse(r["start_time"]), _parse(r["end_time"])
        sec = (end - start).total_seconds()
        tx.append((r["student_id"], start, r["question_id"], r["answer_state"] == "true", r["hint_used"] == "true",
                   sec if sec > 0 else None, int(r["selection_change"] or 1) > 1))
    tx.sort(key=lambda t: (t[0], t[1]))
    seen, events, repeats = set(), [], 0
    by_q: dict[str, list[float]] = defaultdict(list)
    for st, at, q, ok, hint, sec, changed in tx:
        if (st, q) in seen:  # only first tries: a repeat of the same question is not fresh evidence
            repeats += 1
            continue
        seen.add((st, q))
        if sec is not None:
            by_q[q].append(sec)
        kcs = sorted(q_kcs.get(q, []))
        for kc in kcs:
            events.append(Event(st, kc, q, at, int(ok), hint, sec, changed, max(2, n_opt.get(q, 4)),
                                authored.get(q, 2), len(kcs)))
    first_year: dict[str, int] = {}
    for e in events:
        first_year[e.student] = min(first_year.get(e.student, 9999), e.at.year)
    med = {q: statistics.median(v) for q, v in by_q.items()}
    return Data(events, first_year, med, hashlib.sha256(raw).hexdigest(), hidden, repeats)


def splits(d: Data) -> dict[str, tuple[set[str], set[str]]]:
    """5 folds grouped by student (same seed as the FSRS study) plus the year split."""
    studs = sorted(d.first_year)
    rng = random.Random(SEED)
    rng.shuffle(studs)
    out = {}
    for k in range(N_FOLDS):
        test = set(studs[k::N_FOLDS])
        out[f"cv{k}"] = (set(studs) - test, test)
    out["year"] = ({s for s, y in d.first_year.items() if y <= 2020}, {s for s, y in d.first_year.items() if y >= 2021})
    return out


def streams(events: list[Event], students: set[str]) -> dict[tuple[str, str], list[Event]]:
    """(student, skill) -> that student's answers on the skill, in time order."""
    out: dict[tuple[str, str], list[Event]] = defaultdict(list)
    for e in events:
        if e.student in students:
            out[(e.student, e.skill)].append(e)
    return out
