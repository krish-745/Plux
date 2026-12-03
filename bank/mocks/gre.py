"""Build two GRE-style sections from the released subset of the GRE selector."""

from functools import cache
from random import Random

from bank.families.gre_quant.select import selected_bands
from bank.mocks import build
from bank.mocks.supply import BLUEPRINTS, read_json

GOAL = "GRE_QUANT"
BANDS = ("easy", "medium", "hard")


@cache
def _pool(seed):
    return selected_bands(seed)


def _section(spec, pools, available, preferred, used, rng):
    count = spec["expected_items"]
    choices = []
    ordered_areas = list(pools)
    rng.shuffle(ordered_areas)
    for index, area in enumerate(ordered_areas):
        seats = count // len(pools) + (index < count % len(pools))
        items = [(qid, area, band) for band, ids in pools[area].items()
                 for qid in ids if qid in available and qid not in used]
        rng.shuffle(items)
        items.sort(key=lambda item: abs(BANDS.index(item[2]) - preferred))
        choices.extend(items[:seats])
    rng.shuffle(choices)
    return {**spec, "modality": "objective", "navigation": "within_section",
            "max_marks": count, "items": [
                {"id": qid, "slot": slot, "format": available[qid].format, "band": band,
                 "topic": area, "marks": 1, "negative": "0"}
                for slot, (qid, area, band) in enumerate(choices, 1)]}


def form(seed, supply):
    blueprint = read_json(BLUEPRINTS / "gre_quant.json")
    first, second = blueprint["sections"]
    pools = _pool(seed)
    rng = Random(seed)
    opening = _section(first, pools, supply.items, 1, set(), rng)
    seen = {item["id"] for item in opening["items"]}
    variants = {band: _section(second, pools, supply.items, level, seen, rng)
                for level, band in enumerate(BANDS)}
    short = [{"section": section["name"], "variant": variant,
              "missing": section["expected_items"] - len(section["items"])}
             for variant, section in [(None, opening), *variants.items()]
             if len(section["items"]) < section["expected_items"]]
    time_limit = sum(section["time_limit_s"] for section in (first, second))
    return {"goal": GOAL, "seed": seed, "bank_sha": supply.bank_sha, "label": blueprint["label"],
            "time_limit_s": time_limit, "sections": [opening, variants["medium"]],
            "section_two_variants": variants, "short_slots": short,
            "status": "short_slots" if short else "full", "level_bearing": False,
            "max_marks": first["expected_items"] + second["expected_items"]}


def adaptive_form(form, supply, responses):
    first = form["sections"][0]
    correct = sum(responses.get(spec["id"]) is not None
                  and build._grade_item(supply.items[spec["id"]], responses[spec["id"]])
                  for spec in first["items"])
    # Local practice routing. ETS does not publish its scoring conversion or cutoffs.
    level = "easy" if correct < 5 else "hard" if correct >= 9 else "medium"
    return {**form, "sections": [first, form["section_two_variants"][level]]}


def grade(form, supply, responses):
    results = {}
    for section in form["sections"]:
        for spec in section["items"]:
            qid = spec["id"]
            value = responses.get(qid)
            results[qid] = None if value is None else build._grade_item(supply.items[qid], value)
    return {"bank_sha": supply.bank_sha, "marks": str(sum(result is True for result in results.values())),
            "results": results, "market_metrics": None}
