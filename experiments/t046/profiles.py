"""Allowlisted loading of the 132 simulated dev student profiles for T046."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

import os

# A checkout holding evals/students (the cohort-150 branch, or the base after step zero). Default: this repo.
DEFAULT_COHORT_ROOT = Path(os.environ.get("T046_COHORT_ROOT") or Path(__file__).resolve().parents[2])

ALLOWED_GLOBS: tuple[tuple[str, int], ...] = (
    ("evals/students/hidden", 63),
    ("evals/students/cohort150/hidden", 69),
)


@dataclass(frozen=True)
class StudentProfile:
    """Anonymized student profile containing only the four SPEC.md inputs."""

    anon_idx: int
    half_life_days: float
    pace: float
    real_hours_per_week: float
    weekly_slots: int


def compute_weekly_slots(
    real_hours_per_week: float, pace: float, revision_share: float = 0.10
) -> int:
    """B = floor(60 * hours * revision_share * pace / 2)."""
    return math.floor(60.0 * real_hours_per_week * revision_share * pace / 2.0)


def daily_slot_schedule(weekly_slots: int) -> tuple[int, ...]:
    """Day j of each week (1..7) gets floor(j*B/7) - floor((j-1)*B/7) slots."""
    b = weekly_slots
    return tuple(math.floor(j * b / 7) - math.floor((j - 1) * b / 7) for j in range(1, 8))


def _require_positive_float(value: object, field_name: str, path: Path) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{path}: {field_name} must be numeric, got {type(value).__name__}")
    f = float(value)
    if not (math.isfinite(f) and f > 0.0):
        raise ValueError(f"{path}: {field_name} must be finite and > 0, got {f}")
    return f


def load_dev_profiles(cohort_root: Path | str = DEFAULT_COHORT_ROOT) -> list[StudentProfile]:
    """Load the 132 dev student profiles strictly from the two allowlisted direct globs.

    Never reads .heldout/ or any subdirectory. Assigns stable anonymous indices
    by sorting on raw ID, and discards raw IDs before returning.
    """
    root = Path(cohort_root).resolve()
    raw_records: list[tuple[str, float, float, float]] = []
    seen_ids: set[str] = set()

    for rel_dir, expected_count in ALLOWED_GLOBS:
        dir_path = (root / rel_dir).resolve()
        if not dir_path.is_dir():
            raise FileNotFoundError(f"Expected allowlisted student directory: {dir_path}")
        yaml_paths = sorted(p for p in dir_path.glob("*.yaml") if p.is_file())
        if len(yaml_paths) != expected_count:
            raise ValueError(
                f"{dir_path}: expected {expected_count} direct YAML files, found {len(yaml_paths)}"
            )
        for p in yaml_paths:
            if ".heldout" in str(p).lower():
                raise ValueError(f"Refusing to read heldout path: {p}")
            with open(p, "r", encoding="utf-8") as fh:
                data = yaml.safe_load(fh)
            if not isinstance(data, dict):
                raise ValueError(f"{p}: YAML root must be a mapping")
            raw_id = data.get("id")
            if not isinstance(raw_id, str) or not raw_id.strip():
                raise ValueError(f"{p}: missing or invalid 'id'")
            if raw_id in seen_ids:
                raise ValueError(f"Duplicate student ID detected while loading {p}")
            seen_ids.add(raw_id)

            sim_block = data.get("sim")
            if not isinstance(sim_block, dict) or "half_life_days" not in sim_block:
                raise ValueError(f"{p}: missing 'sim.half_life_days'")
            hl = _require_positive_float(sim_block["half_life_days"], "sim.half_life_days", p)
            pace = _require_positive_float(data.get("pace"), "pace", p)
            hours = _require_positive_float(
                data.get("real_hours_per_week"), "real_hours_per_week", p
            )
            raw_records.append((raw_id, hl, pace, hours))

    if len(raw_records) != 132:
        raise ValueError(f"Expected 132 unique dev profiles, got {len(raw_records)}")

    raw_records.sort(key=lambda rec: rec[0])
    profiles: list[StudentProfile] = []
    for anon_idx, (_raw_id, hl, pace, hours) in enumerate(raw_records):
        profiles.append(
            StudentProfile(
                anon_idx=anon_idx,
                half_life_days=hl,
                pace=pace,
                real_hours_per_week=hours,
                weekly_slots=compute_weekly_slots(hours, pace),
            )
        )
    return profiles


def split_pace_halves(profiles: Sequence[StudentProfile]) -> tuple[list[int], list[int]]:
    """Split profiles into lower and upper halves by (pace, anon_idx)."""
    ordered = sorted(profiles, key=lambda p: (p.pace, p.anon_idx))
    mid = len(ordered) // 2
    slow = [p.anon_idx for p in ordered[:mid]]
    fast = [p.anon_idx for p in ordered[mid:]]
    return slow, fast
