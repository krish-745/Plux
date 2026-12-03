"""Backlog inputs and timing shared by the semester planner and its verifier."""

from collections import Counter

from experiments.prototype_1.ordinance import FIRST_YEAR_LAST_SEM, MAX_SUMMER_COURSES, THIRD_YEAR_FIRST_SEM
from experiments.prototype_1.schemas import StudentProfile


class Recovery:
    def __init__(self, profile: StudentProfile, kg):
        matching_programme = kg.follows_programme(profile.programme)
        self.failed = {code: sem for code, sem in profile.failed_courses.items()
                       if matching_programme and code in kg.courses and 1 <= sem < profile.current_semester}
        self.pending = self.failed.keys() - profile.completed_courses.keys()
        self.prerequisites = {code: set(course.prereqs) for code, course in kg.courses.items()}
        if self.failed:
            first_year = {
                code for code in self.failed
                if (kg.courses[code].course_type == "Core" or kg.courses[code].elective_slot)
                and kg.courses[code].semester in range(1, FIRST_YEAR_LAST_SEM + 1)
            }
            for code, course in kg.courses.items():
                if course.semester is not None and course.semester >= THIRD_YEAR_FIRST_SEM:
                    self.prerequisites[code].update(first_year)
        self.affected = self._dependents(self.failed.keys(), profile.completed_courses)

    def _dependents(self, roots, completed) -> dict[str, set[str]]:
        affected: dict[str, set[str]] = {}
        while True:
            changed = False
            for code, prereqs in self.prerequisites.items():
                if code in completed:
                    continue
                sources = set(prereqs & roots)
                for prereq in prereqs - completed.keys():
                    sources.update(affected.get(prereq, ()))
                if sources - affected.get(code, set()):
                    affected.setdefault(code, set()).update(sources)
                    changed = True
            if not changed:
                return affected

    def regular_offerings(self, course, profile: StudentProfile) -> list[int]:
        if course.code in self.pending:
            terms = [self.failed[course.code] + 2]
        else:
            start = max(profile.current_semester, course.semester or 1)
            terms = range(start, profile.last_semester + 1)
        return [
            sem for sem in terms
            if profile.current_semester <= sem <= profile.last_semester
            and (sem in course.offered_semesters if course.offered_semesters is not None
                 else course.semester_offered in ("Both", "Odd" if sem % 2 else "Even"))
        ]

    def summer_repeats(self, profile: StudentProfile, kg) -> dict[str, int]:
        repeats = {}
        load = Counter({
            term: sum(route == "supplementary_exam" for route in options.values())
            for term, options in profile.summer_recovery.items()
        })
        # Reserve limited summer slots for backlogs with no regular offering first.
        priority = sorted(self.pending, key=lambda code: (bool(self.regular_offerings(kg.courses[code], profile)), code))
        for code in priority:
            failed_in = self.failed[code]
            after_semester = failed_in + failed_in % 2
            if (profile.current_semester - 1 <= after_semester <= profile.last_semester
                    and profile.summer_recovery.get(after_semester, {}).get(code) == "repeat"
                    and load[after_semester] < MAX_SUMMER_COURSES):
                repeats[code] = after_semester
                load[after_semester] += 1
        return repeats

    def conditional_courses(self, semesters) -> dict[str, list[str]]:
        return {
            code: sorted(dependencies)
            for codes in semesters.values()
            for code in codes
            if (dependencies := self.affected.get(code, set()) & self.pending)
        }
