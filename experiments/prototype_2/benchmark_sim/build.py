"""Build the frozen fictional learner cohort for the lab comparison."""

import argparse
import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path
from random import Random

ROOT = Path(__file__).parent
BANK = ROOT.parent / "benchmark_bank"
DAYS = 168
VERSION = 2
COHORT_SEED = 202612033
RESPONSE_SEEDS = (719, 1447, 2129)
WORLDS = ("steady_gain", "checkpoint_gain")
COURSES = ("CSX09", "CSX07")
STARTING_PATTERNS = {
    "new_to_both": (0.21, 0.21),
    "math_ahead": (0.72, 0.27),
    "digital_ahead": (0.27, 0.72),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def rounded(value):
    return round(value, 4)


def study_minutes(rng, daily_minutes):
    days = []
    break_start = rng.randrange(49, 99)
    for week in range(DAYS // 7):
        planned = set(rng.sample(range(7), rng.choice((3, 4, 5))))
        for weekday in range(7):
            day = week * 7 + weekday
            attends = weekday in planned and not break_start <= day < break_start + 7 and rng.random() < 0.87
            days.append(round(daily_minutes * rng.uniform(0.8, 1.2)) if attends else 0)
    return days


def claim(rng, starting, bias):
    estimate = starting + bias + rng.uniform(-0.09, 0.09)
    if estimate < 0.22:
        return "new"
    if estimate < 0.45:
        return "beginner"
    if estimate < 0.70:
        return "intermediate"
    return "advanced"


def build(skills):
    rng = Random(COHORT_SEED)
    profiles, truths = [], []
    strata = itertools.product(STARTING_PATTERNS, ("gradual", "quick"), ("short", "long"))
    for pattern, learning_pace, memory_pace in strata:
        for replicate in range(12):
            learner = f"lab40-v{VERSION}-student-{len(profiles)+1:03d}"
            bias = (-0.22, 0.0, 0.22)[replicate % 3]
            starts = dict(zip(COURSES, STARTING_PATTERNS[pattern], strict=True))
            learning = rng.uniform(0.22, 0.45) if learning_pace == "gradual" else rng.uniform(0.72, 1.1)
            retention = rng.uniform(4, 13) if memory_pace == "short" else rng.uniform(23, 48)
            levels = {}
            for skill in skills:
                course, skill_id = skill["course_id"], skill["skill_id"]
                # Prior knowledge varies even within a course, including isolated strong and weak skills.
                offset = rng.uniform(-0.22, 0.22)
                if rng.random() < 0.16:
                    offset += rng.choice((-0.19, 0.19))
                levels[skill_id] = rounded(min(0.93, max(0.04, starts[course]+offset)))

            profiles.append({
                "id": learner,
                "split": "development" if replicate < 9 else "evaluation",
                "course_self_ratings": {c: claim(rng, starts[c], bias) for c in COURSES},
                "available_minutes_by_day": study_minutes(rng, rng.choice((20, 30, 45))),
            })
            truths.append({
                "id": learner,
                "starting_pattern": pattern,
                "learning_pace": learning_pace,
                "memory_pace": memory_pace,
                "self_rating_bias": bias,
                "skill_levels": levels,
                "learning_speed": rounded(learning),
                "retention_days": rounded(retention),
                "time_multiplier": rounded(rng.uniform(0.75, 1.6)),
                "lapse_probability": rounded(rng.uniform(0.015, 0.085)),
                "course_learning_factors": {c: rounded(rng.uniform(0.72, 1.27)) for c in COURSES},
            })
    return profiles, truths


def verify(profiles, truths, skills):
    assert len(profiles) == len(truths) == 144
    ids = {p["id"] for p in profiles}
    assert len(ids) == 144 and ids == {t["id"] for t in truths}
    strata = Counter()
    skill_ids = {s["skill_id"] for s in skills}
    assert len(skill_ids) == 40
    for p, t in zip(profiles, truths, strict=True):
        assert p["id"] == t["id"]
        assert len(p["available_minutes_by_day"]) == DAYS and 0 in p["available_minutes_by_day"]
        assert all(0 <= m <= 54 for m in p["available_minutes_by_day"])
        assert sum(m > 0 for m in p["available_minutes_by_day"]) >= 35
        assert set(t["skill_levels"]) == skill_ids and all(0 < x < 1 for x in t["skill_levels"].values())
        strata[p["split"], t["starting_pattern"], t["learning_pace"], t["memory_pace"]] += 1
    assert len(strata) == 24 and all(n == {"development": 9, "evaluation": 3}[key[0]] for key, n in strata.items())


def packed(rows):
    return "".join(json.dumps(row, sort_keys=True, allow_nan=False) + "\n" for row in rows).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the frozen cohort and file hashes without writing")
    args = parser.parse_args()
    skills_bytes = (BANK / "skills.json").read_bytes()
    skills = json.loads(skills_bytes)
    profiles, truths = build(skills)
    verify(profiles, truths, skills)
    data = {"learners.jsonl": packed(profiles), "learner_truth.jsonl": packed(truths)}
    manifest = {
        "version": VERSION,
        "cohort_seed": COHORT_SEED,
        "response_seeds": RESPONSE_SEEDS,
        "worlds": WORLDS,
        "days": DAYS,
        "learners_by_split": dict(Counter(p["split"] for p in profiles)),
        "skills_sha256": digest(skills_bytes),
        "question_bank_sha256": digest((BANK / "questions.jsonl").read_bytes()),
        "response_generator_sha256": digest((ROOT / "responses.py").read_bytes()),
        "cohort_files_sha256": {name: digest(content) for name, content in data.items()},
    }
    data["manifest.json"] = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    for name, content in data.items():
        path = ROOT / name
        if args.check:
            if content != path.read_bytes():
                parser.error(f"{name} differs from the frozen cohort")
        else:
            path.write_bytes(content)
    print(json.dumps(manifest, sort_keys=True))


if __name__ == "__main__":
    main()
