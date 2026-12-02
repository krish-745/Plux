"""Tool 8, show_cards(ids, around) (04c §3; schema 04h §3; 03e DAT-05 and DSY-03). Read only; code fills the data.

- Cards: up to 6 skill ids (the prototype's cards are skills), each with its name and proof word. The proof word
  comes from views.model rows through context.proof_word, never from the engine's state; a skill with no row is
  Not started. Emits a `show` event of kind `cards` on ctx.actions.
- Map (`around` = {skill, steps 1 or 2}), DAT-05: direct `requires` edges, what feeds the skill (`before`) and what
  leans on it (`after`), never the whole graph. At most SIDE_CAP nodes a side on screen; the result keeps the true
  counts for "{before} skills feed this one and {after} lean on it". Every edge is unreviewed, so `hedge` is true.
  Decided 2026-12-01: built in full, gated until G-EDGE passes (03e §4); flip MAP_GATED then.
Read-only `show` events go out when the tool runs (llm_v2_a §2); Claude-A turns ctx.actions into the stream event."""

from __future__ import annotations

from typing import Any

from prototype.api.v2tools._common import err, gate, strict

MAP_GATED = True  # TODO(map-gate): 03e §4, DAT-05 waits for G-EDGE (R-230); set False when it passes
MAX_IDS = 6
SIDE_CAP = 12
STATUS_EDGE = "unreviewed"

TOOL = strict("show_cards", "Show skill cards on screen with their proof words: up to 6 ids, or the map around one "
              "skill (what feeds it and what leans on it, 1 or 2 steps). Code fills the cards.",
              {"ids": {"type": ["array", "null"], "items": {"type": "string"}, "maxItems": MAX_IDS},
               "around": {"type": ["object", "null"],
                          "properties": {"skill": {"type": "string"}, "steps": {"type": "integer", "enum": [1, 2]}},
                          "required": ["skill", "steps"], "additionalProperties": False}})
LANES = ("main", "talk")
ON_UNTRUSTED = True
STATUS = "Pulling your cards"


# ---- seams (tests replace these) ----

def _graph() -> tuple[dict[str, str], dict[str, str], dict[str, list[str]]]:
    """(kinds, names, requires: src -> [dst it requires]) from the graph, each read once per process."""
    from prototype.api import explain_path
    from prototype.api.context import requires_of

    g = explain_path.graph()
    return g.kinds, g.names, requires_of()


def _rows(ctx: Any) -> dict[str, dict]:
    from prototype.api import views

    return {r["topic"]: r for r in views.model(ctx.w, ctx.sid)["topics"]}


# ---- the tool ----

def _card(sid_rows: dict, names: dict, node: str) -> dict:
    from prototype.api.context import proof_word

    return {"id": node, "name": names.get(node) or node, "proof_word": proof_word(sid_rows.get(node))}


def _safe_rows(ctx: Any) -> dict[str, dict]:
    try:
        return _rows(ctx)
    except Exception:  # noqa: BLE001 - no rows means every skill shows as Not started
        return {}


def _walk(start: str, nxt: dict[str, list[str]], steps: int) -> dict[str, int]:
    """Breadth first: node -> its step (1..steps) from start along nxt."""
    seen = {start: 0}
    frontier = [start]
    for step in range(1, steps + 1):
        new = []
        for n in frontier:
            for m in sorted(nxt.get(n, ())):
                if m not in seen:
                    seen[m] = step
                    new.append(m)
        frontier = new
    seen.pop(start)
    return seen


def run(ctx: Any, args: dict) -> dict:
    no = gate(ctx, "show_cards", LANES, ON_UNTRUSTED)
    if no:
        return no
    a = args or {}
    ids, around = a.get("ids"), a.get("around")
    try:
        kinds, names, requires = _graph()
    except Exception:  # noqa: BLE001
        return err("timeout", what="graph")
    if around:
        return _map(ctx, around, kinds, names, requires)
    if not ids or not isinstance(ids, list) or len(ids) > MAX_IDS:
        return err("unsupported", supported=[f"ids: 1 to {MAX_IDS} skill ids", "around: {skill, steps 1 or 2}"])
    ids = list(dict.fromkeys(str(i) for i in ids))
    bad = [i for i in ids if kinds.get(i) != "skill"]
    if bad:
        return err("not_found", ids=bad)
    rows = _safe_rows(ctx)
    cards = [_card(rows, names, i) for i in ids]
    ctx.actions.append({"type": "show", "kind": "cards", "data": {"cards": cards}})
    return {"shown": "cards", "cards": cards}


def _map(ctx: Any, around: dict, kinds: dict, names: dict, requires: dict[str, list[str]]) -> dict:
    if MAP_GATED:
        return err("gated", gate="G-EDGE")
    skill, steps = around.get("skill"), around.get("steps")
    if steps not in (1, 2):
        return err("unsupported", supported=["steps: 1 or 2"])
    if kinds.get(skill) != "skill":
        return err("not_found", skill=skill)
    leans: dict[str, list[str]] = {}
    for src, dsts in requires.items():
        for d in dsts:
            leans.setdefault(d, []).append(src)
    before = _walk(skill, requires, steps)
    after = {n: s for n, s in _walk(skill, leans, steps).items() if n not in before}
    rows = _safe_rows(ctx)

    def side(found: dict[str, int], name: str) -> list[dict]:
        keep = sorted(found, key=lambda n: (found[n], n))[:SIDE_CAP]
        return [{**_card(rows, names, n), "side": name, "step": found[n]} for n in keep]

    nodes = [{**_card(rows, names, skill), "side": "center", "step": 0}] + side(before, "before") + side(after, "after")
    shown = {n["id"] for n in nodes}
    edges = [{"src": s, "dst": d, "type": "requires", "status": STATUS_EDGE}
             for s in sorted(shown) for d in sorted(requires.get(s, ())) if d in shown]
    ctx.actions.append({"type": "show", "kind": "map", "data": {"skill": skill, "nodes": nodes, "edges": edges,
                                                                "before_total": len(before), "after_total": len(after)}})
    return {"shown": "map", "skill": skill, "before": len(before), "after": len(after),
            "hedge": any(e["status"] != "reviewed" for e in edges)}
