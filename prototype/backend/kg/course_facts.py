"""Look up packaged course facts and recognise catalogue codes."""

import json
from collections.abc import Mapping
from copy import deepcopy
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "seed_data" / "kg"
FACTS_PATH = SEED.parent / "course_facts.json"
ALIAS_PATH = ROOT / "experiments" / "prototype_1_3" / "data" / "real" / "course_alias.json"
NOT_PUBLISHED = "not published"
FACT_FIELDS = {"semester", "semester_offered", "delivery_mode", "effective_date", "prerequisites"}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


@cache
def _catalogue() -> set[str]:
    return {row["course_code"] for path in SEED.glob("*/kg_courses.json") for row in read_json(path)}


@cache
def _local_aliases() -> dict[str, str]:
    return read_json(ALIAS_PATH) if ALIAS_PATH.is_file() else {}


@cache
def _facts() -> dict[str, dict]:
    return {row["course_code"]: row for row in read_json(FACTS_PATH)}


def _resolve(code: str, aliases: Mapping[str, str] | None) -> str | None:
    catalogue = _catalogue()
    if code in catalogue:
        return code
    target = (_local_aliases() if aliases is None else aliases).get(code)
    return target if target in catalogue else None


def is_known(code: str, *, aliases: Mapping[str, str] | None = None) -> bool:
    """Accept packaged course codes and aliases that resolve to them."""
    return _resolve(code, aliases) is not None


def fact(code: str, field: str, *, aliases: Mapping[str, str] | None = None) -> str | dict:
    """Return a published value and basis, or the unpublished marker.

    The seed stores registry_source_ids as course metadata outside the fact fields.
    """
    resolved = _resolve(code, aliases)
    if resolved is None:
        raise KeyError(f"unknown course: {code}")
    if field not in FACT_FIELDS:
        raise KeyError(field)
    row = _facts().get(resolved)
    if row is None or row[field] == NOT_PUBLISHED:
        return NOT_PUBLISHED
    return {"value": deepcopy(row[field]), "basis": row["basis"][field]}
