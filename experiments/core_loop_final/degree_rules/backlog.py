"""Backlog inputs and timing shared by the semester planner and its verifier."""

from collections import Counter

from experiments.core_loop_final.degree_rules.ordinance import (
    FIRST_YEAR_LAST_SEM, MAX_SUMMER_COURSES, MIN_CPI, PASS_GRADE_POINT, THIRD_YEAR_FIRST_SEM,
)
from experiments.core_loop_final.degree_rules.schemas import StudentProfile


class Recovery:
    def __init__(self, profile: StudentProfile, kg):
        matching_programme = kg.follows_programme(profile.programme)
        self.dd_improvements = {
            code for code in profile.approved_dd_improvements & kg.courses.keys()
            if round(profile.completed_courses.get(code, 0), 6) == PASS_GRADE_POINT / 10
        } if profile.cgpa_known and profile.cgpa < MIN_CPI else set()
        self.failed = {code: sem for code, sem in profile.failed_courses.items()
                       if matching_programme and code in kg.courses and 1 <= sem < profile.current_semester}
        completed_slots = {
            kg.courses[code].elective_slot
            for code in profile.completed_courses
            if code in kg.courses and kg.courses[code].elective_slot
        }
        self.unrecorded_grade_changes = {
            code for code in profile.academic_records.pending_grade_changes
            if matching_programme and code in kg.courses and code not in profile.completed_courses
        }
        debarred = {
            code for code in profile.academic_records.attendance_debarred_courses
            if matching_programme and code in kg.courses and code not in profile.completed_courses
        }
        self.pending = {
            code for code in (self.failed.keys() | debarred) - profile.completed_courses.keys()
            if kg.courses[code].elective_slot not in completed_slots
        }
        self.first_year_attendance_holds = {
            code for code in (debarred & self.pending) - profile.approved_first_year_hod_exceptions
            if (kg.courses[code].course_type == "Core" or kg.courses[code].elective_slot)
            and kg.courses[code].semester in range(1, FIRST_YEAR_LAST_SEM + 1)
        }
        self.first_year_clearance_holds = self.first_year_attendance_holds | (
            profile.unverified_first_year_courses - profile.approved_first_year_hod_exceptions
            - profile.completed_courses.keys()
        )
        self.pending_elective_slots = {
            kg.courses[code].elective_slot for code in self.pending
            if kg.courses[code].elective_slot
        }
        self.prerequisites = {code: set(course.prereqs) for code, course in kg.courses.items()}
        if self.failed:
            first_year = {
                code for code in self.failed
                if code not in profile.approved_first_year_hod_exceptions
                and (kg.courses[code].course_type == "Core" or kg.courses[code].elective_slot)
                and kg.courses[code].semester in range(1, FIRST_YEAR_LAST_SEM + 1)
            }
            for code, course in kg.courses.items():
                if course.semester is not None and course.semester >= THIRD_YEAR_FIRST_SEM:
                    self.prerequisites[code].update(first_year)
        self.affected = self._dependents(self.failed.keys() | debarred | self.unrecorded_grade_changes, profile.completed_courses)

    def blocks_registration(self, course, semester: int) -> bool:
        return bool(self.first_year_clearance_holds) and (course.semester or semester) >= THIRD_YEAR_FIRST_SEM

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
        if course.code in self.failed:
            start = max(profile.current_semester, self.failed[course.code] + 1)
        elif course.code in self.pending or course.code in self.dd_improvements:
            start = max(profile.current_semester, profile.elapsed_term(course.semester or 0) + 1)
        else:
            start = max(profile.current_semester, course.semester or 1)
        terms = range(start, profile.last_semester + 1)
        if course.code in self.pending and (course.semester or 0) in range(1, FIRST_YEAR_LAST_SEM + 1):
            return [
                sem for sem in terms if sem not in profile.withdrawal_terms
                and course.code in profile.approved_backlog_offerings.get(sem, ())
            ]
        return [
            sem for sem in terms
            if profile.current_semester <= sem <= profile.last_semester
            and sem not in profile.withdrawal_terms
            and (
                (course.code in self.pending and course.code in profile.approved_backlog_offerings.get(sem, ()))
                or (sem in course.offered_semesters if course.offered_semesters is not None
                    else course.semester_offered in ("Both", "Odd" if sem % 2 else "Even"))
            )
        ]

    def cap_exempt_repeats(self, profile: StudentProfile, semester: int) -> set[str]:
        approved = profile.approved_backlog_offerings.get(semester, set())
        legacy = profile.approved_backlog_cap_exemptions.get(semester, set())
        return self.dd_improvements | self.pending.intersection(approved | legacy)

    def _summer_options(self, profile: StudentProfile, kg, route: str):
        first_summer = max(2, profile.current_semester - 1)
        for term, options in sorted(profile.summer_recovery.items()):
            if term % 2 or not first_summer <= term <= profile.last_semester:
                continue
            for code in sorted(self.pending & options.keys()):
                course = kg.courses[code]
                failed_in = self.failed.get(code, profile.elapsed_term(course.semester or 0))
                if (options[code] == route and failed_in <= term and course.has_theory
                        and course.course_type not in ("Lab", "EAA")):
                    yield code, term

    def supplementary_exams(self, profile: StudentProfile, kg) -> dict[str, int]:
        exams = {}
        load = Counter()
        for code, term in self._summer_options(profile, kg, "supplementary_exam"):
            if code not in exams and code not in profile.used_supplementary_attempts and load[term] < MAX_SUMMER_COURSES:
                exams[code] = term
                load[term] += 1
        return exams

    def summer_repeats(self, profile: StudentProfile, kg) -> dict[str, int]:
        repeats = {}
        exams = self.supplementary_exams(profile, kg)
        load = Counter(exams.values())
        offerings: dict[str, list[int]] = {}
        for code, term in self._summer_options(profile, kg, "repeat"):
            failed_in = self.failed.get(code)
            first_year_course = (kg.courses[code].semester or 0) in range(1, FIRST_YEAR_LAST_SEM + 1)
            if not first_year_course and failed_in is not None and term != failed_in + failed_in % 2:
                continue
            if code not in exams and (first_year_course or term not in profile.confirmed_summer_offerings
                                      or code in profile.confirmed_summer_offerings[term]):
                offerings.setdefault(code, []).append(term)
        # Reserve limited summer slots for backlogs with no regular offering first.
        priority = sorted(offerings, key=lambda code: (bool(self.regular_offerings(kg.courses[code], profile)), code))
        for code in priority:
            for term in offerings[code]:
                if load[term] < MAX_SUMMER_COURSES:
                    repeats[code] = term
                    load[term] += 1
                    break
        return repeats

    def conditional_courses(self, semesters) -> dict[str, list[str]]:
        waiting = self.pending | self.unrecorded_grade_changes
        return {
            code: sorted(dependencies)
            for codes in semesters.values()
            for code in codes
            if (dependencies := self.affected.get(code, set()) & waiting)
        }
