"""Module 1: data contracts shared by every stage (docs/reading/adaptation_implementation.md).

Change 3: onboarding claims (self-declared skills, earlier course grades) live on
StudentProfile and seed priors once. EvidenceEvent only carries what happens after onboarding.
"""

from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import AwareDatetime, BaseModel, Field

from experiments.prototype_1_3 import settings

SignalType = Literal["diagnostic_quiz", "active_exercise", "tma_project", "final_exam", "module_completion",
                    "board_practice"]
Domain = Literal["STEM", "Humanities"]


class CgpaGate(TypedDict):
    course: str
    min_cgpa: float


class CgpaAsk(TypedDict):
    field: Literal["cgpa"]
    question: str
    courses: list[CgpaGate]


class AssessmentProof(BaseModel):
    question_id: str
    trust: Literal["proposed", "machine-checked", "person-checked", "calibrated"] | None
    eligible: bool
    strong: bool
    unseen: bool
    confident_eligible: bool | None = None  # absent on events recorded before confident checked for hints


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
    proof: AssessmentProof | None = None  # absent on evidence recorded before the bank check was introduced
    assessment_edit: int | None = None  # plan version behind a reported score
    withdrawn: bool = False
    calibration_check: str | None = None  # placement/restart round; never practice proof
    recorded_at: AwareDatetime | None = None  # real practice time in the API, alongside the engine's simulation day


class CheckBelief(BaseModel):
    check_id: str
    alpha: float
    beta: float
    p_mastery: float
    last_timestamp_days: float
    stability_days: float
    needs_work: bool


class SkillKTState(BaseModel):
    skill_id: str
    domain: Domain = "STEM"
    alpha: float
    beta: float
    p_mastery: float = Field(ge=0, le=1)
    assessments_taken: int = 0
    consecutive_misses: int = 0
    module_completed: bool = False
    course_credited: bool | None = None  # None in saved states from before credit was tracked separately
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
    # "diagnostic": proven at seed by a strong-source diagnostic at the live bar (diagnostic.DIAGNOSTIC_PROOF). The
    # proof rules see no passed items for it, so the planning projection keeps it (diagnostic.project) until live
    # evidence re-decides the topic (the stored flag goes false, or CoreLoop's verdict takes over)
    proof_source: str | None = None
    # used by the D017 rules (settings.py); the baseline rules ignore them
    elo_theta: float = 0.0  # online Elo ability on the logit scale
    # confident_elo: the uncertainty (variance) of elo_theta; shrinks with each eligible answer. A row saved before this field
    # existed loads at the prior (FP-3), read from settings when it loads.
    elo_var: float = Field(default_factory=lambda: settings.CONF_PRIOR_VAR)
    passed_items: list[str] = []  # distinct items answered at or above the pass line
    proof_checks: int = 0
    proof_passed_questions: list[str] = []
    proof_unseen_pass: bool = False
    proof_latest_pass: bool = False
    proof_timestamp_days: float = 0.0  # confident_elo: last eligible check, independent of the practice clock
    run: int = 0  # right answers in a row now
    ever_run: bool = False  # has the student ever had three right in a row on this topic
    review_k: int = 0  # steps up the review ladder
    next_review_day: float | None = None  # when a proven topic is next due a check
    check_belief: CheckBelief | None = None


class StudentProfile(BaseModel):
    student_id: str
    programme: str
    year: int
    cgpa: float
    cgpa_known: bool = True  # False when the student did not disclose it and cgpa is a placeholder
    consecutive_low_cpi_semesters: int = 0  # earlier semesters that ended with a CPI under 5.0 (12.1(a))
    goal_id: str
    goal_ids: list[str] = []  # T165: ordered goals; goal_id stays the primary and comes first
    declared_goal_raw: str | None = None  # preserved when the declared goal has no published planner mapping
    weeks_to_target: int | None = None  # negative means the student's goal target date has passed
    completed_courses: dict[str, float | None] = {}  # course code -> grade in [0, 1], or unknown
    simulated_completed_courses: list[str] = []  # completions created by the admin lab
    # courses the seed record cannot show: branch cores the profile counts in `courses_outside_kb` (completed, grade
    # unknown, so they also sit in completed_courses with no grade) and courses added to the graph after the record
    # was made (realdata.NOT_YET_ON_STUDENT_RECORDS: not completed, but never a backlog either)
    courses_not_on_record: list[str] = []
    credits_done_by_term: dict[int, float] = {}  # earned credits documented in the academic record
    self_declared_skills: dict[str, float] = {}  # micro id -> claimed level in [0, 1]
    # micro id -> score in [0, 1] on an earlier diagnostic the seed profile carries (prior evidence, not live): read
    # into the topic's prior as a calibration check (diagnostic.PROFILE_CHECK_ID), so it moves planning
    prior_diagnostic: dict[str, float] = {}
    # micro id -> mean score of the strong-source diagnostics only (source diagnostic, strength strong). A diagnostic is
    # a real check the student took: at or above the live proof bar (diagnostic.PROVE_BAR) it proves the topic
    diagnostic_strong: dict[str, float] = {}
    diagnostic_as_of: dict[str, str] = {}  # micro id -> the latest diagnostic date on it (ISO), for the label
    remaining_open_electives: int = 2
    next_sem_credit_headroom: int = 20
    max_remaining_credits: float | None = Field(None, ge=0)  # a ceiling on the credits planned from this semester on; None = no ceiling
    weekly_hours_available: float = 8.0
    mutex_course_pairs: list[tuple[str, str]] = []
    preferred_modalities: list[str] = ["short_video"]
    locked_out_nodes: set[str] = set()
    # topics the student says they like (micro ids). Steers the order of free lesson blocks only (T139, IVE-01);
    # never read by the KT update, the proof rule or any evidence row.
    interests: list[str] = []
    # the courses registered for the current semester: fixed until the semester ends (no swap, drop or add,
    # electives and IDE included). Empty until the first plan of the semester registers them.
    registered_courses: list[str] = []
    placement_requests: dict[str, int] = {}  # student-selected placements within the published offering rules
    exam_date: float | None = Field(None, ge=0)  # absolute day on the student's planning clock
    last_mock_score: float | None = Field(None, ge=0, le=1)
    last_mock_goal: str | None = None
    last_mock_misses: list[str] = []
    current_semester: int = 1
    last_semester: int = 8

    def credits_left(self, required_credits: float) -> float:
        """The remaining requirement after credit from the recorded terms."""
        return max(0.0, required_credits - sum(self.credits_done_by_term.values()))


class Calibration(BaseModel):
    """Change 1: global numbers fixed at seed time; student updates and replays never move them."""

    cohort_mean: float = 0.75
    item_difficulty: dict[str, float] = {}
    conformal_q: dict[str, float] = {"STEM": 0.18, "Humanities": 0.22}


class DeferredStudy(BaseModel):
    micro: str
    minutes: float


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
    deferred_study: list[DeferredStudy] = []  # planned study minutes postponed by a smaller weekly budget
    updated_micro_bundles: list[dict] = []  # same block, different size (a check done, fewer left)
    mus_conflicts: list[str] = []
    # T3: completed-but-unproven topics, and the topics waiting on their checks
    unverified: list[str] = []  # newly flagged
    held: list[dict] = []  # newly held: {micro, waiting_on}
    released: list[str] = []  # were held, now open
    # T4: offers that are new or changed, with the evidence behind them; and offers withdrawn
    options: dict[str, dict] = {}
    options_withdrawn: list[str] = []
    decisions: dict[str, str] = {}  # choices and their status: "GOAL:topic" -> A | A_DONE | A_REOPENED | B
    # the coverage boundary, when it is new or has changed
    coverage: dict | None = None
    # the CPI standing (12.1(a)), when it is new or has changed
    standing: dict | None = None
    # any other plan field that changed, so no version is ever saved with nothing to show
    other_changes: list[str] = []
    # a rejected course that got no replacement: {reason, cost} (set by reject_course)
    no_swap: dict | None = None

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
