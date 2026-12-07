"""Offer the same goal formats in the plan, today's to-dos and the Plux dock."""

from functools import cache

import yaml

from prototype.api.config import ROOT, studio_enabled
from prototype.api.plux.lanes import phase_l


@cache
def quant_formats():
    path = ROOT / "engine" / "data" / "goal_quant_formats.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def assessment_formats(goal, sid):
    policy = quant_formats()
    if goal != policy["goal_id"]:
        return []
    blocked = set()
    if not studio_enabled():
        blocked.update(("M20", "M22"))
    if not phase_l():
        blocked.add("M5")
    offers = []
    for priority in ("first", "also"):
        for modality, spec in policy[priority].items():
            offer = {"modality": modality, "priority": priority, "title": spec["title"],
                     "available": modality not in blocked}
            if "path" in spec and offer["available"]:
                offer.update(launch_url=f"/api/students/{sid}{spec['path']}", method=spec["method"])
            offers.append(offer)
    return offers
