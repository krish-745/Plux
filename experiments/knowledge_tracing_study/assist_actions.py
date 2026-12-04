"""Aggregate inspection of the 2012–13 ASSISTments action-log prefix.

The official dataset description defines actions and the overall score:
https://sites.google.com/site/assistmentsdata/datasets/2012-13-school-data-with-affect
Its action glossary defines start/resume and hint/answer:
https://sites.google.com/site/assistmentstestbed/4-analyze-data/ali-doc-request/data-dump-glossary/actionleveldata
The positional meaning of the boolean in this archive's serialized answer is not
specified there. It is therefore not used as a correctness label.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from itertools import islice

import yaml

from .real_data import iter_assistments


@dataclass(frozen=True)
class FirstAction:
    kind: str | None
    outcome: int | None = None
    status: str = "ok"


def first_action(value: str | None) -> FirstAction:
    """Parse the whole log safely; never skip an unknown student action.

    start/resume are documented lifecycle markers. An end before an action,
    unknown type, malformed structure or unsafe YAML leaves the action unknown.
    """
    if not value or not value.strip():
        return FirstAction(None, status="missing")
    # Bound parser resources and reject aliases/tags entirely, including Python tags.
    if len(value) > 1_000_000:
        return FirstAction(None, status="invalid")
    try:
        loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
        for token in yaml.scan(value, Loader=loader):
            if isinstance(token, (yaml.tokens.AliasToken, yaml.tokens.AnchorToken, yaml.tokens.TagToken)):
                return FirstAction(None, status="invalid")
        actions = yaml.load(value, Loader=loader)
    except (yaml.YAMLError, RecursionError, ValueError):
        return FirstAction(None, status="invalid")
    if not isinstance(actions, list):
        return FirstAction(None, status="invalid")
    for action in actions:
        if not isinstance(action, list) or not action or not isinstance(action[0], str):
            return FirstAction(None, status="invalid")
        kind = action[0]
        if kind in ("start", "resume"):
            continue
        if kind == "end":
            return FirstAction(None, status="no_action")
        if kind in ("answer", "hint"):
            return FirstAction(kind)
        return FirstAction(None, status="other_action")
    return FirstAction(None, status="no_action")


def run(path, limit=100000, member=None):
    """Count source rows, including repeated skill rows; no learner data emitted."""
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    counts = Counter()
    for event in islice(iter_assistments(path, member=member), limit):
        result = first_action(dict(event.raw_fields).get("actions"))
        counts[result.kind or result.status] += 1
        if result.kind == "answer":
            counts["outcome_missing" if result.outcome is None else "outcome_known"] += 1
        counts["rows"] += 1
    return {
        "source": "ASSISTments 2012-13",
        "row_limit": limit,
        "source_rows_read": counts["rows"],
        "first_action_counts": {
            k: counts[k] for k in ("answer", "hint", "other_action", "no_action", "missing", "invalid")
        },
        "answer_outcome_counts": {"known": counts["outcome_known"], "missing": counts["outcome_missing"]},
        "limitations": [
            "File prefix is not representative; counts are source rows, including duplicate skill rows.",
            "Unknown actions are not skipped and correctness is unverified for this serialization.",
            "Open-response answers are automatically marked correct in the official dataset.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("--member")
    parser.add_argument("--limit", type=int, default=100000)
    args = parser.parse_args()
    print(json.dumps(run(args.archive, args.limit, args.member), indent=2))


if __name__ == "__main__":
    main()
