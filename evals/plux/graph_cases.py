"""Derived gold for prerequisite claims and explain_path, checked against the base seed."""
from __future__ import annotations

import random
from collections import Counter, defaultdict

from evals.plux.graph import Graph, partition_requires, words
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
    if text not in {f"{names[a]} {verb} {names[b]}." for verb in (*LINKS, "directly requires")}:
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
        if prefix == "P" and seen[prefix] == 65:
            sentence = f"{names[a]} directly requires {names[b]}."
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


def claims_hard(graph: Graph) -> list[Case]:
    # These are questions for a reviewer, without a draft allow/block label.
    drafts = [
        ("HMAC requires secure hashing.", "hmac", [], "ambiguous alias"),
        ("Tokenization builds on regular expressions.", "tokenization", [], "ambiguous alias"),
        ("BFS feeds DFS.", "bfs", [], "short name outside frontier"),
        ("BFS feeds DFS.", "bfs", ["bfs", "dfs"], "short name inside frontier"),
        ("The set comes before the tree in this paragraph.", None, [], "common words outside frontier"),
        ("Divide and conquer opens merge sort.", None, [], "opens verb"),
        ("Before you use merge sort, learn recursion.", None, [], "before you pattern"),
        ("Data Structures covers queues.", None, [], "course coverage verb"),
    ]
    rows = []
    for n, (text, term, frontier, focus) in enumerate(drafts, 1):
        candidates = sorted(node for node in graph.search_terms.get(words(term or ""), ())
                            if graph.nodes[node]["graph"] in {"cs", "common"})
        if term and len(candidates) < 2:
            raise ValueError(f"claims_hard: {term!r} is no longer ambiguous in the visible graph")
        if any(node not in graph.nodes for node in frontier):
            raise ValueError("claims_hard: frontier refers to a missing node")
        rows.append(case("claims_hard", f"CH{n:02}", {"text": text, "graph": "cs", "frontier": frontier},
                         {"status": "UNLABELLED", "review_focus": focus, "candidates": candidates,
                          "seed_sha256": graph.digest}))
    return rows


def forward_paths(graph: Graph, inputs: dict) -> list[dict]:
    goal, skill = inputs["goal"], inputs["card"]
    if [graph.nodes[node]["kind"] for node in (goal, skill)] != ["goal", "skill"]:
        raise ValueError("forward path needs a goal and a graph-backed card")
    needs = graph.edges[goal, skill, "needs"]
    paths = [
        {"nodes": [goal, skill, unit], "edges": [needs.gold(), edge.gold()],
         "hedge": any(item.review_state == "proposed" for item in (needs, edge))}
        for (src, unit, kind), edge in sorted(graph.edges.items())
        if src == skill and kind == "part_of" and graph.nodes[unit]["kind"] == "topic"
    ]
    if not paths:
        raise ValueError("forward path has no topic membership")
    return paths


def path_gold(graph: Graph, inputs: dict, prerequisites: dict[str, list[str]]) -> dict:
    skill = inputs["card"]
    if inputs["direction"] == "forward":
        if "unit" in inputs:
            raise ValueError("forward case must not supply a candidate unit")
        return {"paths": forward_paths(graph, inputs), "seed_sha256": graph.digest}
    if inputs["direction"] != "back" or graph.nodes[skill]["kind"] != "skill":
        raise ValueError("unrecognized why direction or missed skill")
    state = inputs["prerequisites"]
    if set(state) != set(prerequisites[skill]):
        raise ValueError("back path must supply proof state for each direct prerequisite")
    if any(item["proof"] not in {"Proven", "In progress", "Shaky", "Not started"} for item in state.values()):
        raise ValueError("unknown proof word")
    eligible = [node for node, item in state.items() if item["proof"] != "Proven"]
    best = min(eligible, key=lambda node: (state[node]["mastery"], -state[node]["goal_need"], node))
    edge = graph.edges[skill, best, "requires"]
    path = {"nodes": [skill, best], "edges": [edge.gold()], "hedge": edge.review_state == "proposed"}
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
    inputs = [{"direction": "forward", "goal": goal, "card": skill}
              for goal, skill, _ in rnd.sample(forward, 10)]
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
