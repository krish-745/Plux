"""pipeline/skillmap.py: the cell parser, and the goals it wrote (pick-n groups point at real goal links)."""
import json
from pathlib import Path

from skillmap import split_l3

KG = Path(__file__).resolve().parent.parent / "kg"


def test_split_keeps_parentheses_and_drops_goal():
    assert split_l3("Bayes' theorem, Distributions (Normal, Bernoulli, Poisson), Expectation & variance") == [
        "Bayes' theorem", "Distributions (Normal, Bernoulli, Poisson)", "Expectation & variance"]
    assert split_l3("Pitch deck structure, Handling Q&A. Goal: one pitch scored on the rubric") == [
        "Pitch deck structure", "Handling Q&A"]


def test_goal_groups_are_consistent():
    for graph in ("cs", "founder", "design"):
        for g in json.loads((KG / graph / "goals.json").read_text(encoding="utf-8")):
            groups = g.get("groups", {})
            members = {}
            for link in g["skills"]:
                if "group" in link:
                    members.setdefault(link["group"], []).append(link["skill"])
            assert set(members) == set(groups), g["id"]
            for gid, n in groups.items():
                l1 = KG / graph / "ext" / "courses" / f"{gid}.json"  # an L1 group counts L2s
                units = len(json.loads(l1.read_text(encoding="utf-8"))["topics"]) if l1.exists() else len(members[gid])
                assert 0 < n < units, (g["id"], gid)
