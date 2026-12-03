"""A lab-only learner that answers selected questions without consulting an engine."""

import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .build import BANK, DAYS, ROOT, WORLDS, digest

# Authored challenge bands. These constants are synthetic assumptions, frozen before the comparison.
CHALLENGE = {"easy": 0.18, "medium": 0.40, "hard": 0.61}
MINUTES = {"easy": 1.5, "medium": 2.5, "hard": 4.0}


def draw(*parts):
    key = json.dumps(parts, separators=(",", ":"), ensure_ascii=True).encode()
    bits = int.from_bytes(hashlib.sha256(key).digest()[:8], "big") >> 11
    return bits / 2**53


@cache
def challenge_offset(question_id):
    return 0.12 * (draw("item", question_id) - 0.5)


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line]


@dataclass(frozen=True)
class Response:
    question_id: str
    day: int
    answer: float | int | list[int]
    correct: bool
    minutes: float


@dataclass
class Skill:
    initial: float
    acquired: float = 0.0
    recent: float = 0.0
    last_day: int | None = None
    attempts: int = 0


class Cohort:
    """Evaluator-side fixture loader. Give engines only public profiles and practice items."""

    def __init__(self, cohort_dir: Path = ROOT, bank_dir: Path = BANK):
        self.manifest = json.loads((cohort_dir / "manifest.json").read_text())
        question_path = bank_dir / "questions.jsonl"
        skill_path = bank_dir / "skills.json"
        checks = {cohort_dir / p: sha for p, sha in self.manifest["cohort_files_sha256"].items()}
        checks[question_path] = self.manifest["question_bank_sha256"]
        checks[skill_path] = self.manifest["skills_sha256"]
        checks[Path(__file__)] = self.manifest["response_generator_sha256"]
        for path, sha in checks.items():
            if digest(path.read_bytes()) != sha:
                raise ValueError(f"Fixture hash mismatch for {path.name}")
        self._profiles = {p["id"]: p for p in read_rows(cohort_dir / "learners.jsonl")}
        self._truth = {t["id"]: t for t in read_rows(cohort_dir / "learner_truth.jsonl")}
        self._questions = {q["id"]: q for q in read_rows(question_path)}
        by_split = defaultdict(list)
        for item in self._questions.values():
            by_split[item["split"], item["skill_id"]].append(item)
        self._by_split = dict(by_split)

    def ids(self, split):
        return tuple(p["id"] for p in self._profiles.values() if p["split"] == split)

    def practice_items(self):
        private = {"answer", "origin", "split"}
        return [{key: val.copy() if isinstance(val, list) else val for key, val in q.items() if key not in private}
                for q in self._questions.values() if q["split"] == "practice"]

    def heldout_ids(self):
        return tuple(q["id"] for q in self._questions.values() if q["split"] == "holdout")

    def new_run(self, learner_id, seed, world):
        """Create a clean state for one learner, seed, and world in one comparison arm."""
        return Learner(self._profiles[learner_id], self._truth[learner_id],
                       self._questions, self._by_split, seed, world)


class Learner:
    def __init__(self, profile, truth, questions, by_split, seed, world):
        if world not in WORLDS:
            raise ValueError(f"Unknown simulation world {world}")
        self._profile = profile
        self._truth = truth
        self._questions = questions
        self._by_split = by_split
        self._skills = {skill: Skill(initial=level) for skill, level in truth["skill_levels"].items()}
        self._seen = {}
        self._day = 0
        self._seed = seed
        self._world = world

    def public_profile(self):
        p = self._profile
        return {
            "id": p["id"],
            "course_self_ratings": p["course_self_ratings"].copy(),
            "available_minutes_by_day": p["available_minutes_by_day"].copy(),
        }

    def practice(self, question_id, day):
        """Answer an offered item, then update the fictional learner after standard feedback."""
        q = self._get(question_id, day, "practice")
        if not self._profile["available_minutes_by_day"][day]:
            raise ValueError(f"Learner unavailable on day {day}")
        state = self._skills[q["skill_id"]]
        n = self._seen.get(question_id, 0)
        response = self._respond(q, day, n, self._chance(q, day, n))
        self._learn(state, q, day, response.correct)
        self._seen[question_id] = n + 1
        self._day = day
        return response

    def practice_minutes(self, question_id, day):
        """Evaluator-side time cost before committing an offered practice attempt."""
        q = self._get(question_id, day, "practice")
        return self._minutes(q, day, self._seen.get(question_id, 0))

    def probe(self, question_id, day):
        """Measure a fresh item without teaching the student or changing future draws."""
        q = self._get(question_id, day, "holdout")
        return self._respond(q, day, 0, self._chance(q, day, 0))

    def expected_fresh_accuracy(self, skill, day, split="holdout"):
        """Evaluator-only accuracy estimate on a specified pool, with no credit for repeat exposure."""
        self._check_day(day)
        chances = [self._chance(q, day, 0) for q in self._by_split[split, skill]]
        return sum(chances) / len(chances)

    def _check_day(self, day):
        if type(day) is not int or not self._day <= day < DAYS:
            raise ValueError(f"Day must be an integer from {self._day} through {DAYS-1}")

    def _get(self, question_id, day, split):
        self._check_day(day)
        question = self._questions[question_id]
        if question["split"] != split:
            raise ValueError(f"{question_id} is outside the {split} pool")
        return question

    def _remaining(self, state, day):
        if state.last_day is None:
            return 0.0, 0.0
        gap = day - state.last_day
        retention = self._truth["retention_days"]
        if self._world == "steady_gain":
            return state.acquired * math.exp(-gap / (retention * 3)), state.recent * math.exp(-gap / retention)
        # Different decay shape without using either engine's memory model.
        return state.acquired / (1 + gap / (retention * 4)), state.recent * max(0.0, 1 - gap / (retention * 2))

    def _chance(self, question, day, repeats):
        state = self._skills[question["skill_id"]]
        durable, recent = self._remaining(state, day)
        knowledge = min(1.0, state.initial + durable + recent)
        difficulty = CHALLENGE[question["band"]] + challenge_offset(question["id"])
        repeat_help = min(0.12, 0.04 * repeats)
        skill_success = min(0.98, max(0.0, 0.36 + 1.18 * (knowledge - difficulty) + repeat_help))
        options = question["options"]
        if question["format"] == "mcq":
            lucky = 1 / len(options)
        elif question["format"] == "msq":
            lucky = 1 / (2**len(options) - 1)
        else:
            lucky = 0.01
        lapse = self._truth["lapse_probability"]
        return (1 - lapse) * (lucky + (1 - lucky) * skill_success)

    def _learn(self, state, question, day, correct):
        durable, recent = self._remaining(state, day)
        room = max(0.0, 1 - state.initial - durable)
        gain = self._truth["learning_speed"] * self._truth["course_learning_factors"][question["course_id"]]
        gain *= room * (0.95 if correct else 0.68)
        if self._world == "steady_gain":
            durable += gain * 0.062
        elif (state.attempts + 1) % 3 == 0:
            durable += gain * 0.18
        state.acquired = durable
        state.recent = min(0.29, recent + gain * 0.12)
        state.last_day = day
        state.attempts += 1

    def _respond(self, question, day, repeats, probability):
        qid = question["id"]
        key = (self._seed, self._profile["id"], qid, day, repeats)
        correct = draw("correct", *key) < probability
        expected = question["answer"]
        wrong_draw = draw("distractor", *key)
        if question["format"] == "mcq":
            wrong = [i for i in range(len(question["options"])) if i not in expected]
            answer = expected[0] if correct else wrong[int(wrong_draw * len(wrong))]
        elif question["format"] == "msq":
            extra = [i for i in range(len(question["options"])) if i not in expected]
            answer = list(expected) if correct else sorted([*expected, extra[int(wrong_draw * len(extra))]])
        elif correct:
            answer = expected
        elif expected in (0, 1):
            answer = 1 - expected
        else:
            answer = round(expected + max(1, abs(expected) * 0.25), 8)
        return Response(qid, day, answer, correct, self._minutes(question, day, repeats))

    def _minutes(self, question, day, repeats):
        minutes = MINUTES[question["band"]] * self._truth["time_multiplier"]
        u = draw("minutes", self._seed, self._profile["id"], question["id"], day, repeats)
        return round(minutes * (0.75 + 0.5 * u), 2)
