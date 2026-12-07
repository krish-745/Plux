"""Relational schema. One shared skill graph; `source` tags institute, open and goal-prep content.

Official course prerequisites (`course_prereq`, hard planner rules) are kept apart from skill
"needs first" edges (`skill_prereq`, learning order and soft guidance only).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def fk(target: str, **kw: Any) -> Any:
    return ForeignKey(target, ondelete="CASCADE", **kw)


# --- curriculum -------------------------------------------------------------------------------


class Skill(Base):
    __tablename__ = "skill"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    level: Mapped[str] = mapped_column(String(10))  # domain | macro | micro
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("skill.id"), nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="institute")  # institute | open | goal-prep
    description: Mapped[str] = mapped_column(Text, default="")


class SkillPrereq(Base):
    __tablename__ = "skill_prereq"
    skill_id: Mapped[str] = mapped_column(fk("skill.id"), primary_key=True)
    needs_skill_id: Mapped[str] = mapped_column(fk("skill.id"), primary_key=True)


class Question(Base):
    __tablename__ = "question"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    text: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[int] = mapped_column(Integer, default=2)


class QuestionSkill(Base):
    __tablename__ = "question_skill"
    question_id: Mapped[str] = mapped_column(fk("question.id"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(fk("skill.id"))  # one primary skill per question


class Course(Base):
    __tablename__ = "course"
    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    credits: Mapped[int] = mapped_column(Integer)
    weekly_hours: Mapped[int] = mapped_column(Integer)
    format: Mapped[str] = mapped_column(String(20), default="lecture")  # lecture | lab | project | online
    difficulty: Mapped[int] = mapped_column(Integer, default=3)  # 1..5, workload risk
    source: Mapped[str] = mapped_column(String(20), default="institute")  # institute | open | goal-prep
    programme: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_core: Mapped[bool] = mapped_column(Boolean, default=False)
    min_cgpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")


class CoursePrereq(Base):
    __tablename__ = "course_prereq"
    course_code: Mapped[str] = mapped_column(fk("course.code"), primary_key=True)
    prereq_code: Mapped[str] = mapped_column(fk("course.code"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(10), default="prereq")  # prereq (earlier term) | coreq


class CourseSkill(Base):
    __tablename__ = "course_skill"
    course_code: Mapped[str] = mapped_column(fk("course.code"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(fk("skill.id"), primary_key=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    tag_source: Mapped[str] = mapped_column(String(10), default="seed")  # seed | auto | manual


class Module(Base):
    __tablename__ = "module"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    course_code: Mapped[str] = mapped_column(fk("course.code"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")


class ModuleSkill(Base):
    __tablename__ = "module_skill"
    module_id: Mapped[str] = mapped_column(fk("module.id"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(fk("skill.id"), primary_key=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    tag_source: Mapped[str] = mapped_column(String(10), default="seed")


class Resource(Base):
    __tablename__ = "resource"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    format: Mapped[str] = mapped_column(String(20), default="text")  # text | video | practice | project
    source: Mapped[str] = mapped_column(String(20), default="open")
    description: Mapped[str] = mapped_column(Text, default="")


class ResourceSkill(Base):
    __tablename__ = "resource_skill"
    resource_id: Mapped[str] = mapped_column(fk("resource.id"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(fk("skill.id"), primary_key=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    tag_source: Mapped[str] = mapped_column(String(10), default="seed")


class Goal(Base):
    __tablename__ = "goal"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    aliases: Mapped[str] = mapped_column(Text, default="")  # semicolon-separated


class GoalSkill(Base):
    __tablename__ = "goal_skill"
    goal_id: Mapped[str] = mapped_column(fk("goal.id"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(fk("skill.id"), primary_key=True)
    weight: Mapped[int] = mapped_column(Integer, default=1)  # 1..5


class Milestone(Base):
    """A goal skill that must be covered within `within_terms` terms of the plan start (hard)."""

    __tablename__ = "milestone"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    goal_id: Mapped[str] = mapped_column(fk("goal.id"))
    name: Mapped[str] = mapped_column(String(200))
    skill_id: Mapped[str] = mapped_column(fk("skill.id"))
    within_terms: Mapped[int] = mapped_column(Integer)


# --- rules and time ---------------------------------------------------------------------------


class Rule(Base):
    __tablename__ = "rule"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(40))
    scope: Mapped[str] = mapped_column(String(10), default="institute")  # institute | student
    student_id: Mapped[str | None] = mapped_column(fk("student.id"), nullable=True)
    params: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    description: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(200), default="")


class Calendar(Base):
    __tablename__ = "calendar"
    term: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    start_date: Mapped[str] = mapped_column(String(10))
    end_date: Mapped[str] = mapped_column(String(10))


class AcademicCalendar(Base):
    __tablename__ = "academic_calendar"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    start_date: Mapped[str] = mapped_column(String(10))
    end_date: Mapped[str] = mapped_column(String(10))
    kind: Mapped[str] = mapped_column(String(24))
    label: Mapped[str] = mapped_column(String(120))
    load: Mapped[str | None] = mapped_column(String(10), nullable=True)
    no_teaching: Mapped[bool] = mapped_column(Boolean, default=False)
    swap_weekday: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tentative: Mapped[bool] = mapped_column(Boolean, default=False)
    applies_to: Mapped[str] = mapped_column(String(24), default="all")


class Timeslot(Base):
    __tablename__ = "timeslot"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    days: Mapped[str] = mapped_column(String(20))  # e.g. "Mon;Wed;Fri"
    start_hour: Mapped[int] = mapped_column(Integer)
    end_hour: Mapped[int] = mapped_column(Integer)


class Offering(Base):
    __tablename__ = "offering"
    course_code: Mapped[str] = mapped_column(fk("course.code"), primary_key=True)
    term: Mapped[int] = mapped_column(ForeignKey("calendar.term"), primary_key=True)
    timeslot_id: Mapped[str | None] = mapped_column(ForeignKey("timeslot.id"), nullable=True)


# --- student layer ----------------------------------------------------------------------------


class Student(Base):
    __tablename__ = "student"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    handle: Mapped[str] = mapped_column(String(60))
    programme: Mapped[str] = mapped_column(String(40))
    current_term: Mapped[int] = mapped_column(Integer)
    cgpa: Mapped[float] = mapped_column(Float)
    weekly_hours_cap: Mapped[int] = mapped_column(Integer, default=40)
    preferred_formats: Mapped[list[str]] = mapped_column(JSON, default=list)


class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(fk("student.id"))
    kind: Mapped[str] = mapped_column(String(20))  # claim | quiz | grade | course_completed
    skill_id: Mapped[str | None] = mapped_column(fk("skill.id"), nullable=True)
    course_code: Mapped[str | None] = mapped_column(fk("course.code"), nullable=True)
    term: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score: Mapped[float] = mapped_column(Float, default=1.0)  # 0..1
    source: Mapped[str] = mapped_column(String(200), default="")


class SkillState(Base):
    __tablename__ = "skill_state"
    student_id: Mapped[str] = mapped_column(fk("student.id"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(fk("skill.id"), primary_key=True)
    mastery: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(10), default="unknown")  # unknown | learning | mastered


class Plan(Base):
    __tablename__ = "plan"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(fk("student.id"))
    version: Mapped[int] = mapped_column(Integer, default=1)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("plan.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(12))  # feasible | infeasible
    request: Mapped[dict[str, Any]] = mapped_column(JSON)
    content: Mapped[dict[str, Any]] = mapped_column(JSON)
    content_hash: Mapped[str] = mapped_column(String(64))
    validator: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    diff: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class PlanItem(Base):
    __tablename__ = "plan_item"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(fk("plan.id"))
    term: Mapped[int] = mapped_column(Integer)
    course_code: Mapped[str] = mapped_column(ForeignKey("course.code"))
    frozen: Mapped[bool] = mapped_column(Boolean, default=False)
    covers: Mapped[list[str]] = mapped_column(JSON, default=list)
    serves_goals: Mapped[list[str]] = mapped_column(JSON, default=list)
    reason: Mapped[str] = mapped_column(String(20), default="")


# Load order for seeding and truncation (parents first).
SEED_TABLES: list[type[Base]] = [
    Skill, SkillPrereq, Question, QuestionSkill, Course, CoursePrereq, CourseSkill, Module, ModuleSkill,
    Resource, ResourceSkill, Goal, GoalSkill, Milestone, Calendar, Timeslot, Offering, Student, Rule,
    AcademicCalendar, Evidence, SkillState,
]
