"""Module 1: data contracts shared by every stage (docs/reading/adaptation_implementation.md).

Change 3: onboarding claims (self-declared skills, earlier course grades) live on
StudentProfile and seed priors once. EvidenceEvent only carries what happens after onboarding.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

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
    last_timestamp_days: float = 0.0
    predicted_mean: float = 0.5
    lcb_25: float = 0.0
    conformal_ci_90: tuple[float, float] = (0.0, 1.0)
    routine_unlocked: bool = False
    proficiency_demonstrated: bool = False


class StudentProfile(BaseModel):
    student_id: str
    programme: str
    year: int
    cgpa: float
    goal_id: str
    completed_courses: dict[str, float] = {}  # course code -> grade in [0, 1]
    self_declared_skills: dict[str, float] = {}  # micro id -> claimed level in [0, 1]
    remaining_open_electives: int = 2
    next_sem_credit_headroom: int = 20
    weekly_hours_available: float = 8.0
    mutex_course_pairs: list[tuple[str, str]] = []
    preferred_modalities: list[str] = ["short_video"]
    locked_out_nodes: set[str] = set()
    current_semester: int = 1
    last_semester: int = 8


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
    inserted_micro_bundles: list[dict] = []
    pruned_micro_bundles: list[str] = []
    mus_conflicts: list[str] = []
