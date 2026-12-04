"""Read published T216 teaching_source.v1 rows for mock review."""

import json
import logging
import os
from functools import lru_cache
from pathlib import Path

ROLES = {"teach": 0, "worked_solution": 1}
PROVENANCE = {"internal": 0, "external_by_skill": 1, "external_by_search": 2}
FIELDS = frozenset("item_id item_source graph source_id source_kind passage_id provenance role confidence method "
                   "skill_ids page span title citation url licence status review_state".split())
REQUIRED = FIELDS - {"item_source", "passage_id", "method", "page", "span", "url"}


@lru_cache(maxsize=4)
def _published(path, revision):
    by_item = {}
    try:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("_sample_placeholder") or not REQUIRED <= row.keys():
                    continue
                role = row["role"]
                allowed = ("auto", "approved") if role == "teach" else ("approved",)
                if (role not in ROLES or row["review_state"] not in allowed or row["provenance"] not in PROVENANCE
                        or row["status"] not in {"internal", "ship", "ship_nc", "link"}
                        or type(row["confidence"]) not in {int, float} or not 0 <= row["confidence"] <= 1
                        or not isinstance(row["item_id"], str) or not isinstance(row["source_id"], str)):
                    continue
                public = {key: value for key, value in row.items() if key in FIELDS}
                by_item.setdefault(row["item_id"], []).append(public)
        for rows in by_item.values():
            rows.sort(key=lambda row: (ROLES[row["role"]], PROVENANCE[row["provenance"]],
                                       -row["confidence"], row["source_id"]))
    except (OSError, ValueError, TypeError, AttributeError):
        logging.getLogger(__name__).warning("Teaching source export unavailable or invalid")
        return {}
    return by_item


def wrong_reviews(results):
    """Return one review per explicitly wrong item, even if its source has yet to ship."""
    wrong = [item for item, result in results.items() if result is False]
    if not wrong:
        return []
    path = os.environ.get("FUNDA_TEACHING_SOURCES")
    sources = {}
    if path:
        path = Path(path)
        try:
            stat = path.stat()
        except OSError:
            logging.getLogger(__name__).warning("Teaching source export unavailable")
        else:
            sources = _published(path, (stat.st_ino, stat.st_mtime_ns, stat.st_size))
    return [{"item_id": item, "teaching_sources": sources.get(item, [])} for item in wrong]
