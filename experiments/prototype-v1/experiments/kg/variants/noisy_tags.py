"""Move a fraction of question tags to a wrong leaf skill: how much tagging error can A1/A3 tolerate?

The weight moves with the tag, so each question's weights still sum to what they did.
A moved tag that lands on a skill the question already tests is merged into it.
Tags pointing at a skill missing from the graph (a base defect) are never moved.
"""

from experiments.kg.kglib import leaves

DESCRIPTION = "Retarget a fraction of question->skill (tests) edges to a random other leaf skill"
PARAMS = {"rate": 0.2}


def apply(graph, rng, rate):
    if not 0 <= rate <= 1:
        raise ValueError(f"rate {rate} not in [0, 1]")
    pool = leaves(graph)
    known = set(pool)
    merged: dict[tuple[str, str], dict] = {}
    rest = []
    for e in graph["edges"]:
        if e["type"] != "tests":
            rest.append(e)
            continue
        e = dict(e)
        # tags that already point at a missing skill are base defects: leave them as they are
        if e["to"] in known and rng.random() < rate:
            e["to"] = rng.choice([s for s in pool if s != e["to"]])
            e["noised"] = True
        key = (e["from"], e["to"])
        if key in merged:
            merged[key]["w"] = round(merged[key]["w"] + e["w"], 10)
        else:
            merged[key] = e
    graph["edges"] = rest + list(merged.values())
    return graph
