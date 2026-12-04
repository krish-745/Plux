"""Drop every `requires` edge: does the planner or diagnosis gain anything from prerequisites?"""

DESCRIPTION = "Remove a fraction of prerequisite (requires) edges"
PARAMS = {"rate": 1.0}


def apply(graph, rng, rate):
    if not 0 <= rate <= 1:
        raise ValueError(f"rate {rate} not in [0, 1]")
    graph["edges"] = [e for e in graph["edges"] if e["type"] != "requires" or rng.random() >= rate]
    return graph
