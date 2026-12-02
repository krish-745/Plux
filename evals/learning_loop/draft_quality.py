"""Deterministic duplicate and distractor checks for authored evaluation drafts."""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict


_CASE_LABEL = re.compile(
    r"^(?:case|variant|trial|scenario)\s+(?:\d+|[a-z])(?:\s*\([^)]*\))?\s*[:.\-]\s*",
    re.IGNORECASE,
)
_PLACEHOLDER = re.compile(
    r"(?:alternative|option|candidate|distractor|determinant/value)\s*\d+|"
    r"none of the listed calculations|incorrectly rounded",
    re.IGNORECASE,
)


def _stem(text: str) -> str:
    normalized = " ".join(unicodedata.normalize("NFKC", text).split())
    return _CASE_LABEL.sub("", normalized).casefold()


def check_drafts(drafts: list[dict], existing: list[dict] | None = None) -> dict:
    """Find exact duplicates after removing superficial case labels, and placeholder options."""
    ids, stems = defaultdict(list), defaultdict(list)
    inventory = defaultdict(set)
    for row in existing or ():
        if row["question_text"]:
            inventory[_stem(row["question_text"])].add(row["id"])
    placeholders = {}
    for row in drafts:
        qid = row["id"]
        heading = _stem(row["question_text"])
        ids[qid].append(heading)
        stems[heading].append(qid)
        bad_options = [opt for opt in row.get("options") or () if _PLACEHOLDER.search(opt)]
        if bad_options:
            placeholders[qid] = bad_options
    return {
        "drafts": len(drafts),
        "duplicate_ids": sorted(qid for qid, rows in ids.items() if len(rows) > 1),
        "duplicate_stems": [sorted(rows) for _, rows in sorted(stems.items()) if len(rows) > 1],
        "matches_existing_stems": {
            qid: sorted(inventory[heading])
            for heading in sorted(stems.keys() & inventory.keys())
            for qid in sorted(stems[heading])
        },
        "placeholder_options": placeholders,
    }
