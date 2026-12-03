"""Builds cases/claim_validator.jsonl from the graph seed, deterministically (seed 15). Re-run after the seed changes.

    PYTHONPATH=. python -m evals.plux.make_claims

100 planted false claims: 40 with a real `requires` edge turned round, 60 naming two skills of one graph with no edge
either way. 200 good sentences: 100 prerequisite claims along real `requires` edges, and 100 sentences that mention a
skill with no claim pattern (04c §6: a mention with no claim is not checked). Prerequisite claims only for now; count
and proof claims need a turn's tool results, so they come from real v2 replies later (T042, open).
"""
from __future__ import annotations

import json
import random

from evals.plux.check_cases import CASES
from evals.plux.graph import load

LINKS = ("builds on", "needs", "requires", "leans on")          # the claim verbs of 04c §6
MENTIONS = ("Let's practise {a} today.", "Your next card is about {a}.", "We looked at {a} last time.",
            "Here is a short note on {a}.")


def _short(name: str) -> bool:
    return 2 <= len(name) <= 48 and name.count(",") == 0


def build(seed: int = 15) -> list[dict]:
    g, rnd = load(), random.Random(seed)
    name = {s: n for s, (_, n) in g.skills.items() if _short(n)}
    graph_of = {s: gr for s, (gr, _) in g.skills.items()}
    edges = sorted((a, b) for a, b in g.requires if a in name and b in name and (b, a) not in g.requires)
    rnd.shuffle(edges)
    by_graph: dict[str, list[str]] = {}
    for s in sorted(name):
        by_graph.setdefault(graph_of[s], []).append(s)

    rows: list[dict] = []

    def add(kind: str, why: str, a: str, b: str | None, text: str) -> None:
        rows.append({"id": f"{kind[0]}{len([r for r in rows if r['kind'] == kind]) + 1:03d}", "kind": kind,
                     "why": why, "skills": [x for x in (a, b) if x], "graph": graph_of[a], "sentence": text,
                     "context": {"graph": graph_of[a]}})

    for a, b in edges[:40]:  # turned round: b does not require a
        add("planted", "reversed", b, a, f"{name[b]} {rnd.choice(LINKS)} {name[a]}.")
    graphs = sorted(gr for gr, ss in by_graph.items() if len(ss) > 20)
    while len([r for r in rows if r["kind"] == "planted"]) < 100:
        ss = by_graph[rnd.choice(graphs)]
        a, b = rnd.sample(ss, 2)
        if (a, b) in g.requires or (b, a) in g.requires:
            continue
        add("planted", "no_edge", a, b, f"{name[a]} {rnd.choice(LINKS)} {name[b]}.")
    for a, b in edges[40:140]:
        add("good", "edge", a, b, f"{name[a]} {rnd.choice(LINKS)} {name[b]}.")
    for s in rnd.sample(sorted(name), 100):
        add("good", "mention", s, None, rnd.choice(MENTIONS).format(a=name[s]))
    return rows


def main() -> int:
    rows = build()
    path = CASES / "claim_validator.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"wrote {len(rows)} rows to {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
