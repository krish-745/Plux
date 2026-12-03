"""Serving checks for figure.v1 metadata carried by T212 passages."""
import os
import re

PUBLIC_FIELDS = (
    "id", "kind", "graph", "provenance", "source_id", "source_sha256", "source_title", "page",
    "caption", "citation", "image_ref", "licence", "status", "reviewed", "reviewed_by", "skill_ids",
)
REVIEWERS = ("product-lead", "tech-lead", "tech-1", "tech-2", "tech-3", "tech-pm")


def enabled() -> bool:
    return os.environ.get("PLUX_FIGURES") == "1"


def reviewed_internal(row: dict) -> bool:
    """Only locally reviewed internal figures are eligible until external OCR and rights review."""
    return (
        row.get("kind") == "figure"
        and row.get("provenance") == row.get("status") == "internal"
        and row.get("licence") == "institute"
        and row.get("reviewed") is True
        and row.get("reviewed_by") in REVIEWERS
        and type(row.get("page")) is int and row["page"] > 0
        and all(isinstance(row.get(k), str) and row[k].strip()
                for k in ("id", "graph", "source_id", "source_sha256", "source_title", "caption", "citation", "image_ref"))
        and re.fullmatch(r"[0-9a-f]{64}", row["source_sha256"]) is not None
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", row["image_ref"]) is not None
        and isinstance(row.get("skill_ids"), list) and bool(row["skill_ids"])
        and all(isinstance(skill, str) and skill.strip() for skill in row["skill_ids"])
    )
