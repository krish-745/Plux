"""Build release-backed forms at runtime and score authoritative forms on the server."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
from random import Random

from bank.games.market_making.engine import Game
from bank.scripts.framing_cases.check import TAGS, load_cases, score, student_case
from prototype.api import grading

from .bands import band_of, level_policy
from .supply import BLUEPRINTS, ROOT, Supply, load_supply, read_json

MARKET_SCENARIOS = ROOT / "bank/games/market_making/scenarios.json"
FRAMING_STEPS = ("tags", "segment", "problem_statement")


def _values(document):
    return {name: field["value"] for name, field in document.items()}


def load_blueprint(goal):
    if not goal.startswith("goal_") or not goal.replace("_", "").isalnum():
        raise ValueError(f"invalid goal ID: {goal}")
    blueprint = _values(read_json(BLUEPRINTS / f"{goal}.json"))
    blueprint["sections"] = [_values(section) for section in blueprint["sections"]]
    if blueprint["level_bearing"] != any(s["modality"] != "practice" for s in blueprint["sections"]):
        raise ValueError(f"inconsistent level-bearing setting: {goal}")
    return blueprint


def _apportion(weights, count):
    """Largest remainder, with name order to break ties independently of seed."""
    total = sum(weights.values())
    if not total:
        return {}
    exact = {name: count * weight / total for name, weight in weights.items()}
    quotas = {name: int(value) for name, value in exact.items()}
    for name in sorted(exact, key=lambda n: (quotas[n] - exact[n], n))[:count - sum(quotas.values())]:
        quotas[name] += 1
    return {name: quota for name, quota in quotas.items() if quota}


def _topic_groups(supply, needs, spec, minimum):
    groups = defaultdict(set)
    named_groups = {unit: name for name, units in spec.get("groups", {}).items() for unit in units}
    for unit, weight in sorted(needs.items()):
        gate_section = supply.gate_sections.get(unit)
        if (weight < minimum or unit in spec.get("exclude_units", ())
                or ("units" in spec and unit not in spec["units"])
                or gate_section in spec.get("exclude_gate_sections", ())
                or ("gate_sections" in spec and gate_section not in spec["gate_sections"])):
            continue
        group_by = spec["group_by"]
        group = {"course": supply.courses.get(unit), "gate_section": gate_section, "named": named_groups.get(unit),
                 "unit": unit, "section": "all"}[group_by]
        if group is not None:
            groups[group].add(unit)
    return groups


def _slotted(section, needs, groups, rng):
    scores = [rule for rule in section["slots"] for _ in range(rule["item_count"])]
    count = len(scores)
    topic_quotas = _apportion({g: sum(Fraction(str(needs[u])) for u in units)
                              for g, units in groups.items()}, count)
    band_quotas = _apportion(section["band_mix"], count) if section["band_mix"] else {}
    topics = list(Counter(topic_quotas).elements()) if topic_quotas else [None] * count
    bands = list(Counter(band_quotas).elements()) if band_quotas else [None] * count
    rng.shuffle(topics)
    rng.shuffle(bands)
    return list(zip(scores, topics, bands, strict=True)), topic_quotas, band_quotas


def _match(candidates):
    """Maximum matching across all objective slots, scarce slots first."""
    owner = {}

    def assign(slot, seen):
        for qid in candidates[slot]:
            if qid in seen:
                continue
            seen.add(qid)
            if qid not in owner or assign(owner[qid], seen):
                owner[qid] = slot
                return True
        return False

    for slot in sorted(candidates, key=lambda s: (len(candidates[s]), s)):
        assign(slot, set())
    return {slot: qid for qid, slot in owner.items()}


def build_form(goal: str, seed: int, supply: Supply):
    """One form per goal, seed and bank SHA under the checkout's blueprint policy."""
    if goal not in supply.goals:
        raise ValueError(f"goal is not declared in the seed: {goal}")
    bp = load_blueprint(goal)
    policy = level_policy()
    rng = Random(f"{goal}:{seed}:{supply.bank_sha}")
    needs = supply.needs.get(goal, {})
    ranks = {qid: band_of(item.rank, policy["crosswalk"]) for qid, item in supply.items.items()}
    ids = sorted(supply.items)
    rng.shuffle(ids)
    sections, short_slots, candidates, slots = [], [], {}, {}
    for index, section in enumerate(bp["sections"]):
        spec = section["topic_quotas"]
        groups = _topic_groups(supply, needs, spec, policy["goal_weight_minimums"]["beginner"])
        layout, topic_quotas, band_quotas = _slotted(section, needs, groups, rng)
        out = {"name": section["name"], "modality": section["modality"], "time_limit_s": section["time_limit_s"],
               "topic_quotas": topic_quotas, "band_quotas": band_quotas, "items": [],
               "expected_items": len(layout), "max_marks": sum(rule["marks"] for rule, _, _ in layout)}
        if "navigation" in section:
            out["navigation"] = section["navigation"]
        sections.append(out)
        if section["modality"] == "practice":
            continue
        if section["modality"] == "framing":
            cases = [case for case in load_cases() if goal in case["goal_ids"]]
            if cases:
                case = rng.choice(cases)
                out["case"] = {**student_case(case), "tag_options": list(TAGS)}
                for position, (rule, topic, band) in enumerate(layout, 1):
                    step, = rule["formats"]
                    if step not in FRAMING_STEPS:
                        raise ValueError(f"unknown framing step: {step}")
                    out["items"].append({
                        "id": f"{case['id']}:{step}", "slot": position, "format": step,
                        "topic": topic, "band": band, "marks": rule["marks"], "negative": "0",
                        "goal_ids": case["goal_ids"], "skill_ids": case["skill_ids"],
                    })
                continue
        for position, (rule, topic, band) in enumerate(layout):
            slot = (index, position)
            slots[slot] = (rule, topic, band)
            if section["modality"] == "market_game" and topic is not None:
                if section["scenario_policy"] != "seeded_reviewed_bank" or len(layout) != 1:
                    raise ValueError("expected one round from the reviewed market scenario bank")
                scenarios = read_json(MARKET_SCENARIOS)
                if scenarios:
                    out["scenario_ref"] = rng.choice(scenarios)["description"]
                    continue
            if section["modality"] != "objective":
                continue
            units = groups.get(topic, set())
            prefixes = tuple(spec.get("id_prefixes", ()))
            options = spec.get("option_count")
            sources = spec.get("allowed_sources")
            candidates[slot] = [
                qid for qid in ids if (band is None or ranks[qid] == band)
                and (not prefixes or qid.startswith(prefixes))
                and supply.items[qid].format in rule["formats"]
                and (sources is None or supply.items[qid].source in sources)
                and (options is None or supply.items[qid].option_count == options)
                and units.intersection(supply.tests.get(qid, ()))
            ]

    matched = _match(candidates)
    for (index, position), (rule, topic, band) in slots.items():
        out = sections[index]
        if out["modality"] == "market_game" and "scenario_ref" in out:
            continue
        qid = matched.get((index, position))
        if qid is None:
            short_slots.append({"section": out["name"], "slot": position + 1, "topic": topic,
                                "band": band, "marks": rule["marks"], "formats": rule["formats"]})
            continue
        fmt = supply.items[qid].format
        negative = Fraction(rule["negative_fraction_by_format"][fmt]) * rule["marks"]
        out["items"].append({"id": qid, "slot": position + 1, "format": fmt, "band": ranks[qid],
                             "topic": topic, "marks": rule["marks"], "negative": str(negative)})
        if goal == "goal_designer":
            out["items"][-1].update(goal_ids=[goal], skill_ids=sorted(supply.tests[qid]))
    return {"goal": goal, "seed": seed, "bank_sha": supply.bank_sha, "label": bp["label"],
            "time_limit_s": bp["time_limit_s"], "sections": sections, "practice": bp["practice"],
            "short_slots": short_slots, "status": ("practice_only" if not bp["level_bearing"]
                                                   else "short_slots" if short_slots else "full"),
            "level_bearing": bp["level_bearing"] and not short_slots,
            "max_marks": sum(section["max_marks"] for section in sections),
            "available_marks": sum(item["marks"] for section in sections for item in section["items"])}


def _grade_item(item, response):
    if item.format == "numeric":
        raw = str(response).strip()
        if item.key.rational is not None:
            if "/" in raw:
                ratio = grading.parse_fraction(raw)
                if ratio is None:
                    return False
            elif grading.is_numeric_response(raw):
                decimal = Decimal(raw.replace("−", "-").replace(",", "."))
                if decimal and decimal.adjusted() < -324:
                    return False
                ratio = Fraction(decimal)
            else:
                return False
            if item.absolute_tolerance is not None:
                return abs(ratio - item.key.rational) <= Fraction(str(item.absolute_tolerance))
            if item.log_tolerance is not None:
                if ratio <= 0 or item.key.rational <= 0:
                    return False
                multiple = ratio / item.key.rational
                got = Decimal(multiple.numerator) / Decimal(multiple.denominator)
                return abs(got.log10()) <= Decimal(str(item.log_tolerance))
            return grading.grade(item.key, raw)
        if not grading.is_numeric_response(raw):
            return False
        got = Decimal(raw.replace("−", "-").replace(",", "."))
        want = Decimal(str(item.key.correct))
        if item.absolute_tolerance is not None:
            return abs(got - want) <= Decimal(str(item.absolute_tolerance))
        if item.log_tolerance is not None:
            return got > 0 and want > 0 and abs(got.log10() - want.log10()) <= Decimal(str(item.log_tolerance))
    if item.format == "mcq" and type(response) is not int:
        return False
    if item.format == "msq" and (not isinstance(response, list)
                                 or any(type(choice) is not int for choice in response)
                                 or len(set(response)) != len(response)):
        return False
    return grading.grade(item.key, response)


def grade_form(goal, seed, supply, responses, *, market_quotes=None):
    """Grade ID-keyed responses against a server rebuild. The client supplies no marks or keys."""
    form = build_form(goal, seed, supply)
    accepted = {item["id"] for section in form["sections"] for item in section["items"]}
    if responses.keys() - accepted:
        raise ValueError("response refers to an item outside this form")
    points = Fraction()
    results = {}
    market = None
    for section in form["sections"]:
        case = None
        if "case" in section:
            case = next(row for row in load_cases() if row["id"] == section["case"]["id"])
        for spec in section["items"]:
            qid = spec["id"]
            response = responses.get(qid)
            if response is None:
                result = None
            elif case is not None:
                step = spec["format"]
                result = score(case, {step: response})[step] == 1
            else:
                result = _grade_item(supply.items[qid], response)
            results[qid] = result
            if result is True:
                points += spec["marks"]
            elif result is False:
                points -= Fraction(spec["negative"])
        if market_quotes is not None and "scenario_ref" in section:
            scenario = next(s for s in read_json(MARKET_SCENARIOS) if s["description"] == section["scenario_ref"])
            game = Game(scenario)
            for bid, ask, size in market_quotes:
                game.quote(bid, ask, size)
            market = game.scores()
    if market_quotes is not None and market is None:
        raise ValueError("no market-making round in this form")
    return {"bank_sha": supply.bank_sha, "marks": str(points), "results": results, "market_metrics": market}


def main(default_goal=None):
    parser = argparse.ArgumentParser(description=__doc__)
    if default_goal is None:
        parser.add_argument("goal")
    else:
        parser.set_defaults(goal=default_goal)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--release", type=Path)
    args = parser.parse_args()
    print(json.dumps(build_form(args.goal, args.seed, load_supply(args.release)), indent=2))


if __name__ == "__main__":
    main()
