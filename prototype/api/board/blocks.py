"""Board blocks: small, pre-designed building pieces the model composes inside fixed templates (P1-BRIEF §2).

The model never draws. It picks a template, picks blocks from a closed set, fills their props (enumerated variants,
bounded text, tokens, ids) and lists them; code lays them out (`layout()`), checks the result (text fits at the
minimum font size, no overlaps, inside the slot) and the frontend draws each block in the design system's look.

Contract (the frontend's Zod schema mirrors every rule here; fixtures in `board/gen/fixtures/`):

    board_draw.data = {"component": "compose", "template": T, "blocks": [Block, ...]}

Templates: chain (left to right), tree (top down, by edges), grid (rows × columns), axis (bars or timeline ticks
along one axis), compare (two sides), stack (top to bottom).

Model-level rules (Zod `superRefine` must match):
- R1 block ids unique; R2 every reference (edge from/to, near, target, over) names a block in the same compose;
- R3 the template allows the block type (TEMPLATE_BLOCKS);
- R4 counts: 1..16 blocks; at most 12 visible blocks (all but edge, highlight, bracket); per-template caps below;
- R5 chain: 2..6 items (node, step, term), edges join neighbours in list order;
- R6 tree: 2..10 nodes, edges node→node, every node but one root has exactly one parent, no cycles;
- R7 grid: cells have unique (row, col), rows 0..5, cols 0..3;
- R8 axis: exactly one axis; 2..8 bars or 2..8 ticks, not both;
- R9 compare: node, step, label and callout blocks carry `side`; at most 5 items per side;
- R10 stack: 1..7 items (step, code_line, callout, label, term, node);
- R11 edges only in chain and tree; edges join nodes, steps or terms.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from .components import ClosedModel

BlockId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,15}$")]


def _t(n: int):
    return Annotated[str, StringConstraints(min_length=1, max_length=n, pattern=r"^[^<>\n]*$")]


Tone = Literal["neutral", "accent", "good", "warn", "bad", "muted"]
Side = Literal["left", "right"]


class Node(ClosedModel):
    type: Literal["node"]
    id: BlockId
    label: _t(28)
    variant: Literal["plain", "accent", "muted", "start", "end", "decision"] = "plain"
    side: Side | None = None


class Edge(ClosedModel):
    type: Literal["edge"]
    id: BlockId
    source: BlockId = Field(alias="from")
    to: BlockId
    variant: Literal["arrow", "line", "dashed"] = "arrow"
    label: _t(14) | None = None


class Label(ClosedModel):
    type: Literal["label"]
    id: BlockId
    text: _t(40)
    variant: Literal["title", "caption", "note"] = "caption"
    near: BlockId | None = None
    side: Side | None = None


class Badge(ClosedModel):
    type: Literal["badge"]
    id: BlockId
    value: Annotated[str, StringConstraints(min_length=1, max_length=10, pattern=r"^[0-9+\-.,/%: ]+$")]
    unit: _t(8) | None = None
    tone: Tone = "neutral"
    near: BlockId


class Step(ClosedModel):
    type: Literal["step"]
    id: BlockId
    text: _t(40)
    state: Literal["todo", "now", "done"] = "todo"
    side: Side | None = None


class Cell(ClosedModel):
    type: Literal["cell"]
    id: BlockId
    row: Annotated[int, Field(ge=0, le=5)]
    col: Annotated[int, Field(ge=0, le=3)]
    text: _t(20)
    variant: Literal["head", "body", "key"] = "body"


class Bar(ClosedModel):
    type: Literal["bar"]
    id: BlockId
    label: _t(14)
    value: Annotated[int, Field(ge=0, le=100_000)]
    tone: Tone = "neutral"


class Axis(ClosedModel):
    type: Literal["axis"]
    id: BlockId
    label: _t(20)


class Tick(ClosedModel):
    type: Literal["tick"]
    id: BlockId
    when: _t(12)
    text: _t(32)
    tone: Tone = "neutral"


class Bracket(ClosedModel):
    type: Literal["bracket"]
    id: BlockId
    over: list[BlockId] = Field(min_length=2, max_length=6)
    text: _t(24)


class Highlight(ClosedModel):
    type: Literal["highlight"]
    id: BlockId
    target: BlockId
    tone: Literal["focus", "good", "warn"] = "focus"


class Callout(ClosedModel):
    type: Literal["callout"]
    id: BlockId
    text: _t(120)
    title: _t(24) | None = None
    tone: Literal["note", "key", "warn"] = "note"
    side: Side | None = None


class CodeLine(ClosedModel):
    type: Literal["code_line"]
    id: BlockId
    code: Annotated[str, StringConstraints(min_length=1, max_length=56, pattern=r"^[^\n]*$")]
    lang: Literal["python", "sql", "c", "java", "javascript", "pseudo"] = "pseudo"
    state: Literal["plain", "focus", "dim"] = "plain"


class Term(ClosedModel):
    type: Literal["term"]
    id: BlockId
    text: _t(12)
    role: Literal["var", "num", "op", "eq", "result"] = "var"
    sub: _t(6) | None = None


Block = Annotated[
    Node | Edge | Label | Badge | Step | Cell | Bar | Axis | Tick | Bracket | Highlight | Callout | CodeLine | Term,
    Field(discriminator="type"),
]
TemplateName = Literal["chain", "tree", "grid", "axis", "compare", "stack"]
OVERLAYS = {"edge", "highlight", "bracket"}
DECOR = {"label", "badge", "highlight", "bracket"}
TEMPLATE_BLOCKS: dict[str, set[str]] = {
    "chain": {"node", "step", "term", "edge"} | DECOR,
    "tree": {"node", "edge"} | DECOR,
    "grid": {"cell"} | DECOR,
    "axis": {"axis", "bar", "tick"} | DECOR,
    "compare": {"node", "step", "callout"} | DECOR,
    "stack": {"step", "code_line", "callout", "term", "node"} | DECOR,
}
CHAIN_ITEMS = {"node", "step", "term"}
STACK_ITEMS = {"step", "code_line", "callout", "label", "term", "node"}


class Compose(ClosedModel):
    component: Literal["compose"]
    template: TemplateName
    blocks: list[Block] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def _rules(self) -> Compose:
        check(self)
        return self


def _refs(b) -> list[str]:
    if isinstance(b, Edge):
        return [b.source, b.to]
    if isinstance(b, Bracket):
        return list(b.over)
    if isinstance(b, Highlight):
        return [b.target]
    if isinstance(b, (Label, Badge)) and b.near:
        return [b.near]
    return []


def check(c: Compose) -> None:
    """R1-R11 (module docstring). Raises ValueError with the rule id first."""
    ids = [b.id for b in c.blocks]
    if len(set(ids)) != len(ids):
        raise ValueError("R1: block ids must be unique")
    by = {b.id: b for b in c.blocks}
    for b in c.blocks:
        if any(r not in by or r == b.id for r in _refs(b)):
            raise ValueError(f"R2: {b.id} refers to a block that isn't here")
        if b.type not in TEMPLATE_BLOCKS[c.template]:
            raise ValueError(f"R3: {c.template} has no {b.type} block")
    if sum(b.type not in OVERLAYS for b in c.blocks) > 12:
        raise ValueError("R4: at most 12 visible blocks")
    edges = [b for b in c.blocks if isinstance(b, Edge)]
    if any(by[e.source].type not in CHAIN_ITEMS or by[e.to].type not in CHAIN_ITEMS for e in edges):
        raise ValueError("R11: edges join nodes, steps or terms")
    t = c.template
    if t == "chain":
        items = [b.id for b in c.blocks if b.type in CHAIN_ITEMS]
        if not 2 <= len(items) <= 6:
            raise ValueError("R5: a chain has 2 to 6 items")
        pos = {i: n for n, i in enumerate(items)}
        if any(abs(pos[e.source] - pos[e.to]) != 1 for e in edges):
            raise ValueError("R5: chain edges join neighbours")
    elif t == "tree":
        nodes = [b.id for b in c.blocks if b.type == "node"]
        if not 2 <= len(nodes) <= 10:
            raise ValueError("R6: a tree has 2 to 10 nodes")
        parent: dict[str, str] = {}
        for e in edges:
            if e.to in parent:
                raise ValueError("R6: a tree node has one parent")
            parent[e.to] = e.source
        roots = [n for n in nodes if n not in parent]
        if len(roots) != 1:
            raise ValueError("R6: a tree has exactly one root")
        for n in nodes:
            seen, cur = set(), n
            while cur in parent:
                if cur in seen:
                    raise ValueError("R6: a tree has no cycles")
                seen.add(cur)
                cur = parent[cur]
    elif t == "grid":
        cells = [(b.row, b.col) for b in c.blocks if isinstance(b, Cell)]
        if not cells or len(set(cells)) != len(cells):
            raise ValueError("R7: grid cells need unique row and column")
    elif t == "axis":
        n_axis = sum(b.type == "axis" for b in c.blocks)
        bars = sum(b.type == "bar" for b in c.blocks)
        ticks = sum(b.type == "tick" for b in c.blocks)
        if n_axis != 1 or (bars and ticks) or not (2 <= bars + ticks <= 8):
            raise ValueError("R8: one axis with 2 to 8 bars or 2 to 8 ticks")
    elif t == "compare":
        sided = [b for b in c.blocks if b.type in {"node", "step", "label", "callout"}]
        if any(getattr(b, "side", None) is None for b in sided):
            raise ValueError("R9: compare blocks need a side")
        for s in ("left", "right"):
            if sum(b.side == s and b.type != "label" for b in sided) > 5:
                raise ValueError("R9: at most 5 items per side")
    elif t == "stack":
        n = sum(b.type in STACK_ITEMS and not (isinstance(b, Label) and b.near) for b in c.blocks)
        if not 1 <= n <= 7:
            raise ValueError("R10: a stack has 1 to 7 items")


# ── layout: code places every block; the lint checks the result ───────────────────────────────

SLOT_SIZE = {"main": (640, 380), "left": (304, 380), "right": (304, 380), "top": (640, 176), "bottom": (640, 176),
             "a": (304, 176), "b": (304, 176), "c": (304, 176), "d": (304, 176)}
MIN_FONT = 14
CHAR_W = 8.0      # px per character at the minimum font size (a conservative average for the UI face)
MONO_W = 8.6      # monospace
LINE_H = 20
PAD = 8
GAP = 12


def _wrap(text: str, width: float, char_w: float = CHAR_W) -> list[str] | None:
    """Greedy word wrap; None when a single word can't fit the width."""
    per = int((width - 2 * PAD) // char_w)
    if per < 1:
        return None
    lines, cur = [], ""
    for word in text.split():
        if len(word) > per:
            return None
        nxt = f"{cur} {word}" if cur else word
        if len(nxt) <= per:
            cur = nxt
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


class LayoutError(ValueError):
    pass


def _text_of(b) -> str:
    for f in ("label", "text", "code", "value"):
        v = getattr(b, f, None)
        if v:
            return f"{v} {b.unit}" if isinstance(b, Badge) and b.unit else v
    return ""


def _box(b, x: float, y: float, w: float, max_h: float | None = None, mono: bool = False) -> dict:
    lines = [_text_of(b)] if mono else _wrap(_text_of(b), w)
    if lines is None or (mono and len(lines[0]) * MONO_W + 2 * PAD > w):
        raise LayoutError(f"L3: '{b.id}' text doesn't fit its width at {MIN_FONT}px")
    h = len(lines) * LINE_H + 2 * PAD
    if max_h is not None and h > max_h:
        raise LayoutError(f"L3: '{b.id}' text doesn't fit its height at {MIN_FONT}px")
    return {"id": b.id, "type": b.type, "x": round(x, 1), "y": round(y, 1), "w": round(w, 1), "h": round(h, 1),
            "lines": lines}


def layout(c: Compose, slot: str = "main") -> dict:
    """Place every block in the slot. Returns {w, h, boxes, links}. Raises LayoutError (an L3 lint) when text
    doesn't fit at MIN_FONT, a box leaves the slot, or two boxes overlap."""
    W, H = SLOT_SIZE[slot]
    boxes: dict[str, dict] = {}
    links: list[dict] = []
    top = 0.0
    titles = [b for b in c.blocks if isinstance(b, Label) and b.variant == "title" and not b.near and not b.side]
    for t in titles:
        boxes[t.id] = _box(t, 0, top, W)
        top += boxes[t.id]["h"] + GAP / 2
    tpl = c.template
    if tpl == "stack":
        y = top
        for b in c.blocks:
            if b.type in STACK_ITEMS and b.id not in boxes and not getattr(b, "near", None):
                boxes[b.id] = _box(b, 0, y, W, mono=b.type == "code_line")
                y += boxes[b.id]["h"] + GAP / 2
    elif tpl == "chain":
        items = [b for b in c.blocks if b.type in CHAIN_ITEMS]
        n, arrow = len(items), 28
        w = (W - (n - 1) * arrow) / n
        row = [_box(b, i * (w + arrow), top, w) for i, b in enumerate(items)]
        hmax = max(r["h"] for r in row)
        mid = top + (H - top) / 2 - hmax / 2
        for r in row:
            r["y"] = round(mid + (hmax - r["h"]) / 2, 1)
            boxes[r["id"]] = r
    elif tpl == "tree":
        top = _tree(c, W, top, boxes)
    elif tpl == "grid":
        cells = [b for b in c.blocks if isinstance(b, Cell)]
        rows, cols = max(b.row for b in cells) + 1, max(b.col for b in cells) + 1
        cw = W / cols
        y = top
        for r in range(rows):
            in_row = [b for b in cells if b.row == r]
            made = [_box(b, b.col * cw, y, cw) for b in in_row]
            h = max((m["h"] for m in made), default=LINE_H + 2 * PAD)
            for m in made:
                m["h"] = h
                boxes[m["id"]] = m
            y += h
    elif tpl == "axis":
        _axis(c, W, H, top, boxes)
    elif tpl == "compare":
        cw = (W - 2 * GAP) / 2
        for s, x0 in (("left", 0.0), ("right", cw + 2 * GAP)):
            y = top
            for b in c.blocks:
                if getattr(b, "side", None) == s and b.type in {"node", "step", "label", "callout"}:
                    boxes[b.id] = _box(b, x0, y, cw)
                    y += boxes[b.id]["h"] + GAP / 2
    # decorations: near-labels and badges sit under their target; captions/notes at the bottom
    bottom = H
    for b in c.blocks:
        if isinstance(b, (Label, Badge)) and getattr(b, "near", None):
            t = boxes.get(b.near)
            if t is None:
                raise LayoutError(f"L3: '{b.id}' points at a block with no place")
            bw = min(t["w"], max(64.0, len(_text_of(b)) * CHAR_W + 2 * PAD))
            boxes[b.id] = _box(b, t["x"] + (t["w"] - bw) / 2, t["y"] + t["h"] + 4, bw)
        elif isinstance(b, Label) and b.id not in boxes:
            box = _box(b, 0, 0, W)
            bottom -= box["h"]
            box["y"] = round(bottom, 1)
            boxes[b.id] = box
    for b in c.blocks:
        if isinstance(b, Edge):
            links.append({"id": b.id, "from": b.source, "to": b.to, "variant": b.variant, "label": b.label})
            if b.label:
                s, t = boxes[b.source], boxes[b.to]
                lw = len(b.label) * CHAR_W + 2 * PAD
                cx, cy = (s["x"] + s["w"] / 2 + t["x"] + t["w"] / 2) / 2, (s["y"] + s["h"] + t["y"]) / 2
                if c.template == "chain":  # under the gap between the two items
                    cy = max(s["y"] + s["h"], t["y"] + t["h"]) + 4 + (LINE_H + 2 * PAD) / 2
                boxes[b.id] = {"id": b.id, "type": "edge_label", "x": round(cx - lw / 2, 1),
                               "y": round(cy - (LINE_H + 2 * PAD) / 2, 1), "w": round(lw, 1),
                               "h": LINE_H + 2 * PAD, "lines": [b.label]}
        elif isinstance(b, Bracket):
            over = [boxes[i] for i in b.over if i in boxes]
            x0, x1 = min(o["x"] for o in over), max(o["x"] + o["w"] for o in over)
            y1 = max(o["y"] + o["h"] for o in over) + 4
            boxes[b.id] = _box(b, x0, y1 + 8, x1 - x0)
            boxes[b.id]["type"] = "bracket"
        elif isinstance(b, Highlight):
            links.append({"id": b.id, "highlight": b.target, "tone": b.tone})
    _no_overlap(boxes, W, H)
    return {"w": W, "h": H, "template": c.template, "boxes": list(boxes.values()), "links": links}


def _tree(c: Compose, W: float, top: float, boxes: dict) -> float:
    nodes = [b for b in c.blocks if b.type == "node"]
    kids: dict[str, list[str]] = {n.id: [] for n in nodes}
    parent = {}
    for e in c.blocks:
        if isinstance(e, Edge):
            kids[e.source].append(e.to)
            parent[e.to] = e.source
    root = next(n.id for n in nodes if n.id not in parent)
    depth, order = {root: 0}, []

    def walk(n):
        for k in kids[n]:
            depth[k] = depth[n] + 1
            walk(k)
        if not kids[n]:
            order.append(n)

    walk(root)
    leaves = len(order)
    w = min(150.0, (W - (leaves - 1) * GAP) / leaves)
    left = (W - leaves * w - (leaves - 1) * GAP) / 2
    xs: dict[str, float] = {leaf: left + i * (w + GAP) for i, leaf in enumerate(order)}

    def place(n):
        if n in xs:
            return xs[n]
        cs = [place(k) for k in kids[n]]
        xs[n] = (min(cs) + max(cs)) / 2
        return xs[n]

    place(root)
    by = {b.id: b for b in nodes}
    made = {n: _box(by[n], xs[n], 0, w) for n in xs}
    levels = max(depth.values()) + 1
    row_h = max(m["h"] for m in made.values())
    for n, m in made.items():
        m["y"] = round(top + depth[n] * (row_h + 40), 1)
        boxes[n] = m
    return top + levels * (row_h + 40)


def _axis(c: Compose, W: float, H: float, top: float, boxes: dict) -> None:
    axis = next(b for b in c.blocks if isinstance(b, Axis))
    items = [b for b in c.blocks if b.type in {"bar", "tick"}]
    n = len(items)
    slot_w = W / n
    ab = _box(axis, 0, 0, W)
    ab["y"] = round(H - ab["h"], 1)
    boxes[axis.id] = ab
    base = ab["y"] - 4
    if isinstance(items[0], Bar):
        labels = [_box(b, i * slot_w, 0, slot_w) for i, b in enumerate(items)]
        lh = max(lb["h"] for lb in labels)
        room = base - lh - top - (LINE_H + 2 * PAD)
        if room < 40:
            raise LayoutError("L3: bars have no room; fewer blocks or shorter labels")
        peak = max(b.value for b in items) or 1
        for i, (b, lb) in enumerate(zip(items, labels, strict=True)):
            lb["y"] = round(base - lh, 1)
            lb["bar"] = {"x": round(i * slot_w + slot_w * 0.2, 1), "w": round(slot_w * 0.6, 1),
                         "h": round(room * b.value / peak, 1), "base": round(base - lh, 1), "value": b.value}
            boxes[b.id] = lb
    else:
        half = (base - top) / 2
        for i, b in enumerate(items):
            w = min(2 * slot_w - GAP, 200.0)
            box = _box(b, i * slot_w + slot_w / 2 - w / 2, 0, w)
            box["x"] = round(min(max(box["x"], 0), W - box["w"]), 1)
            box["y"] = round(top + (0 if i % 2 == 0 else half) + 2, 1)
            box["when"] = b.when  # drawn as the tick's first line, above the text
            box["h"] += LINE_H
            if box["h"] > half - 4:
                raise LayoutError(f"L3: '{b.id}' text doesn't fit its height at {MIN_FONT}px")
            boxes[b.id] = box


def _no_overlap(boxes: dict, W: float, H: float) -> None:
    items = list(boxes.values())
    for b in items:
        if b["x"] < -0.5 or b["y"] < -0.5 or b["x"] + b["w"] > W + 0.5 or b["y"] + b["h"] > H + 0.5:
            raise LayoutError(f"L3: '{b['id']}' falls outside its slot")
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if a["x"] < b["x"] + b["w"] - 0.5 and b["x"] < a["x"] + a["w"] - 0.5 and \
                    a["y"] < b["y"] + b["h"] - 0.5 and b["y"] < a["y"] + a["h"] - 0.5:
                raise LayoutError(f"L3: '{a['id']}' and '{b['id']}' overlap")


def parts(c: Compose) -> frozenset[str]:
    """Focus tags and marks point at `<draw id>.<block id>`."""
    return frozenset(b.id for b in c.blocks)
