"""Module 1: data contracts shared by every stage (docs/reading/adaptation_implementation.md).

Change 3: onboarding claims (self-declared skills, earlier course grades) live on
StudentProfile and seed priors once. EvidenceEvent only carries what happens after onboarding.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from experiments.core_loop_final.degree_rules.ordinance import MAX_DEGREE_SEMESTERS, NORMAL_DEGREE_SEMESTERS

SignalType = Literal["diagnostic_quiz", "active_exercise", "tma_project", "final_exam", "module_completion"]
Domain = Literal["STEM", "Humanities"]


class EvidenceEvent(BaseModel):
    event_id: int
    student_id: str
    node_id: str  # micro-topic (or course) the evidence is about
    item_id: str | None = None  # the question or exercise, for item difficulty
    signal_type: SignalType
    raw_score: float = Field(0.0, ge=0, le=100)
    attempts: int = Field(1, ge=1)
    time_spent_mins: float = Field(0.0, ge=0)
    expected_time_mins: float = Field(10.0, gt=0)
    assessment_weight: float = Field(0.0, ge=0, le=100)
    timestamp_days: float = Field(0.0, ge=0)


class SkillKTState(BaseModel):
    skill_id: str
    domain: Domain = "STEM"
    alpha: float
    beta: float
    p_mastery: float = Field(ge=0, le=1)
    assessments_taken: int = 0
    consecutive_misses: int = 0
    module_completed: bool = False
    last_y_eff: float | None = None  # the latest assessed result, after the attempt and time penalties
    last_timestamp_days: float = 0.0
    # used only by the power-law forgetting variants (kt_variants.py); the baseline engine ignores them
    stability_days: float = 30.0
    prior_mean: float = 0.5
    predicted_mean: float = 0.5
    lcb_25: float = 0.0
    conformal_ci_90: tuple[float, float] = (0.0, 1.0)
    routine_unlocked: bool = False
    proficiency_demonstrated: bool = False
    # used by the D017 rules (settings.py); the baseline rules ignore them
    elo_theta: float = 0.0  # online Elo ability on the logit scale
    passed_items: list[str] = []  # distinct items answered at or above the pass line
    run: int = 0  # right answers in a row now
    ever_run: bool = False  # has the student ever had three right in a row on this topic
    review_k: int = 0  # steps up the review ladder
    next_review_day: float | None = None  # when a proven topic is next due a check


class MinorChoiceGroup(BaseModel):
    minor_id: str
    courses: tuple[str, ...]


class AcademicRecords(BaseModel):
    registration_cleared: bool | None = None
    add_drop_open: bool | None = None
    attendance_debarred_courses: set[str] = Field(default_factory=set)
    pending_grade_changes: set[str] = Field(default_factory=set)
    dapc_iapc_continuation_approved: bool | None = None
    degree_extension_approved_through: int | None = Field(
        default=None, gt=NORMAL_DEGREE_SEMESTERS, le=MAX_DEGREE_SEMESTERS,
    )
    dues_cleared: bool | None = None
    disciplinary_resolved: bool | None = None
    board_approved: bool | None = None

    @property
    def last_permitted_semester(self) -> int:
        return self.degree_extension_approved_through or NORMAL_DEGREE_SEMESTERS


def elapsed_term(curriculum_term: int, withdrawal_terms: set[int]) -> int:
    """Map an instructional semester onto the elapsed semester timeline."""
    for term in sorted(withdrawal_terms):
        if term > curriculum_term:
            break
        curriculum_term += 1
    return curriculum_term


class StudentProfile(BaseModel):
    student_id: str
    programme: str
    year: int
    cgpa: float
    cgpa_known: bool = True  # False when the student did not disclose it and cgpa is a placeholder
    consecutive_low_cpi_semesters: int = 0  # earlier semesters that ended with a CPI under 5.0 (12.1(a))
    approved_overloads: dict[int, str] = {}  # recorded academic approval: semester -> extra course code
    approved_backlog_cap_exemptions: dict[int, set[str]] = Field(default_factory=dict)
    approved_backlog_offerings: dict[int, set[str]] = Field(default_factory=dict)
    approved_first_year_hod_exceptions: set[str] = Field(default_factory=set)
    unverified_first_year_courses: set[str] = Field(default_factory=set)
    approved_dd_improvements: set[str] = Field(default_factory=set)
    dept_elective_offerings: dict[str, Literal["confirmed", "cancelled", "tentative"]] = Field(default_factory=dict)
    approved_sem7_internship: bool = False
    sem7_internship_online_electives: dict[str, str] = Field(default_factory=dict)  # course -> mapped IDE slot
    summer_internship_completed: bool = False
    project_stages: tuple[str, str] | None = None
    curriculum_version: str = "NEP-2020"
    econ_specialization_track: str | None = None
    required_graduation_credits: float | None = Field(default=None, ge=0.0)
    enforce_graduation_credits: bool = False
    academic_records: AcademicRecords = Field(default_factory=AcademicRecords)
    approved_minor_additions: dict[int, dict[str, str]] = Field(default_factory=dict)
    recorded_minor_id: str | None = None
    completed_minor_courses: set[str] = Field(default_factory=set)
    minor_choice_groups: dict[str, MinorChoiceGroup] = Field(default_factory=dict)
    failed_courses: dict[str, int] = {}  # course code -> most recent failed regular semester
    # Announced options by the regular semester immediately before summer.
    summer_recovery: dict[int, dict[str, Literal["repeat", "supplementary_exam"]]] = {}
    used_supplementary_attempts: set[str] = Field(default_factory=set)
    junior_batch_exams: dict[str, Literal["exam_only", "attend_classes"]] = Field(default_factory=dict)
    confirmed_summer_offerings: dict[int, set[str]] = Field(default_factory=dict)
    goal_id: str
    completed_courses: dict[str, float] = {}  # course code -> grade in [0, 1]
    self_declared_skills: dict[str, float] = {}  # micro id -> claimed level in [0, 1]
    weekly_hours_available: float = 8.0
    mutex_course_pairs: list[tuple[str, str]] = []
    preferred_modalities: list[str] = ["short_video"]
    locked_out_nodes: set[str] = set()
    current_semester: int = 1
    last_semester: int = Field(default=NORMAL_DEGREE_SEMESTERS, ge=1, le=MAX_DEGREE_SEMESTERS)
    withdrawal_terms: set[int] = Field(default_factory=set)

    @model_validator(mode="after")
    def validate_degree_duration(self):
        if self.last_semester > self.academic_records.last_permitted_semester:
            raise ValueError("planning past the permitted semester requires a recorded degree extension")
        return self

    def elapsed_term(self, curriculum_term: int) -> int:
        return elapsed_term(curriculum_term, self.withdrawal_terms)

    @property
    def internship_online_slots(self) -> dict[str, str]:
        if not self.approved_sem7_internship:
            return {}
        return {code: slot for code, slot in self.sem7_internship_online_electives.items()
                if slot.startswith("IDE-")}


class Calibration(BaseModel):
    """Change 1: global numbers fixed at seed time; student updates and replays never move them."""

    cohort_mean: float = 0.75
    item_difficulty: dict[str, float] = {}
    conformal_q: dict[str, float] = {"STEM": 0.18, "Humanities": 0.22}


class PlanDelta(BaseModel):
    version_from: int
    version_to: int
    trigger_code: str
    trigger_reason: str
    kt_changes: dict[str, dict] = {}
    added_courses: list[str] = []
    removed_courses: list[str] = []
    moved_courses: list[dict] = []  # same course, different semester: {course, from, to}
    inserted_micro_bundles: list[dict] = []
    pruned_micro_bundles: list[str] = []
    updated_micro_bundles: list[dict] = []  # same block, different size (a check done, fewer left)
    mus_conflicts: list[str] = []
    # T3: completed-but-unproven topics, and the topics waiting on their checks
    unverified: list[str] = []  # newly flagged
    held: list[dict] = []  # newly held: {micro, waiting_on}
    released: list[str] = []  # were held, now open
    # T4: offers that are new or changed, with the evidence behind them; and offers withdrawn
    options: dict[str, dict] = {}
    options_withdrawn: list[str] = []
    decisions: dict[str, str] = {}  # the student's choices, new or changed: "GOAL:topic" -> A | A_DONE | B
    # the coverage boundary, when it is new or has changed
    coverage: dict | None = None
    # the CPI standing (12.1(a)), when it is new or has changed
    standing: dict | None = None
    # any other plan field that changed, so no version is ever saved with nothing to show
    other_changes: list[str] = []

    def shows_a_plan_change(self) -> bool:
        return bool(
            self.added_courses
            or self.removed_courses
            or self.moved_courses
            or self.inserted_micro_bundles
            or self.pruned_micro_bundles
            or self.updated_micro_bundles
            or self.unverified
            or self.held
            or self.released
            or self.options
            or self.options_withdrawn
            or self.decisions
            or self.coverage
            or self.standing
            or self.other_changes
        )
