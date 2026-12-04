"""Replay synthetic ECO-14 activity through ENGINE's pure T166 projection."""
from __future__ import annotations

import importlib
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from evals.economy.config import ENGINE_CHALLENGE_DAYS_PER_WEEK
from evals.economy.sim import ASSUMPTIONS, AssumptionInputs, Result, activity

# Goal weights are fixture inputs, not payout weights. ENGINE maps them to tiers.
GOAL_WEIGHTS = {"core": 1.0, "support": 0.7, "stretch": 0.4}
ENGINE_ASSUMPTIONS = [
    a for a in ASSUMPTIONS if not a.startswith(("A4 ", "A5 ", "A10 ", "A11 "))
] + [
    "A4 Each new check has a 10% level-up chance. ENGINE pays the levels in order and repeats the Advanced award. "
    "Teach-back, milestone, quest and mock awards are unavailable.",
    "A5 Held reviews use zero first-pass strength. ENGINE pays the reviews and one review-deck award per review day.",
    "A10 ENGINE evaluates CMB-01 and CMB-02 on its clock (simulation day 1 is ENGINE day 0, Monday).",
    "A11 Buy a bronze pack whenever ENGINE's shop permits it.",
    "Check fixtures mark ordinary overtime directly. Route evidence normalization, timing, and mode selection are outside this replay.",
]


def _completed_challenge(day: int) -> dict:
    cards = [
        {"question_id": f"challenge-{day}-{i}", "kind": kind}
        for i, kind in enumerate(("recall", "recall", "chocolate"))
    ]
    return {"day": day, "cards": cards, "results": {card["question_id"]: {"correct": True} for card in cards}}


class EngineRules:
    def __init__(self, root: Path, *, challenge_days_per_week: int = ENGINE_CHALLENGE_DAYS_PER_WEEK):
        if not 0 <= challenge_days_per_week <= 7:
            raise ValueError("ENGINE challenge days per week must be between 0 and 7")
        root = root.resolve()
        source = root / "prototype/api/rewards.py"
        if not source.is_file():
            raise ValueError(f"ENGINE rewards source missing: {source}")
        self.commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        changed = subprocess.check_output(
            ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no", "--", "prototype", "experiments"],
            text=True,
        )
        if changed:
            raise ValueError("ENGINE checkout has tracked source changes; use a clean checkout")
        sys.path.insert(0, str(root))
        try:
            rewards = importlib.import_module("prototype.api.rewards")
            if Path(rewards.__file__).resolve() != source:
                raise ValueError("Loaded rewards module is outside the selected ENGINE checkout; use a fresh process")
        finally:
            sys.path.remove(str(root))
        if "past_stop" not in rewards.Check.__dataclass_fields__:
            raise ValueError("ENGINE checkout must include T166 challenges and its past_stop check field")
        if not callable(getattr(rewards, "challenge_awards", None)):
            raise ValueError("ENGINE checkout must include T166 challenge_awards")
        self.rewards = rewards
        self.name = f"ENGINE T166 ({self.commit})"
        self.challenge_days_per_week = challenge_days_per_week
        self.assumptions = ENGINE_ASSUMPTIONS + [
            f"A12 Complete a challenge deck on the first {challenge_days_per_week} active day(s) of each week "
            "(proxy from DLY-05's roughly weekly challenge cadence), including one unhinted chocolate solve (DLY-02). "
            "Challenge answers supply no extra proof or ordinary check points."
        ]

    def tier(self, lifetime: int) -> int:
        return self.rewards.tier_of(lifetime)["tier"]

    def simulate(self, kind: str, seed: int, days: int, *, inputs: AssumptionInputs) -> Result:
        engine = self.rewards
        res = Result(kind, days)
        history, check_history, purchases = [], [], []
        weights = dict(GOAL_WEIGHTS)
        lifetime = check_total = spent = challenge_total = challenge_days = 0
        warm_start = None
        has_fixed_awards = False
        for day in range(1, days + 1):
            today = day - 1
            if today % 7 == 0:
                challenge_days = 0
            draws, reviews = activity(kind, seed, day, inputs)
            points = check_points = 0
            if draws or reviews:
                new_checks = [
                    engine.Check(today, f"check-{day}-{i}", draw.weight, True, draw.probability,
                                 1.0 if draw.strength == "strong" else 0.5, level_up=draw.level_up,
                                 unhinted=draw.strength == "strong", past_stop=draw.past_stop)
                    for i, draw in enumerate(draws)
                ]
                review_checks = []
                for i, weight in enumerate(reviews):
                    card = f"review-{i}-{weight}"
                    weights[card] = GOAL_WEIGHTS[weight]
                    review_checks.append(engine.Check(today, card, card, True, 0.6, 0.0, review_held=True))
                history.extend(new_checks + review_checks)
                # Replay the same pace without fixed awards for the check-only return rate.
                check_history.extend(
                    replace(check, level_up=False) if check.level_up else check for check in new_checks
                )
                if not new_checks:
                    check_history.append(engine.Check(today, "review-proof", "stretch", True, 0.6, 0.0))
                has_fixed_awards = has_fixed_awards or bool(reviews) or any(draw.level_up for draw in draws)
                projected = engine.evaluate(history, today, weights, purchases)
                total = projected["chalk"]["total"]
                checks = (engine.evaluate(check_history, today, weights, [])["chalk"]["total"]
                          if has_fixed_awards else total)
                if challenge_days < self.challenge_days_per_week:
                    challenge_days += 1
                    challenge_total += engine.challenge_awards([_completed_challenge(today)], today)
                total += challenge_total
                points, check_points = total - lifetime, checks - check_total
                lifetime, check_total = total, checks
                comeback = projected["comeback"]
                returned = comeback["last_day"] == today
                if returned:
                    res.comeback_days.append(day)
                if returned or warm_start:
                    res.warm_days.append(day)
                warm_start = comeback["warm_start"]
            if kind == "light" and engine.cant_buy("pack", lifetime - spent, purchases, today) is None:
                price = engine.ITEMS["pack"]["price"]
                purchases.append({"item": "pack", "price": price, "day": today})
                spent += price
                res.wallet_packs.append(day)
            res.daily_points.append(points)
            res.daily_checks.append(len(draws))
            res.daily_check_points.append(check_points)
            res.lifetime.append(lifetime)
        return res
