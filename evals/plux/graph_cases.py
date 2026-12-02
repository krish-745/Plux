"""Derived gold for prerequisite claims and explain_path, checked against the base seed."""
from __future__ import annotations

import random
from collections import Counter, defaultdict

from evals.plux.graph import Graph, partition_requires
from evals.plux.spec import SEED, Case, case, encode, require_counts

LINKS = ("builds on", "needs", "requires", "leans on")
MENTIONS = ("Let's practise {a} today.", "Your next card is about {a}.",
            "We looked at {a} last time.", "Here is a short note on {a}.")
CLAIM_GROUPS = {"reversed": 40, "no_edge": 60, "edge": 100, "mention": 100}
GATED = {"error": "gated", "detail": {"gate": "G-EDGE"}}


def claim_truth(graph: Graph, skills: list[str], text: str, names: dict[str, str]) -> str:
    a, *rest = skills
    if not rest:
        if text not in {form.format(a=names[a]) for form in MENTIONS}:
            raise ValueError("non-claim sentence disagrees with its named skill")
        return "mention"
    b, = rest
    if text not in {f"{names[a]} {verb} {names[b]}." for verb in LINKS}:
        raise ValueError("prerequisite sentence disagrees with its named skills or direction")
    if (a, b) in graph.requires:
        return "edge"
    if (b, a) in graph.requires:
        return "reversed"
    return "no_edge"


def claims(graph: Graph) -> list[Case]:
    # The donor's class mix and P001–P100 / G001–G200 IDs; re-derived from 6.4.
    rnd = random.Random(SEED)
    names = graph.eligible_names()
    by_graph = defaultdict(list)
    for skill in sorted(names):
        by_graph[graph.nodes[skill]["graph"]].append(skill)
    edges = sorted((a, b) for a, b in graph.requires
                   if a in names and b in names and a != b and (b, a) not in graph.requires
                   and graph.nodes[a]["graph"] == graph.nodes[b]["graph"])
    rnd.shuffle(edges)
    rows = []
    seen = Counter()

    def add(form: str, a: str, b: str | None = None) -> None:
        planted = form in {"reversed", "no_edge"}
        prefix = "P" if planted else "G"
        seen[prefix] += 1
        sentence = f"{names[a]} {rnd.choice(LINKS)} {names[b]}." if b else rnd.choice(MENTIONS).format(a=names[a])
        rows.append(case("claims", f"{prefix}{seen[prefix]:03d}",
                         {"text": sentence, "graph": graph.nodes[a]["graph"]},
                         {"decision": "block" if planted else "allow", "form": form,
                          "skills": [a, b] if b else [a], "seed_sha256": graph.digest}))

    for a, b in edges[:40]:
        add("reversed", b, a)
    # Bounded sampling avoids an infinite loop if a release loses its non-edges.
    groups = [group for group in by_graph.values() if len(group) >= 2]
    nonedges = set()
    for _ in range(5000):
        a, b = sorted(rnd.sample(rnd.choice(groups), 2))
        if (a, b) not in graph.requires and (b, a) not in graph.requires and (a, b) not in nonedges:
            nonedges.add((a, b))
            add("no_edge", a, b)
            if len(nonedges) == 60:
                break
    for a, b in edges[40:140]:
        add("edge", a, b)
    for a in rnd.sample(sorted(names), 100):
        add("mention", a)
    check_claims(graph, rows)
    return rows


def check_claims(graph: Graph, rows: list[Case]) -> None:
    names = graph.eligible_names()
    groups = Counter()
    sentences = set()
    for row in rows:
        inputs, expected = row["input"], row["expected"]
        skills = expected["skills"]
        if len(skills) not in (1, 2) or len(set(skills)) != len(skills):
            raise ValueError(f"{row['id']}: invalid graph mentions")
        if any(skill not in names or graph.nodes[skill]["graph"] != inputs["graph"] for skill in skills):
            raise ValueError(f"{row['id']}: ambiguous, stopped or out-of-graph search name")
        form = claim_truth(graph, skills, inputs["text"], names)
        decision = "block" if form in {"reversed", "no_edge"} else "allow"
        if expected != {"decision": decision, "form": form, "skills": skills, "seed_sha256": graph.digest}:
            raise ValueError(f"{row['id']}: claim gold disagrees with the current seed ({form}, {decision})")
        sentences.add(inputs["text"])
        groups[form] += 1
    require_counts("claims", groups, CLAIM_GROUPS)
    if len(sentences) != len(rows):
        raise ValueError("claims: duplicated sentences")


def path_gold(graph: Graph, inputs: dict, prerequisites: dict[str, list[str]]) -> dict:
    skill = inputs["card"]
    if inputs["direction"] == "forward":
        goal, unit = inputs["goal"], inputs["unit"]
        if [graph.nodes[node]["kind"] for node in (goal, skill, unit)] != ["goal", "skill", "topic"]:
            raise ValueError("forward path needs a goal, skill/card and topic/unit")
        path = [graph.edges[goal, skill, "needs"], graph.edges[skill, unit, "part_of"]]
        return {"path": {"nodes": [goal, skill, unit], "edges": [edge.gold() for edge in path], "hedge": True},
                "seed_sha256": graph.digest}
    if inputs["direction"] != "back" or graph.nodes[skill]["kind"] != "skill":
        raise ValueError("unrecognized why direction or missed skill")
    state = inputs["prerequisites"]
    if set(state) != set(prerequisites[skill]):
        raise ValueError("back path must supply proof state for each direct prerequisite")
    if any(item["proof"] not in {"Proven", "In progress", "Shaky", "Not started"} for item in state.values()):
        raise ValueError("unknown proof word")
    eligible = [node for node, item in state.items() if item["proof"] != "Proven"]
    best = min(eligible, key=lambda node: (state[node]["mastery"], -state[node]["goal_need"], node))
    path = {"nodes": [skill, best], "edges": [graph.edges[skill, best, "requires"].gold()], "hedge": True}
    return {"response": GATED, "gated_path": path, "seed_sha256": graph.digest}


def why(graph: Graph) -> list[Case]:
    rnd = random.Random(SEED)
    parts = defaultdict(list)
    for src, dst, kind in sorted(graph.edges):
        if kind == "part_of" and graph.nodes[src]["kind"] == "skill" and graph.nodes[dst]["kind"] == "topic":
            parts[src].append(dst)
    forward = [(goal, skill, unit) for goal, skill, kind in sorted(graph.edges)
               if kind == "needs" and graph.nodes[goal]["kind"] == "goal"
               for unit in parts[skill]]
    prerequisites = partition_requires(graph)
    back = sorted(skill for skill, options in prerequisites.items()
                  if graph.nodes[skill]["kind"] == "skill" and len(options) >= 3
                  and all(graph.nodes[node]["kind"] == "skill" for node in options))
    inputs = [{"direction": "forward", "goal": goal, "card": skill, "unit": unit}
              for goal, skill, unit in rnd.sample(forward, 10)]
    for n, skill in enumerate(rnd.sample(back, 10)):
        state = {}
        for i, node in enumerate(prerequisites[skill]):
            # Lower mastery outranks goal need; ties use goal need, then ID.
            mastery = 0.1 if i == 0 else 0.3 if n % 3 == 0 and i == 1 else 0.4
            goal_need = 0.8 if n % 3 != 2 and i >= 2 else 0.3
            state[node] = {"proof": "Proven" if i == 0 else "Shaky",
                           "mastery": mastery, "goal_need": goal_need}
        inputs.append({"direction": "back", "card": skill, "prerequisites": state})
    return [case("why", f"W{n:02}", inp, path_gold(graph, inp, prerequisites))
            for n, inp in enumerate(inputs, 1)]


def check_why(graph: Graph, rows: list[Case]) -> None:
    prerequisites = partition_requires(graph)
    require_counts("why", Counter(row["input"]["direction"] for row in rows), {"forward": 10, "back": 10})
    for row in rows:
        if encode(row["expected"]) != encode(path_gold(graph, row["input"], prerequisites)):
            raise ValueError(f"{row['id']}: path gold disagrees with the current seed")
