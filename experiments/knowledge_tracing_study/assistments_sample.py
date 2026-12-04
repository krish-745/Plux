"""Full-file, deterministic learner sample and first-action quality audit."""

import argparse
import csv
import hashlib
import io
import json
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from .assist_actions import first_action


def sample_user(user, modulus=200):
    if not user or modulus < 1:
        return False
    return int.from_bytes(hashlib.sha256(("assist-sample-1:" + user).encode()).digest()[:8], "big") % modulus == 0


def audit(path, modulus=200):
    if modulus < 1:
        raise ValueError("modulus must be positive")
    actions, completeness = Counter(), Counter()
    learners, events, skills = set(), set(), set()
    rows, sampled = 0, 0
    per_event = defaultdict(set)
    with zipfile.ZipFile(path) as archive:
        members = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        if len(members) != 1:
            raise ValueError("expected exactly one CSV member")
        with archive.open(members[0]) as binary:
            reader = csv.DictReader(io.TextIOWrapper(binary, encoding="utf-8-sig", newline=""))
            for row in reader:
                rows += 1
                user = row.get("user_id", "")
                if not sample_user(user, modulus):
                    continue
                sampled += 1
                learners.add(user)
                log = row.get("problem_log_id", "")
                if log:
                    events.add(log)
                    per_event[log].add(row.get("skill_id", ""))
                skill = row.get("skill_id", "")
                if skill:
                    skills.add(skill)
                for key in (
                    "skill_id",
                    "problem_id",
                    "start_time",
                    "actions",
                    "correct",
                    "hint_count",
                    "attempt_count",
                ):
                    completeness[key] += bool(row.get(key))
                action = first_action(row.get("actions"))
                actions[action.kind or action.status] += 1
    return {
        "source_rows_scanned": rows,
        "sampled_source_rows": sampled,
        "sampled_learner_count": len(learners),
        "sampled_unique_events": len(events),
        "sampled_skill_count": len(skills),
        "sample_rate_nominal": 1 / modulus,
        "first_action_source_row_counts": dict(actions),
        "nonempty_source_row_counts": dict(completeness),
        "events_with_multiple_skill_tags": sum(len({v for v in values if v}) > 1 for values in per_event.values()),
        "limitations": [
            "hash sampling is by source learner id; raw learners and answers are not emitted",
            "first answer correctness is not established by action parser",
            "sampled action counts include duplicate skill rows",
            "no comparisons of intervention outcomes or latent mastery",
        ],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archive", required=True)
    p.add_argument("--modulus", type=int, default=200)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    result = audit(a.archive, a.modulus)
    Path(a.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
