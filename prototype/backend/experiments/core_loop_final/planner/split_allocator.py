"""Deterministic advising modes and allocation of discretionary study minutes."""

from __future__ import annotations

from datetime import date
from statistics import fmean
from typing import Literal

from experiments.core_loop_final.planner.calendar_plan import Day, local

Preset = Literal["BALANCED", "PROTECT_CPI", "GOAL_SPRINT"]
BASE_SHARE = 0.60
SPRINT_MARGIN = 5.5
REVIEW_SHARE = 0.25
MINOR_FOCUS_SHARE = 0.65


def advising_policy(cpi, floor, semester, active_backlogs, first_year_backlogs) -> dict:
    if (cpi is not None and cpi < 5) or first_year_backlogs or active_backlogs >= 2:
        mode = "RECOVERY"
    elif (cpi is not None and floor is not None and cpi < floor) or active_backlogs:
        mode = "PROTECTED_GROWTH"
    elif cpi is not None and cpi >= 8 and semester >= 5:
        mode = "ACCELERATOR"
    else:
        mode = "STANDARD_BALANCED"
    return {"mode": mode, "active_backlogs": active_backlogs, "first_year_backlogs": first_year_backlogs}


def evidence_signal(views, instruction_dates, at: date, *, total_mapped: int) -> dict:
    """Use timestamped evidence on mapped skills, with coverage damping small samples."""
    observed = []
    for view in views:
        first_day = instruction_dates.get(view.skill_id)
        updated = view.state.updated_at
        observed_on = local(updated).date() if updated is not None else None
        if view.n_answers and observed_on is not None and (first_day is None or observed_on >= first_day):
            age = max(0, (at - observed_on).days)
            observed.append(max(0, 1 - age / 56) * max(0, 0.75 - view.mastery))
    return {
        "mapped_skills": total_mapped, "observed_skills": len(observed),
        "academic_adjustment": round(0.40 * fmean(observed) * len(observed) / total_mapped, 6) if observed else 0,
    }


def day_shares(
    days: list[Day], *, cpi: float | None, spi: float | None, floor: float | None, mode: str,
    evidence: dict, preset: Preset, sprint_windows: list[tuple[date, date]], active_backlogs: int = 0,
    minor_academic_focus: bool = False,
) -> tuple[dict[date, float], dict]:
    lock = None
    if any(day.phase in ("EXAM_WINDOW", "PRE_EXAM_WEEK", "SUMMER_EXAM_PREP") for day in days):
        lock = "exam_or_revision"
    elif active_backlogs or mode == "RECOVERY":
        lock = "backlog_recovery"
    elif cpi is None or cpi < SPRINT_MARGIN:
        lock = "cpi_unknown" if cpi is None else "academic_standing"
    elif floor is not None and cpi < floor:
        lock = "below_cpi_floor"
    if minor_academic_focus and lock is None:
        lock = "minor_academic_focus"
    standing = {"RECOVERY": 0.17, "PROTECTED_GROWTH": 0.06}.get(mode, 0)
    deficit = min(0.15, max(0.0, (floor - cpi) * 0.10)) if cpi is not None and floor is not None else 0
    momentum = min(0.08, max(0.0, (cpi - spi) * 0.05)) if cpi is not None and spi is not None else 0
    signals = {"standing": standing, "cpi_floor": deficit, "spi_drop": momentum, **evidence}
    adjustment = standing + deficit + momentum + evidence["academic_adjustment"]
    shares = {}
    sprint_days = []
    for day in days:
        if not day.courses:
            shares[day.on] = 0.0
            continue
        baseline = BASE_SHARE
        if day.phase == "MIDSEM_BREAK":
            baseline = 0.25
        if day.phase == "EXAM_WINDOW":
            baseline += 0.20
        elif day.phase in ("PRE_EXAM_WEEK", "SUMMER_EXAM_PREP", "PROJECT_ASSESSMENT"):
            baseline += 0.10
        bias = 0.15 if preset == "PROTECT_CPI" else 0.0
        if lock is None and (preset == "GOAL_SPRINT" or any(start <= day.on <= end for start, end in sprint_windows)):
            bias -= 0.15
            sprint_days.append(day.on.isoformat())
        target = baseline + adjustment + bias
        if minor_academic_focus:
            target = max(MINOR_FOCUS_SHARE, target + 0.15)
        shares[day.on] = round(min(0.95, max(0.15, target)), 4)
    return shares, {
        "requested_preset": preset, "applied_preset": "BALANCED" if preset == "GOAL_SPRINT" and lock else preset,
        "goal_sprint_lock": lock, "goal_sprint_dates": sprint_days,
        "minor_academic_focus": minor_academic_focus,
        "cpi": cpi, "spi": spi, "cpi_floor": floor, "signals": signals,
    }


class StudyTime:
    """One remaining weekly balance, with day ceilings when the student provides them."""

    def __init__(self, remaining: int, days: list[Day], declared: dict[date, int] | None):
        self.remaining = remaining
        self.days = days
        self.daily = {d.on: declared.get(d.on, 0) for d in days} if declared is not None else None

    def _eligible_days(self, due: date | None, allowed: set[date] | None):
        return (d.on for d in self.days if (due is None or d.on <= due) and (allowed is None or d.on in allowed))

    def take(
        self, minutes: int, *, due: date | None = None, allowed: set[date] | None = None,
    ) -> tuple[int, date | None]:
        if minutes <= 0:
            return 0, None
        if self.daily is None:
            if allowed is not None and not allowed:
                return 0, None
            taken = min(minutes, self.remaining)
            self.remaining -= taken
            return taken, None
        for day in self._eligible_days(due, allowed):
            if self.daily[day] >= minutes and self.remaining >= minutes:
                self.daily[day] -= minutes
                self.remaining -= minutes
                return minutes, day
        return 0, None

    def available(self, *, due: date | None = None, allowed: set[date] | None = None) -> int:
        if allowed is not None and not allowed:
            return 0
        if self.daily is None:
            return self.remaining
        return min(self.remaining, sum(self.daily[day] for day in self._eligible_days(due, allowed)))

    def largest_session(self, *, due: date | None = None, allowed: set[date] | None = None) -> int:
        if allowed is not None and not allowed:
            return 0
        if self.daily is None:
            return self.remaining
        return min(self.remaining, max((self.daily[day] for day in self._eligible_days(due, allowed)), default=0))

    def academic_budget(self, shares: dict[date, float]) -> int:
        minutes = self.available()
        if not shares:
            return 0
        if self.daily is None:
            return round(minutes * fmean(shares.values()))
        weighted = sum(self.daily[day] * share for day, share in shares.items())
        total = sum(self.daily.values())
        return round(minutes * weighted / total) if total else 0
