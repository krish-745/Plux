from dataclasses import dataclass

from kg.paper_signals import Result


@dataclass(frozen=True)
class Candidate:
    item_id: str
    bank_version: str
    course_code: str
    exam_kind: str
    format: str
    marks: float
    source: str
    year: int | None
    eligible: bool


@dataclass(frozen=True)
class Slot:
    format: str
    marks: float


@dataclass(frozen=True)
class MockSpec:
    duration_s: int
    slots: tuple
    total_marks: float


def practice_set(course_code: str, exam_kind: str, blueprint: list[Slot], candidates) -> Result:
    if not blueprint:
        return Result("unavailable", "empty blueprint", None)

    pool = [c for c in candidates if c.eligible and c.course_code == course_code
            and (c.source == "generated" or
                 (c.source == "pyq" and c.exam_kind == exam_kind and c.year is not None))]
    used = set()
    chosen = []
    for slot in blueprint:
        matching = sorted(
            (c for c in pool if c.item_id not in used and c.format == slot.format
             and c.marks == slot.marks),
            key=lambda c: (c.source != "pyq", c.year is None,
                           -(c.year or 0), c.item_id, c.bank_version),
        )
        if not matching:
            return Result("unavailable", "no eligible candidate for every blueprint slot", None)
        item = matching[0]
        used.add(item.item_id)
        chosen.append({
            "item_id": item.item_id,
            "bank_version": item.bank_version,
            "format": item.format,
            "marks": item.marks,
            "label": f"past paper, {item.year}" if item.source == "pyq" else "generated",
        })
    return Result("ok", "", chosen)


def mock_spec(exam_date, duration_s, blueprint: list[Slot], practice: Result,
              spike_passed: bool, today) -> Result:
    if not spike_passed:
        return Result("blocked", "spike check did not pass", None)
    if exam_date is not None and today is not None and exam_date < today:
        return Result("empty", "exam date is before today", None)
    if (exam_date is None or duration_s is None or duration_s <= 0 or not blueprint
            or practice.state != "ok" or practice.data is None
            or len(practice.data) != len(blueprint)):
        return Result("unavailable", "date, duration, blueprint, or complete practice set missing", None)
    return Result("unavailable", "timed mock not built yet", None)
