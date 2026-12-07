"""Read the T033 release and project its verified rules onto a registration catalogue."""

from __future__ import annotations

import copy
import csv
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from experiments.prototype_1_3 import ordinance
from experiments.prototype_1_3.graph import Course, KnowledgeGraph
from experiments.prototype_1_3.schemas import StudentProfile

NOT_PUBLISHED = "not published"
VERIFIED = "verified"
MISSING_SOURCE = "missing_source"
FIRST_YEAR = "all first-year courses passed"
SCALAR_SCOPES = {
    "credit_max_sem": "every B.Tech semester",
    "contact_hours_max_sem": "every B.Tech semester",
    "minor_cgpa": "applying for a minor in any other department",
    "online_credit_cap": "undergraduate students, whole programme",
}
KINDS = (*SCALAR_SCOPES, "prerequisite", "mutex", "open_elective", "minor", "elective_specialisation")


def _number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def _codes(value) -> bool:
    return isinstance(value, list) and all(isinstance(x, str) and x for x in value)


def _programme(value: str) -> str:
    name = value.strip().casefold()
    for prefix in ("b.tech in ", "b.tech ", "btech in ", "btech "):
        if name.startswith(prefix):
            return name.removeprefix(prefix)
    return name


def _has_value(kind: str, row: dict) -> bool:
    value = row.get("value")
    if kind in SCALAR_SCOPES:
        return (_number(value) and row.get("applies_to") == SCALAR_SCOPES[kind]
                and (kind != "minor_cgpa" or value <= 10))
    if kind == "prerequisite":
        return (
            (value == FIRST_YEAR and row.get("applies_to") == "registering for any third-year course")
            or (isinstance(value, dict) and bool(value.get("course")) and value.get("course") == row.get("applies_to")
                and _codes(value.get("requires")) and bool(value["requires"])
                and value["course"] not in value["requires"])
        )
    if kind == "mutex":
        return _codes(value) and len(value) == 2 and value[0] != value[1] and row.get("applies_to") == "same semester"
    if kind == "elective_specialisation":  # R049: how many specialisation courses, from which tracks
        return (isinstance(value, dict) and type(value.get("min_courses")) is int and value["min_courses"] > 0
                and _codes(value.get("tracks")) and bool(value["tracks"]))
    if kind == "open_elective":
        return (isinstance(value, dict) and bool(value.get("course")) and value.get("course") == row.get("applies_to")
                and (value.get("open_to") == "all" or _codes(value.get("open_to")))
                and _codes(value.get("excluded_programmes")))
    return (row.get("eligible_programmes") == "all except excluded_programmes"
            and _codes(row.get("excluded_programmes")) and _number(row.get("cgpa_min")) and row["cgpa_min"] <= 10
            and bool(_minor_courses(row)))


def _minor_courses(row: dict) -> set[str]:
    return {c["code"] for s in row.get("slots") or [] for c in s.get("courses") or [] if c.get("code")}


@dataclass(frozen=True)
class AcademicRule:
    kind: str
    rule_id: str | None
    state: str
    clause_ref: dict
    as_of: str | None
    row: dict

    @property
    def reference(self) -> str:
        return f"{self.rule_id} (clause {self.clause_ref.get('clause')}, as of {self.as_of})"

    def payload(self) -> dict:
        message = self.reference if self.state == VERIFIED else f"{self.kind}: verified rules are {NOT_PUBLISHED}."
        return {"kind": self.kind, "rule_id": self.rule_id, "state": self.state, "clause_ref": self.clause_ref,
                "as_of": self.as_of, "message": message}


def _record(kind: str, row: dict) -> AcademicRule:
    status = row.get("status", "published" if kind == "minor" else None)
    rule_id = row.get("minor_id" if kind == "minor" else "rule_id")
    ref = ({"source": row.get("source"), "clause": row.get("page")}
           if kind == "minor" and row else row.get("clause_ref") or {})
    as_of = row.get("as_of")
    state = "unverified"
    if status == NOT_PUBLISHED or row.get("value") == NOT_PUBLISHED or row.get("cgpa_min") == NOT_PUBLISHED:
        state = NOT_PUBLISHED
    elif (status in ("published", "team-confirmed") and str(row.get("verified_by") or "").strip()
          and rule_id and ref.get("source") and ref.get("clause") and as_of and row.get("condition") is None
          and (kind == "minor" or row.get("quoted_text")) and _has_value(kind, row)):
        state = VERIFIED
    return AcademicRule(kind, rule_id, state, ref, as_of, row)


def _read_rows(path: Path) -> list[dict]:
    try:
        data = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    return [json.loads(line) for line in data.splitlines() if line.strip()]


CODE_MAP = "course_code_map.csv"  # the release's real course code -> the graph's X-code (seed/rules/course_code_map.py)


def _read_aliases(path: Path) -> dict[str, tuple[str, ...]]:
    """Real code -> the graph codes standing for it. Rows the map could not settle (ambiguous, unmatched) are left out;
    a paired first-year row (CE1101|CE1201) maps both real codes to its one graph course."""
    try:
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
    except FileNotFoundError:
        return {}
    out: dict[str, set[str]] = {}
    for row in rows:
        if row.get("status") in ("matched", "paired") and row.get("x_code"):
            for real in (row.get("real_code") or "").split("|"):
                if real.strip():
                    out.setdefault(real.strip(), set()).add(row["x_code"])
    return {real: tuple(sorted(codes)) for real, codes in sorted(out.items())}


@dataclass(frozen=True)
class RuleRelease:
    rows: dict[str, tuple[AcademicRule, ...]]
    # The release names real course codes and the graph uses X-codes: every course-keyed rule is joined through this.
    aliases: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def codes(self, code: str) -> tuple[str, ...]:
        """A rule's course code and the graph codes it stands for."""
        return (code, *self.aliases.get(code, ()))

    @classmethod
    def load(cls, directory: Path) -> RuleRelease:
        rules = _read_rows(directory / "rule.jsonl")
        minors = _read_rows(directory / "minor.jsonl")
        grouped = {}
        for kind in KINDS:
            raw = minors if kind == "minor" else [r for r in rules if r.get("kind") == kind]
            rows = tuple(_record(kind, row) for row in raw) or (_record(kind, {}),)
            if kind in SCALAR_SCOPES and len(rows) != 1:
                # The current release defines one unconditional value per scalar. An ambiguous release cannot grant it.
                rows = tuple(AcademicRule(r.kind, r.rule_id, "unverified", r.clause_ref, r.as_of, r.row) for r in rows)
            grouped[kind] = rows
        return cls(grouped, _read_aliases(directory / CODE_MAP))

    def scalar(self, kind: str) -> AcademicRule | None:
        return next((r for r in self.rows[kind] if r.state == VERIFIED), None)

    def report(self, excluded: dict[str, str]) -> dict:
        return {"rules": [r.payload() for group in self.rows.values() for r in group],
                "unresolved": {code: why for code, why in excluded.items() if why.startswith(MISSING_SOURCE)}}

    def explanations(self, groups: list[str]) -> list[str]:
        return [r.reference for rows in self.rows.values() for r in rows
                if r.state == VERIFIED and r.rule_id in groups]


def _missing(kind: str, row: AcademicRule | None = None) -> str:
    scope = f" ({row.reference})" if row and row.rule_id else ""
    return f"{MISSING_SOURCE}: {kind}{scope} is unverified. Verified rules are {NOT_PUBLISHED}."


class Registration:
    """A read-only view of rule inputs for one profile, used by the solver and by the verifier."""

    def __init__(self, kg: KnowledgeGraph, profile: StudentProfile, release: RuleRelease | None):
        self.profile = profile
        self.release = release
        self.home = kg
        self.kg = kg
        self.programme = _programme(profile.programme)
        if release and kg.seed.get("course_programmes"):
            # The live programme view supplies fixed loads and slots. Use the shared catalogue to evaluate foreign
            # courses separately, while preserving that view for the student's degree requirements.
            self.kg = copy.copy(kg)
            shared = {row["code"]: Course(**row) for row in kg.seed["courses"]}
            self.kg.courses = {**shared, **kg.courses}
        self.minor_cutoff = release.scalar("minor_cgpa") if release else None
        self.total_cap = release.scalar("credit_max_sem") if release else None
        self.online_cap = release.scalar("online_credit_cap") if release else None
        self.contact_cap = release.scalar("contact_hours_max_sem") if release else None
        self._open = {} if not release else self._by_course("open_elective", self._rule_course)
        self._minors = {} if not release else self._by_course("minor", lambda row: _minor_courses(row.row))
        self._prereqs = {} if not release else self._by_course("prerequisite", self._rule_course)
        self._blanket = None if not release else next(
            (r for r in release.rows["prerequisite"] if r.state == VERIFIED and r.row.get("value") == FIRST_YEAR), None
        )
        self._mutex = [] if not release else [r for r in release.rows["mutex"] if _codes(r.row.get("value"))]

    def _by_course(self, kind, courses) -> dict[str, list[AcademicRule]]:
        result: dict[str, list[AcademicRule]] = {}
        for row in self.release.rows[kind]:
            for course in {code for real in courses(row) for code in self.release.codes(real)}:
                result.setdefault(course, []).append(row)
        return result

    @staticmethod
    def _rule_course(row: AcademicRule) -> tuple[str, ...]:
        value = row.row.get("value")
        code = value.get("course") if isinstance(value, dict) else row.row.get("applies_to")
        return (code,) if isinstance(code, str) and code else ()

    def foreign(self, course: Course) -> bool:
        if not self.release:
            return False
        if self.home.seed.get("course_programmes"):
            return course.code not in self.home.courses or course.course_type == "Registered"
        return self.home.programme is not None and not self.home.follows_programme(self.profile.programme)

    def _open_permission(self, course: Course) -> AcademicRule | None:
        for r in self._open.get(course.code, ()):
            if r.state == VERIFIED:
                listed = r.row["value"]["open_to"]
                excluded = r.row["value"]["excluded_programmes"]
                if (listed == "all" or self.programme in map(_programme, listed)) and self.programme not in map(_programme, excluded):
                    return r
        return None

    def open_elective(self, course: Course) -> bool:
        if self.foreign(course):
            return self._open_permission(course) is not None
        return course.course_type == "Open_Elective"

    def refusal(self, course: Course) -> str | None:
        if not self.release:
            return None
        code = course.code
        registered = code in self.profile.registered_courses
        foreign = self.foreign(course)
        if not registered and (foreign or course.course_type == "Minor") and not self._open_permission(course):
            if why := self._minor_refusal(course):
                return why
        if not registered and self.total_cap is None:
            home_requirement = (not foreign and self.home.follows_programme(self.profile.programme)
                                and course.semester is not None and course.semester >= self.profile.current_semester
                                and (course.course_type == "Core" or course.elective_slot))
            if not home_requirement:
                return _missing("credit_max_sem")
        if course.mode == "online" and not registered and self.online_cap is None:
            return _missing("online_credit_cap")
        if not registered:
            for row in self._prereqs.get(code, ()):
                if row.state != VERIFIED:
                    return _missing("prerequisite", row)
            for row in self._mutex:
                if row.state != VERIFIED and any(code in self.release.codes(c) for c in row.row["value"]):
                    return _missing("mutex", row)
            if self._blanket and course.semester is not None and course.semester >= ordinance.THIRD_YEAR_FIRST_SEM:
                if not self.home.follows_programme(self.profile.programme):
                    return _missing("first-year curriculum", self._blanket)
        return None

    def _eligible_minors(self, course: Course) -> list[AcademicRule]:
        return [r for r in self._minors.get(course.code, ()) if r.state == VERIFIED
                and self.programme not in map(_programme, r.row["excluded_programmes"])]

    def minor_minimum(self, course: Course) -> tuple[float, AcademicRule] | None:
        if self.minor_cutoff and (eligible := self._eligible_minors(course)):
            minor = min(eligible, key=lambda r: r.row["cgpa_min"])
            return max(minor.row["cgpa_min"], self.minor_cutoff.row["value"]), minor
        return None

    def minor_start(self, course: Course) -> tuple[int, AcademicRule] | None:
        if not self.release or (not self.foreign(course) and course.course_type != "Minor") or self._open_permission(course):
            return None
        starts = [(r.row["earliest_start_sem"], r) for r in self._eligible_minors(course)
                  if type(r.row.get("earliest_start_sem")) is int and r.row["earliest_start_sem"] > 0
                  and self.profile.cgpa >= r.row["cgpa_min"]]
        return min(starts, key=lambda pair: pair[0]) if starts else None

    def _minor_refusal(self, course: Course) -> str | None:
        rows = self._minors.get(course.code, ())
        if minimum := self.minor_minimum(course):
            min_cgpa, minor = minimum
            source = f"{self.minor_cutoff.reference}; {minor.reference}"
            if not self.profile.cgpa_known:
                return f"CGPA_UNKNOWN (min_cgpa {min_cgpa}) per {source}"
            if self.profile.cgpa < min_cgpa:
                return f"CGPA_BELOW_MIN ({self.profile.cgpa} < {min_cgpa}) per {source}"
            if not self.minor_start(course):
                return _missing("minor start semester", minor)
            return None
        if self._eligible_minors(course):
            return _missing("minor_cgpa", self.release.rows["minor_cgpa"][0])
        if rows:
            if pending := next((r for r in rows if r.state != VERIFIED), None):
                return _missing("minor", pending)
            return f"MINOR_PROGRAMME_EXCLUDED per {rows[0].reference}"
        electives = self._open.get(course.code, ())
        if electives and all(r.state == VERIFIED for r in electives):
            return f"OPEN_ELECTIVE_PROGRAMME_EXCLUDED per {electives[0].reference}"
        return _missing("open_elective or minor", next(iter(electives), None))

    def prerequisites(self, course: Course) -> dict[str, AcademicRule | None]:
        # The existing curriculum gate remains a conservative bound when a release is missing.
        prereqs = dict.fromkeys(course.prereqs)
        if self.release and self.home.seed.get("course_programmes"):
            prereqs = {p: None for p in course.prereqs if p not in course.first_year_prereqs}
            if course.first_year_prereqs:
                prereqs.update(dict.fromkeys(self.home.first_year_courses - {course.code}))
        elif self.foreign(course):
            prereqs = {p: None for p in course.prereqs if p not in course.first_year_prereqs}
        if self._blanket and course.semester is not None and course.semester >= ordinance.THIRD_YEAR_FIRST_SEM:
            prereqs.update({p: self._blanket for p in self.home.first_year_courses if p != course.code})
        for r in self._prereqs.get(course.code, ()):
            if r.state == VERIFIED:
                for real in r.row["value"]["requires"]:  # a graph course stands for the real one when the map has it
                    prereqs.update(dict.fromkeys(self.release.aliases.get(real) or (real,), r))
        return prereqs

    def mutexes(self) -> list[tuple[str, str, AcademicRule | None]]:
        pairs = {tuple(sorted(p)): None for p in (*self.profile.mutex_course_pairs, *self.home.mutex)}
        for r in self._mutex:
            if r.state == VERIFIED:
                a, b = (self.release.aliases.get(c) or (c,) for c in r.row["value"])
                for pair in {tuple(sorted((x, y))) for x in a for y in b if x != y}:
                    pairs[pair] = r
        return [(a, b, source) for (a, b), source in sorted(pairs.items())]

    def online_completed(self) -> float:
        return sum(self.kg.courses[c].credits for c in self.profile.completed_courses
                   if c in self.kg.courses and self.kg.courses[c].mode == "online")
