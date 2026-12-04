"""Streaming, read-only adapters for the supplied research archives.

These are observational records, not mastery labels. Source row order is retained;
callers must establish chronological order and data-use permissions before analysis.
No files are extracted or written. Duplicate ASSISTments IDs are tracked in memory,
so memory grows with the number of distinct problem logs, not the size of the CSV.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
import zipfile
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

ADAPTER_VERSION = "1"


@dataclass(frozen=True)
class Event:
    source: str
    member: str
    source_row: int
    event_id: str | None
    learner: str | None
    item: str | None
    skills: tuple[str, ...]
    outcome: int | None
    score: Decimal | None
    attempt: int | None
    hints: int | None
    timestamp: str | None
    duration_ms: int | None
    item_type: str | None
    eligible_practice: bool
    eligible_proof: bool = False
    eligible_review: bool = False
    raw_fields: tuple[tuple[str, str], ...] = ()
    limitations: tuple[str, ...] = ()


def sha256(path):
    """Hash the original archive without reading it into memory."""
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _text(row, key):
    return (row.get(key) or "").strip() or None


def _integer(value):
    try:
        n = int(value)
        return n if n >= 0 else None
    except (ValueError, TypeError):
        return None


def _decimal(value):
    try:
        n = Decimal(value)
        return n if n.is_finite() else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def _id(source, kind, value):
    return f"{source}:{kind}:{value}" if value else None


def _rows(archive, member):
    with archive.open(member) as binary, io.TextIOWrapper(binary, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError(f"invalid CSV header in {member}")
        for line, row in enumerate(reader, 2):
            if None in row:
                raise ValueError(f"malformed CSV row {line} in {member}")
            yield line, row


def iter_assistments(path, member=None):
    """Yield source rows from the 2012–13 CSV, including duplicate skill rows.

    Only original, unique log IDs with binary outcomes, explicit zero hints and
    exactly one attempt qualify for practice replay. Proof/review are never inferred.
    The first row of a repeated ID may already have been yielded; consumers needing
    all tags should group by event_id and must not count it more than once.
    """
    source = "assistments-2012-13"
    with zipfile.ZipFile(path) as archive:
        candidates = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        if member is None:
            if len(candidates) != 1:
                raise ValueError("select an ASSISTments CSV member explicitly")
            member = candidates[0]
        seen = set()
        for number, row in _rows(archive, member):
            required = {
                "problem_log_id",
                "user_id",
                "problem_id",
                "skill_id",
                "correct",
                "original",
                "hint_count",
                "attempt_count",
            }
            if not required.issubset(row):
                raise ValueError("missing required ASSISTments columns")
            log = _text(row, "problem_log_id")
            duplicate = log in seen if log else False
            if log:
                seen.add(log)
            learner = _id(source, "learner", _text(row, "user_id"))
            item = _id(source, "item", _text(row, "problem_id"))
            skill = _id(source, "skill", _text(row, "skill_id"))
            correct = _text(row, "correct")
            outcome = int(correct) if correct in ("0", "1") else None
            hints = _integer(_text(row, "hint_count"))
            attempt = _integer(_text(row, "attempt_count"))
            eligible = bool(
                log
                and learner
                and item
                and skill
                and outcome is not None
                and _text(row, "original") == "1"
                and not duplicate
                and hints == 0
                and attempt == 1
                and _text(row, "bottom_hint") in (None, "0")
            )
            yield Event(
                source,
                member,
                number,
                _id(source, "event", log),
                learner,
                item,
                (skill,) if skill else (),
                outcome,
                Decimal(outcome) if outcome is not None else None,
                attempt,
                hints,
                _text(row, "start_time"),
                _integer(_text(row, "ms_first_response")),
                _text(row, "problem_type"),
                eligible,
                raw_fields=tuple(row.items()),
                limitations=(
                    "source order is not verified chronology",
                    "hint and attempt counts may include later actions",
                    "duplicate skill rows must be grouped by event ID",
                ),
            )


_COURSE_MEMBER = re.compile(r"(?:^|/)(?:Lernstandquiz\d+|Scheinquizze)Transform(?:2023|2024)?\.csv$", re.I)


def course_members(path):
    """List original transformed quiz tables, excluding derived train/test tables."""
    with zipfile.ZipFile(path) as archive:
        return tuple(sorted(n for n in archive.namelist() if _COURSE_MEMBER.search(n)))


def iter_course_archive(path, members=None):
    """Yield transformed course rows; their observation semantics are unverified.

    Scores are preserved as fractions where valid. Attempts, quiz, and source
    order are not assumed to identify first independent responses or timestamps.
    A member name scopes learner IDs because cross-file linkage is unverified.
    """
    source = "course-archive"
    selected = course_members(path) if members is None else tuple(members)
    if len(set(selected)) != len(selected):
        raise ValueError("duplicate course member")
    with zipfile.ZipFile(path) as archive:
        for member in selected:
            if not _COURSE_MEMBER.search(member):
                raise ValueError(f"not a transformed course table: {member}")
            for number, row in _rows(archive, member):
                required = {"StudentId", "Skill", "Item", "ArchievedPoints", "TotalPoints", "Attempt", "Quiz"}
                if not required.issubset(row):
                    raise ValueError("missing required course columns")
                points = _decimal(_text(row, "ArchievedPoints"))
                total = _decimal(_text(row, "TotalPoints"))
                score = (
                    points / total
                    if (points is not None and total is not None and total > 0 and 0 <= points <= total)
                    else None
                )
                skill = _id(source, "skill", _text(row, "Skill"))
                learner_value = _text(row, "StudentId")
                yield Event(
                    source,
                    member,
                    number,
                    None,
                    _id(source, "learner", f"{member}:{learner_value}") if learner_value else None,
                    _id(source, "item", f"{member}:{_text(row, 'Item')}") if _text(row, "Item") else None,
                    (skill,) if skill else (),
                    (0 if points == 0 else 1 if points == total else None) if score is not None else None,
                    score,
                    _integer(_text(row, "Attempt")),
                    None,
                    None,
                    None,
                    _text(row, "ItemType"),
                    False,
                    raw_fields=tuple(row.items()),
                    limitations=(
                        "transformed data; first response and assistance unknown",
                        "timestamps and cross-file identity unverified",
                    ),
                )
