# ruff: noqa: E501  (prompt text: long lines are what the model reads)
"""Code picks the candidate components, then builds the scene prompt in 04b's five layers (04b:93-94).

1. Code picks up to three checked kinds from the card's skill words and course family; no fit means an explain
   lesson (G4). 2. The prompt: the command catalogue and the candidates' component rows (generated from the
   registry), teaching rules, the family's idiom, the student block, and the card. Bump PROMPT_VERSION when any
   wording here changes; it is part of scene_version and so of the cache key.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache

from prototype.api.config import ROOT

from . import catalog

PROMPT_VERSION = "scene-blocks-2"

KEYWORDS: dict[str, tuple[str, ...]] = {
    "tree": ("binary search tree", "bst", "search tree", "avl", "heap"),
    "graph": ("graph", "bfs", "dfs", "breadth", "depth-first", "traversal", "shortest path", "dijkstra", "network",
              "spanning tree", "topolog"),
    "sort": ("sort", "sorting"),
    "stack": ("recursion", "recursive", "call stack", "factorial"),
    "schedule": ("scheduling", "cpu", "sjf", "fcfs", "round robin", "process"),
    "table": ("sql", "select", "query", "queries", "database", "relational", "prioriti", "rice"),
    "matrix": ("matrix", "matrices", "linear algebra", "determinant", "linear transformation"),
    "probtree": ("probability", "bayes", "conditional", "random variable", "distribution", "expected value",
                 "independen"),
    "confusion": ("classification", "classifier", "precision", "recall", "confusion", "logistic"),
    "timeline": ("history", "ancient", "medieval", "modern india", "revolution", "timeline", "dynasty", "empire",
                 "movement", "freedom struggle", "war"),
    "flow": ("decision", "flowchart", "control flow", "conditional statement", "if-else", "branching"),
    "loop": ("loop", "iteration", "iterative", "array", "arrays", "for loop", "while"),
    "chart": ("growth", "trend", "retention", "metrics", "data visual", "time series", "chart", "average"),
    "compound": ("interest", "compound", "present value", "discount", "npv", "time value", "annuity"),
    "market": ("supply", "demand", "equilibrium", "elasticity", "price ceiling", "price floor"),
    "funnel": ("funnel", "conversion", "aarrr", "acquisition", "activation"),
    "equation": ("ltv", "cac", "unit economics", "lifetime value"),
    "contrast": ("contrast", "colour", "color", "wcag", "accessib"),
}
FAMILY_IDIOM = {
    "cs": "Computer science: show the data structure, trace one step at a time, name the invariant.",
    "common": "Foundations: one worked case, then the general rule.",
    "econ": "Economics: numbers first, then the intuition; say what changes when one input moves.",
    "me": "Engineering: a labelled diagram, the governing relation, units always.",
    "upsc": "Civil services: dates and causes in order; one cause, one effect per line.",
    "design": "Design: show it, then the rule that judges it.",
    "founder": "Founders: a small company's numbers, then the decision they drive.",
}
EXPLAIN = ["compose"]  # the model composes blocks; legacy explain kinds stay for code-built openers only


@dataclass(frozen=True)
class Card:
    skill_id: str
    name: str
    course_id: str
    family: str


@lru_cache(maxsize=1)
def cards() -> dict[str, Card]:
    out = {}
    for path in sorted((ROOT / "seed_data" / "kg").glob("*/kg_skills.json")):
        family = path.parent.name
        for row in json.loads(path.read_text(encoding="utf-8")):
            out.setdefault(row["id"], Card(row["id"], row.get("name") or row["id"], row.get("course_id", ""), family))
    return out


def candidates(card: Card) -> list[str]:
    """Up to three checked kinds whose words appear in the skill's name or id, best match first."""
    words = f" {card.name.lower()} {card.skill_id.replace('_', ' ').lower()} "
    scored = []
    for name, keys in KEYWORDS.items():
        hits = sum(1 for k in keys if re.search(rf"(?<![a-z]){re.escape(k)}", words))
        if hits:
            spec = catalog.BY_NAME[name]
            scored.append((-hits, 0 if card.family in spec.families else 1, name))
    if card.family == "upsc" and not scored:
        scored.append((0, 0, "timeline"))
    return [name for *_, name in sorted(scored)[:3]]


RULES = """You write one Board lesson as NDJSON: one JSON object per line, nothing else (no code fence, no prose).
Line 1: {"title":"<= 8 words","beats":<number of beats>}
Every other line holds exactly one Board command: {"beat":<0-based beat index>,"name":"<beat name>","cmd":<command>}
All lines of a beat are consecutive, in teaching order. Example start:
{"title":"Where does a new key go?","beats":4}
{"beat":0,"name":"placement","cmd":{"command":"board_layout","template":"single"}}
{"beat":0,"name":"placement","cmd":{"command":"board_draw","id":"ex","slot":"main","data":{"component":"tree","keys":[8,3,10],"insert":5}}}

Commands (exact keys; optional keys may be left out):
- {"command":"board_layout","template":"single|split|stack|grid2x2"}  slots: single=main; split=left,right; stack=top,bottom; grid2x2=a,b,c,d
- {"command":"board_draw","id":"<id>","slot":"<slot>","data":<component>}
- {"command":"board_write","id":"<id>","slot":"<slot>" OR "near":"<id>","kind":"text|math|code|list|callout|quote","content":"<= 120 chars (250 in main)","style":"plain|rule|muted"}  a rule-style line is at most 9 words
- {"command":"board_say","text":"<= 2 sentences, <= 24 words"}  may wrap a word in <f ref="<target>">word</f> to point (at most 2 per sentence)
- {"command":"board_point","target":"<target>"}   {"command":"board_mark","target":"<target>","style":"circle|underline|highlight"}
- {"command":"board_variant","component_id":"<id>","data":<same component kind, new numbers, different answer>}
- {"command":"board_ask","component_id":"<checked component id>","ask":"choose|fill"}  choose when the component's answer is a label, fill when it is a number
- {"command":"board_clear","region":"all","keep":["<id>"]}
Ids: lowercase letters, digits, _ or -. A target is an element id, or "<id>.<part>" with a part from the component's parts list.

Components (only these):
{catalogue}

Rules:
1. Draw first: the first beat starts with board_layout then board_draw. Nothing is said or written before the first draw.
2. Code computes every answer. Never state, hint or write the answer to an open ask. Never write "answer:" or "solution".
3. Every number in a board_say must already appear in a drawn component's data.
4. One component per slot. To show a second one, board_clear the slot first (keep what stays), or start with a split layout. Every board_write needs an id.
5. One idea per lesson. Short lines, numerals, everyday words. No markdown, links, or angle brackets except <f> tags: write comparisons in words ("more than 3", not "> 3").
{mode_rules}
6. Use 5 to 7 beats and at most 8 commands per beat. Every beat has at least one board_say, and most have two: Plux talks the student through each step like a tutor, never a silent beat. Every beat also acts on the drawing: board_point or board_mark a part while it is said (use <f> tags), or draw or write next to it. A beat that only writes text is too thin. Keep it under 5 minutes.\n7. Beat names come only from the list below; any other name is rejected."""

CHECKED_RULES = """Beats, in order: "placement" (draw a checked component, one board_say, then board_ask), then 2-4 of "why", "build", "rule", "your_turn" (include a "rule" beat with a style "rule" board_write) (your_turn ends with its own board_ask), then "transfer": board_clear keeping the component, board_variant with new numbers whose answer differs from placement, board_ask on that component.
A graded beat (placement, your_turn, transfer) ends with exactly one board_ask; other beats have none."""
EXPLAIN_RULES = """This card has no checked component, so it is an explain lesson: no board_ask anywhere. Beats, in order: "why" (draw a compose of blocks, then say why it matters), 2-4 of "build", "rule" (include a "rule" beat with a style "rule" board_write), then "say_back" (a board_say asking the student to explain it back in one sentence)."""


def messages(card: Card, *, level: str = "beginner", language: str = "en", seed: int = 0,
             goal: str | None = None, mode: str | None = None,
             prefix: list[dict] | None = None) -> tuple[list[dict], str]:
    """The scene call's messages and the lesson mode. The system block is stable per (mode, candidates) so the
    provider's prefix cache can reuse it; the card and student go in the user block."""
    picks = candidates(card)
    mode = mode or ("checked" if picks else "explain")
    if mode == "explain":
        picks = []
    names = picks + EXPLAIN if picks else EXPLAIN
    system = RULES.replace("{catalogue}", catalog.prompt_catalogue(names) + "\n\n" + catalog.prompt_blocks()).replace(
        "{mode_rules}", CHECKED_RULES if mode == "checked" else EXPLAIN_RULES)
    user = (f"Card: skill_id \"{card.skill_id}\", \"{card.name}\" (course {card.course_id}).\n"
            f"Family idiom: {FAMILY_IDIOM.get(card.family, FAMILY_IDIOM['common'])}\n"
            f"Student: level {level}; language {language}" + (f"; goal: {goal}" if goal else "") + ".\n"
            + (f"Checked components that fit, best first: {', '.join(picks)}. Use one of them for the graded beats.\n"
               if picks else "")
            + f"Variation seed: {seed} (pick different numbers or examples for different seeds).")
    if prefix:
        lines = "\n".join(json.dumps({"beat": i, "name": b["name"], "cmd": c}, separators=(",", ":"))
                          for i, b in enumerate(prefix) for c in b["commands"])
        user += (f"\n\nBeats 0-{len(prefix) - 1} are already on the Board, written by code. Don't repeat them; "
                 f"keep their ids and build on them. Your first line is beat {len(prefix)} (a header line is "
                 f"optional).\n{lines}")
    return [{"role": "system", "content": system}, {"role": "user", "content": user}], mode


def repair_messages(base: list[dict], *, beat: str, bad: str, error: str, state: str) -> list[dict]:
    """One repair call (04b:96): the original prompt, the Board state, the failing command and the lint's error."""
    note = (f"While streaming the lesson, a command in beat \"{beat}\" failed a check.\n"
            f"Failed: {bad[:600]}\nError: {error}\nBoard now: {state}\n"
            "Reply with NDJSON only: the line(s) that replace it, same format {\"beat\":..,\"name\":..,\"cmd\":..} "
            "(they may end the beat with its board_ask if the beat needs one). Fix only this; nothing else.")
    return [*base, {"role": "user", "content": note}]


def scene_version() -> str:
    return f"{PROMPT_VERSION}:{catalog.catalog_version()}"
