"""Where a skill's ability starts (ONBOARDING.md 4). Pure functions.

Work on relative ability r = theta - b_ref. Every skill starts from the typical student, r ~ N(mu_pop, sigma_pop^2).
Each available source says what r would be from that source alone, a mean m_i and a fog v_i worked out from the same
start; the sources are combined as independent pulls on the start (precision-weighted):

    P   = 1/sigma^2 + sum_i (1/v_i - 1/sigma^2)
    r0  = (mu/sigma^2 + sum_i (m_i/v_i - mu/sigma^2)) / P
    var0 = max(1/P, var_floor_prior)

Onboarding spreading (6.1) then enters as down-weighted answers on the untested skill, and the floor is applied again.
The order of trust comes out of the maths. Nothing here ever makes a skill Proven: only the skill's own answers do.
`prior_mode` = "strongest" keeps only the single surest source; "legacy" is the old if-else (the evaluation's baseline).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import datetime

from experiments.core_loop_final.planner import belief
from experiments.core_loop_final.planner.belief import logit
from experiments.core_loop_final.planner.config import Config


@dataclass(frozen=True)
class CourseGrade:
    course_id: str
    grade: float  # 0 to 1
    completed_at: datetime
    minor_id: str | None = None
    semester: int | None = None
    summer: bool = False


@dataclass(frozen=True)
class Tested:
    """A skill the student has answered: its relative ability and fog."""
    skill_id: str
    r: float
    var: float


@dataclass(frozen=True)
class Spread:
    """One onboarding answer on a related skill, as it reaches the untested skill (ONBOARDING.md 6.1).
    `b_rel` is the question's difficulty relative to its own skill (b - b_ref of that skill); `w` is already scaled by
    rho_spread and the fade per hop."""
    from_skill: str
    y: float
    w: float
    b_rel: float
    c: float = 0.0


@dataclass(frozen=True)
class Inputs:
    """Everything the starting guess of one skill may use, as of one moment."""
    b_ref: float
    grades: tuple[CourseGrade, ...] = ()  # grades in courses that teach the skill, completed by then
    probably_passed: tuple[str, ...] = ()  # earlier compulsory courses that teach it, grade unknown (4.4)
    prereqs: tuple[Tested, ...] = ()  # tested prerequisites
    spread: tuple[Spread, ...] = ()
    self_area: tuple[Tested, ...] = ()  # the student's other tested skills in the same area (4.7)
    self_all: tuple[Tested, ...] = ()  # all their other tested skills
    claim: str | None = None  # confident | rusty | never


@dataclass(frozen=True)
class Source:
    label: str
    m: float
    v: float


@dataclass(frozen=True)
class Prior:
    theta: float
    var: float
    source: str  # the labels of the sources used, joined by "+"; "none" for the start alone
    sources: tuple[Source, ...] = field(default=(), compare=False)


# ------------------------------------------------------------------------------------------------ the sources

def z_of(g: float, cfg: Config) -> float:
    z = (min(max(g, 0.0), 1.0) - cfg.grade_mean) / cfg.grade_sd
    return min(max(z, -cfg.z_max), cfg.z_max)


def from_grade(g: CourseGrade, cfg: Config) -> Source:
    """The conditional normal: r given a grade z, when grade and skill correlate rho = rho_grade * depth."""
    rho = min(0.99, cfg.rho_grade * cfg.depth_default)
    s = cfg.sigma_pop
    return Source(f"grade:{g.course_id}", cfg.mu_pop + rho * s * z_of(g.grade, cfg), s * s * (1 - rho * rho))


def from_passed(course_id: str, cfg: Config) -> Source:
    """An earlier compulsory course, grade unknown: the grade pull at the passers' mean z, widened by their spread,
    scaled by the chance the course was really passed."""
    rho = min(0.99, cfg.pi_taken * cfg.rho_grade * cfg.depth_default)
    s2 = cfg.sigma_pop ** 2
    return Source(f"programme:{course_id}", cfg.mu_pop + rho * cfg.sigma_pop * cfg.z_pass,
                  s2 * (1 - rho * rho) + rho * rho * s2 * cfg.z_pass_var)


def from_prereq(t: Tested, cfg: Config) -> Source:
    """One-way: a weak basic says a lot about what is built on it, a strong one little."""
    rho = cfg.rho_pre_down if t.r < cfg.mu_pop else cfg.rho_pre_up
    return Source(f"prereq:{t.skill_id}", cfg.mu_pop + rho * (t.r - cfg.mu_pop),
                  cfg.sigma_pop ** 2 * (1 - rho * rho) + rho * rho * t.var)


def own_level(tested: tuple[Tested, ...], cfg: Config) -> float | None:
    """The student's level: a precision-weighted mean of their tested relative abilities, shrunk toward mu_pop by a
    pseudo-precision self_n0, so a few lucky answers barely move it. None with no tested skill."""
    if not tested:
        return None
    num = cfg.self_n0 * cfg.mu_pop + sum(t.r / t.var for t in tested)
    den = cfg.self_n0 + sum(1.0 / t.var for t in tested)
    return num / den


def from_self(level: float, rho: float, label: str, cfg: Config) -> Source:
    return Source(label, cfg.mu_pop + rho * (level - cfg.mu_pop), cfg.sigma_pop ** 2 * (1 - rho * rho))


def from_claim(level: str, cfg: Config) -> Source | None:
    pairs = {"confident": (cfg.claim_confident_mu, cfg.claim_confident_var),
             "rusty": (cfg.claim_rusty_mu, cfg.claim_rusty_var),
             "never": (cfg.claim_never_mu, cfg.claim_never_var)}
    if level not in pairs:
        return None
    m, v = pairs[level]
    return Source(f"claim:{level}", cfg.mu_pop + m, v)


def sources(x: Inputs, cfg: Config) -> list[Source]:
    out = [from_grade(g, cfg) for g in sorted(x.grades, key=lambda g: g.course_id)]
    out += [from_passed(c, cfg) for c in sorted(x.probably_passed)]
    out += [from_prereq(t, cfg) for t in sorted(x.prereqs, key=lambda t: t.skill_id)]
    area, everyone = own_level(x.self_area, cfg), own_level(x.self_all, cfg)
    if area is not None:
        out.append(from_self(area, cfg.rho_self_area, "self:area", cfg))
    elif everyone is not None:
        out.append(from_self(everyone, cfg.rho_self_all, "self:all", cfg))
    if cfg.claims_pull and x.claim:
        c = from_claim(x.claim, cfg)
        if c is not None:
            out.append(c)
    return out


# ------------------------------------------------------------------------------------------------ combining

def combine(srcs: list[Source], cfg: Config) -> tuple[float, float]:
    """(r0, var0). A source no surer than the start adds nothing (its pull would be negative)."""
    s2 = cfg.sigma_pop ** 2
    p = 1.0 / s2
    num = cfg.mu_pop / s2
    for src in srcs:
        if src.v >= s2:
            continue
        p += 1.0 / src.v - 1.0 / s2
        num += src.m / src.v - cfg.mu_pop / s2
    return num / p, max(1.0 / p, cfg.var_floor_prior)


def spread_into(r: float, var: float, spread: tuple[Spread, ...], cfg: Config) -> tuple[float, float]:
    """Onboarding answers on related skills, applied to the start as down-weighted answers on this skill's own scale
    (b_rel + 0, since r is relative), with no learning noise. The fog never drops below the floor."""
    quiet = replace(cfg, process_noise=0.0)
    for s in sorted(spread, key=lambda s: (s.from_skill, s.b_rel, s.y, s.w)):
        if s.w <= 0:
            continue
        u = belief.update(r, var, s.y, s.w, cfg.a_default, s.b_rel, s.c, quiet)
        r, var = u.theta, max(u.var, cfg.var_floor_prior)
    return r, var


def initial(x: Inputs, cfg: Config) -> Prior:
    srcs = sources(x, cfg)
    if cfg.prior_mode == "strongest" and srcs:
        srcs = [min(srcs, key=lambda s: (s.v, s.label))]
    r, var = combine(srcs, cfg)
    if x.spread:
        r, var = spread_into(r, var, x.spread, cfg)
    labels = [s.label for s in srcs if s.v < cfg.sigma_pop ** 2] + (["spread"] if x.spread else [])
    return Prior(x.b_ref + r, min(var, cfg.var_max), "+".join(labels) or "none", tuple(srcs))


def course_card(grades: tuple[CourseGrade, ...], cfg: Config) -> tuple[int, datetime] | None:
    """The FSRS card a finished course starts (ONBOARDING.md 4.5): (grade 2 to 4, the day it ended), from the latest
    course that teaches the skill. A good grade starts at Easy, a middling one at Good, a weak one at Hard."""
    if not grades:
        return None
    g = max(grades, key=lambda g: (g.completed_at, g.course_id))
    rating = 4 if g.grade >= cfg.grade_easy else 3 if g.grade >= cfg.grade_good else 2
    return rating, g.completed_at


# ------------------------------------------------------------------------------------------------ the old rule

def legacy_initial(b_ref: float, grades: list[CourseGrade], prereq_thetas: list[float], now: datetime,
                   cfg: Config) -> Prior:
    """The pre-ONBOARDING.md rule: the best grade, else the mean of the prerequisites' raw theta, else nothing."""
    if grades:
        g = max(grades, key=lambda g: (g.grade, g.completed_at, g.course_id))
        p = cfg.grade_mid_weight * min(max(g.grade, 0.0), 1.0) + cfg.grade_mid_offset
        days = max(0.0, (now - g.completed_at).total_seconds() / 86400)
        var = min(cfg.var_max, cfg.var_grade + cfg.var_grade_per_day * days)
        return Prior(logit(p) + b_ref, var, f"grade:{g.course_id}")
    if prereq_thetas:
        return Prior(sum(prereq_thetas) / len(prereq_thetas), min(cfg.var_max, cfg.var_prereq), "prereqs")
    return Prior(b_ref, cfg.var_max, "none")


def p_first_right(theta: float, var: float, a: float, b: float, c: float) -> float:
    """The chance of a right first answer, averaged over the starting fog (probit approximation)."""
    k = 1.0 / math.sqrt(1.0 + math.pi * a * a * var / 8.0)
    return c + (1 - c) * belief.sigmoid(k * a * (theta - b))
