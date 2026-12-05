# ruff: noqa: E501  (registry rows: one spec per call, read as a table)
"""The component registry: one entry per Board component, the single source of truth (PRD v2 04b A.3).

Each `Spec` holds the data schema (a closed Pydantic model), a one-line description and a tiny example the model
sees, the tier (checked: code computes every answer; explain: never graded) and, for checked kinds, the function that
computes the answer. The prompt's catalogue is generated from these rows (`prompt_catalogue`), and `catalog_version`
hashes them, so a change to any component changes the scene cache key.

The 8 built kinds wrap `board/components.py` unchanged. The new checked kinds port the frontend's
`scenes/checked.ts` and `scenes/wide.ts` maths so both sides agree; each has a pinned unit test (04b:71).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from typing import Annotated, Literal, Union

from pydantic import Field, StringConstraints, TypeAdapter

from .. import blocks
from .. import components as built
from ..components import ClosedModel, Exercise, Number, Positive, _unique, _winner

Short = Annotated[str, StringConstraints(min_length=1, max_length=48)]
Node = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9]{1,2}$")]
Prob = Annotated[str, StringConstraints(pattern=r"^\d{1,2}/\d{1,2}$")]
Line = Annotated[str, StringConstraints(min_length=1, max_length=72)]


# ── new checked kinds ──────────────────────────────────────────────────────────────────────────────

class Graph(ClosedModel):
    component: Literal["graph"]
    nodes: list[Node] = Field(min_length=3, max_length=8)
    edges: list[Annotated[list[Node], Field(min_length=2, max_length=2)]] = Field(min_length=2, max_length=12)
    start: Node
    order: Literal["bfs", "dfs"]
    visit: Annotated[int, Field(ge=2, le=8)]  # ask: which node is visited this many-th (1 = start)


class Sort(ClosedModel):
    component: Literal["sort"]
    algo: Literal["bubble", "insertion"]
    nums: list[Number] = Field(min_length=4, max_length=7)
    after_pass: Annotated[int, Field(ge=1, le=6)]
    position: Annotated[int, Field(ge=1, le=7)]  # ask: the number at this 1-based position after that pass


class Branch(ClosedModel):
    label: Short
    p: Prob


class ProbTree(ClosedModel):
    component: Literal["probtree"]
    first: list[Branch] = Field(min_length=2, max_length=3)
    second: list[list[Branch]] = Field(min_length=2, max_length=3)
    path: Annotated[list[Annotated[int, Field(ge=0, le=2)]], Field(min_length=2, max_length=2)]


class Confusion(ClosedModel):
    component: Literal["confusion"]
    positive: Short
    tp: Annotated[int, Field(ge=0, le=10_000)]
    fp: Annotated[int, Field(ge=0, le=10_000)]
    fn: Annotated[int, Field(ge=0, le=10_000)]
    tn: Annotated[int, Field(ge=0, le=10_000)]
    metric: Literal["precision", "recall", "accuracy"]


class Event(ClosedModel):
    label: Short
    year: Annotated[int, Field(ge=-3000, le=2100)]


class Timeline(ClosedModel):
    component: Literal["timeline"]
    events: list[Event] = Field(min_length=3, max_length=8)
    question: Literal["earliest", "latest", "gap"]
    pair: list[Annotated[int, Field(ge=0, le=7)]] = Field(default_factory=list, max_length=2)  # for gap


class Check(ClosedModel):
    op: Literal[">", ">=", "<", "<="]
    value: Number
    then: Short


class Flow(ClosedModel):
    component: Literal["flow"]
    input_label: Short
    input_value: Number
    checks: list[Check] = Field(min_length=1, max_length=4)
    otherwise: Short


class Loop(ClosedModel):
    component: Literal["loop"]
    acc: Number
    start: Annotated[int, Field(ge=0, le=20)]
    stop: Annotated[int, Field(ge=1, le=21)]  # exclusive, as in range()
    step: Annotated[int, Field(ge=1, le=5)]
    op: Literal["+", "*"]
    term: Literal["i", "i*i", "2*i"]
    only: Literal["all", "even", "odd"] = "all"


class Point(ClosedModel):
    label: Short
    v: Number


class Chart(ClosedModel):
    component: Literal["chart"]
    title: Short
    points: list[Point] = Field(min_length=3, max_length=8)
    question: Literal["biggest_rise", "average"]


class Compound(ClosedModel):
    component: Literal["compound"]
    principal: Positive
    rate_percent: Annotated[int, Field(ge=1, le=30)]
    years: Annotated[int, Field(ge=1, le=10)]


class Market(ClosedModel):
    component: Literal["market"]  # supply and demand, straight lines: Qd = a - b*P, Qs = c + d*P
    demand_a: Positive
    demand_b: Positive
    supply_c: Number
    supply_d: Positive


# ── explain primitives: any subject, never graded ──────────────────────────────────────────────

class DNode(ClosedModel):
    id: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,15}$")]
    label: Short


class Diagram(ClosedModel):
    component: Literal["diagram"]
    nodes: list[DNode] = Field(min_length=2, max_length=8)
    edges: list[Annotated[list[Short], Field(min_length=2, max_length=3)]] = Field(max_length=12)  # [from, to, label?]


class Compare(ClosedModel):
    component: Literal["compare"]
    left: Short
    right: Short
    rows: list[Annotated[list[Line], Field(min_length=2, max_length=2)]] = Field(min_length=1, max_length=6)


class Steps(ClosedModel):
    component: Literal["steps"]
    items: list[Line] = Field(min_length=2, max_length=7)


class Code(ClosedModel):
    component: Literal["code"]
    language: Literal["python", "sql", "c", "java", "javascript", "pseudo"]
    lines: list[Annotated[str, StringConstraints(max_length=72)]] = Field(min_length=1, max_length=12)
    highlight: list[Annotated[int, Field(ge=1, le=12)]] = Field(default_factory=list, max_length=4)


class Plot(ClosedModel):
    component: Literal["plot"]
    x_label: Short
    y_label: Short
    points: list[Annotated[list[Number], Field(min_length=2, max_length=2)]] = Field(min_length=2, max_length=12)


class Grid(ClosedModel):
    component: Literal["grid"]
    columns: list[Short] = Field(min_length=2, max_length=4)
    rows: list[list[Short]] = Field(min_length=1, max_length=6)


# ── answer code for the new checked kinds ──────────────────────────────────────────────────────

def _graph(d: Graph) -> Exercise:
    _unique(d.nodes)
    if d.start not in d.nodes or any(a not in d.nodes or b not in d.nodes or a == b for a, b in d.edges):
        raise ValueError("graph edges and start must use listed nodes")
    _unique([tuple(sorted(e)) for e in d.edges])

    def nbrs(n):
        return sorted({b for a, b in d.edges if a == n} | {a for a, b in d.edges if b == n})

    order: list[str] = []
    if d.order == "bfs":
        seen, queue = {d.start}, [d.start]
        while queue:
            node = queue.pop(0)
            order.append(node)
            for x in nbrs(node):
                if x not in seen:
                    seen.add(x)
                    queue.append(x)
    else:
        def go(node):
            order.append(node)
            for x in nbrs(node):
                if x not in order:
                    go(x)
        go(d.start)
    if d.visit > len(order):
        raise ValueError("graph traversal is shorter than the asked visit")
    return Exercise(f"Which node does {d.order.upper()} from {d.start} visit {_nth(d.visit)}?", order[d.visit - 1],
                    tuple(n for n in d.nodes if n != d.start), frozenset(f"node:{n}" for n in d.nodes))


def _nth(n: int) -> str:
    return {2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth"}[n]


def sort_passes(nums: list[int], algo: str) -> list[list[int]]:
    a, rows = list(nums), []
    if algo == "bubble":
        for p in range(len(a) - 1):
            for j in range(len(a) - 1 - p):
                if a[j] > a[j + 1]:
                    a[j], a[j + 1] = a[j + 1], a[j]
            rows.append(list(a))
    else:
        for i in range(1, len(a)):
            key, j = a[i], i - 1
            while j >= 0 and a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            a[j + 1] = key
            rows.append(list(a))
    return rows


def _sort(d: Sort) -> Exercise:
    _unique(d.nums)
    rows = sort_passes(d.nums, d.algo)
    if d.after_pass > len(rows) or d.position > len(d.nums):
        raise ValueError("sort pass or position is out of range")
    if rows[d.after_pass - 1] == sorted(d.nums) and d.after_pass > 1 and rows[d.after_pass - 2] == sorted(d.nums):
        raise ValueError("the asked pass changes nothing; pick an earlier pass")
    return Exercise(f"After pass {d.after_pass}, which number is in position {d.position}?",
                    Fraction(rows[d.after_pass - 1][d.position - 1]),
                    parts=frozenset(f"cell:{i}" for i in range(len(d.nums))))


def _frac(p: str) -> Fraction:
    n, den = (int(x) for x in p.split("/"))
    if den == 0 or n > den:
        raise ValueError("a probability is a fraction between 0 and 1")
    return Fraction(n, den)


def _probtree(d: ProbTree) -> Exercise:
    if len(d.second) != len(d.first):
        raise ValueError("one second-stage group per first-stage branch")
    for group in [d.first, *d.second]:
        if sum(_frac(b.p) for b in group) != 1:
            raise ValueError("each branch group must add up to 1")
    i, j = d.path
    if i >= len(d.first) or j >= len(d.second[i]):
        raise ValueError("path is outside the tree")
    value = _frac(d.first[i].p) * _frac(d.second[i][j].p)
    return Exercise(f"What is the chance of {d.first[i].label} then {d.second[i][j].label}? Use a fraction.", value,
                    parts=frozenset({"first:0", "first:1", *(f"second:{a}.{b}" for a, g in enumerate(d.second)
                                                             for b in range(len(g)))}), round_places=3)


def _confusion(d: Confusion) -> Exercise:
    total = d.tp + d.fp + d.fn + d.tn
    den = {"precision": d.tp + d.fp, "recall": d.tp + d.fn, "accuracy": total}[d.metric]
    num = d.tp + d.tn if d.metric == "accuracy" else d.tp
    if den == 0:
        raise ValueError("metric has an empty denominator")
    return Exercise(f"What is the {d.metric}? Use a fraction or round to two places.", Fraction(num, den),
                    parts=frozenset({"tp", "fp", "fn", "tn"}), round_places=2)


def _timeline(d: Timeline) -> Exercise:
    _unique([e.label for e in d.events])
    _unique([e.year for e in d.events])
    labels = [e.label for e in d.events]
    years = [Fraction(e.year) for e in d.events]
    parts = frozenset(f"event:{i}" for i in range(len(labels)))
    if d.question == "gap":
        if len(d.pair) != 2 or max(d.pair) >= len(labels) or d.pair[0] == d.pair[1]:
            raise ValueError("gap needs two different events")
        a, b = d.pair
        return Exercise(f"How many years from {labels[a]} to {labels[b]}?",
                        abs(years[b] - years[a]), parts=parts)
    if d.pair:
        raise ValueError("pair is only for gap")
    pick = _winner(years, labels, lowest=d.question == "earliest")
    return Exercise(f"Which came {'first' if d.question == 'earliest' else 'last'}?", pick, tuple(labels), parts)


def _flow(d: Flow) -> Exercise:
    ends = [c.then for c in d.checks] + [d.otherwise]
    _unique(ends)
    ops = {">": lambda v, x: v > x, ">=": lambda v, x: v >= x, "<": lambda v, x: v < x, "<=": lambda v, x: v <= x}
    end = next((c.then for c in d.checks if ops[c.op](d.input_value, c.value)), d.otherwise)
    return Exercise(f"With {d.input_label} = {d.input_value}, where does the flow end?", end, tuple(ends),
                    frozenset({"input", *(f"check:{i}" for i in range(len(d.checks))), "otherwise"}))


def _loop(d: Loop) -> Exercise:
    if d.stop <= d.start:
        raise ValueError("the loop must run at least once")
    term = {"i": lambda i: i, "i*i": lambda i: i * i, "2*i": lambda i: 2 * i}[d.term]
    acc = d.acc
    for i in range(d.start, d.stop, d.step):
        if d.only == "all" or (i % 2 == 0) == (d.only == "even"):
            acc = acc + term(i) if d.op == "+" else acc * term(i)
    if abs(acc) > 10**9:
        raise ValueError("the loop result is too large to read")
    return Exercise("What is acc when the loop ends?", Fraction(acc), parts=frozenset({"line:1", "line:2", "line:3"}))


def _chart(d: Chart) -> Exercise:
    labels = [p.label for p in d.points]
    _unique(labels)
    parts = frozenset(f"bar:{i}" for i in range(len(labels)))
    if d.question == "average":
        return Exercise("What is the average? Use a fraction or round to two places.",
                        Fraction(sum(p.v for p in d.points), len(d.points)), parts=parts, round_places=2)
    rises = [Fraction(b.v - a.v) for a, b in zip(d.points, d.points[1:], strict=False)]
    return Exercise("Which step has the biggest rise?", _winner(rises, labels[1:]), tuple(labels[1:]), parts)


def _compound(d: Compound) -> Exercise:
    value = Fraction(d.principal) * Fraction(100 + d.rate_percent, 100) ** d.years
    return Exercise(f"What is it worth after {d.years} years? Round to two places.", value,
                    parts=frozenset(f"year:{i}" for i in range(d.years + 1)), round_places=2)


def _market(d: Market) -> Exercise:
    if d.demand_a <= d.supply_c:
        raise ValueError("the lines must cross at a positive price")
    price = Fraction(d.demand_a - d.supply_c, d.demand_b + d.supply_d)
    return Exercise("At what price do the lines cross? Use a fraction or round to two places.", price,
                    parts=frozenset({"demand", "supply", "cross"}), round_places=2)


def _explain_check(fn: Callable) -> Callable:
    def run(d):
        fn(d)
        return None
    return run


def _diagram(d: Diagram) -> None:
    ids = [n.id for n in d.nodes]
    _unique(ids)
    if any(e[0] not in ids or e[1] not in ids for e in d.edges):
        raise ValueError("diagram edges must use node ids")


def _grid(d: Grid) -> None:
    if any(len(r) != len(d.columns) for r in d.rows):
        raise ValueError("grid rows must match columns")


def _code(d: Code) -> None:
    if any(h > len(d.lines) for h in d.highlight):
        raise ValueError("highlight is past the last line")


# ── the registry ────────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Spec:
    name: str
    tier: Literal["checked", "explain"]
    model: type[ClosedModel]
    describe: str
    example: dict
    answer: Callable  # checked: data -> Exercise; explain: data -> None (raises on bad data)
    parts: str = ""   # how marks and focus tags name its parts
    families: tuple[str, ...] = ()
    built_backend: bool = False
    built_frontend: str = ""  # frontend kind that already renders it, if any


def _ex(component: str, **data) -> dict:
    return {"component": component, **data}


SPECS: tuple[Spec, ...] = (
    # built (board/components.py), answers by components.exercise
    Spec("tree", "checked", built.Tree, "binary search tree; asks where `insert` goes",
         _ex("tree", keys=[8, 3, 10, 1, 6], insert=7), built.exercise, "node:<key>", ("cs",), True, "tree"),
    Spec("funnel", "checked", built.Funnel, "conversion funnel, counts never rise; asks which step loses the largest share",
         _ex("funnel", stages=[{"label": "Visited", "count": 2000}, {"label": "Signed up", "count": 800},
                               {"label": "Paid", "count": 120}]), built.exercise, "stage:<i>", ("founder", "econ"),
         True, "funnel"),
    Spec("stack", "checked", built.Stack, "recursion call stack of factorial(n) or sum(n); asks the return value",
         _ex("stack", function="factorial", n=4), built.exercise, "frame:<i>", ("cs",), True, "stack"),
    Spec("table", "checked", built.Table,
         "rows of numbers; op at_least/greater_than counts rows whose first column passes threshold; "
         "reach_impact_effort picks the top score",
         _ex("table", columns=["credits"], rows=[{"label": "A", "values": [4]}, {"label": "B", "values": [2]}],
             op="at_least", threshold=3), built.exercise, "row:<i>", ("cs", "founder"), True, "table"),
    Spec("equation", "checked", built.Equation, "formula ltv_cac [price, margin%, months, cac] or precision [tp, fp]",
         _ex("equation", formula="precision", values=[40, 10]), built.exercise, "input:<i>", ("founder", "cs"),
         True, "equation"),
    Spec("schedule", "checked", built.Schedule, "CPU jobs; asks average wait under shortest job first",
         _ex("schedule", processes=[{"label": "P1", "arrive": 0, "burst": 5}, {"label": "P2", "arrive": 1, "burst": 2}]),
         built.exercise, "job:<i>", ("cs",), True, "schedule"),
    Spec("matrix", "checked", built.Matrix, "2x2 times 2x2; asks one cell of the product",
         _ex("matrix", a=[[2, 1], [0, 3]], b=[[1, 4], [5, 2]], row=0, column=1), built.exercise, "left|right",
         ("cs", "common", "me"), True, "matrix"),
    Spec("contrast", "checked", built.Contrast, "text and background colour; asks Pass or Fail for WCAG AA",
         _ex("contrast", foreground="#8a8a8a", background="#ffffff", size="body"), built.exercise, "swatch",
         ("design",), True, "contrast"),
    # new checked kinds (04b A.3), maths ported from the frontend's checked.ts / wide.ts
    Spec("graph", "checked", Graph, "undirected graph, neighbours in name order; asks which node BFS/DFS visits `visit`-th",
         _ex("graph", nodes=["A", "B", "C", "D"], edges=[["A", "B"], ["A", "C"], ["B", "D"]], start="A", order="bfs",
             visit=3), _graph, "node:<name>", ("cs", "common"), False, "graph"),
    Spec("sort", "checked", Sort, "bubble or insertion sort trace; asks the number at `position` after `after_pass`",
         _ex("sort", algo="bubble", nums=[5, 1, 4, 2], after_pass=1, position=3), _sort, "cell:<i>", ("cs", "common"),
         False, "sort"),
    Spec("probtree", "checked", ProbTree, "two-stage probability tree, p as 'a/b'; asks P(first[i] then second[i][j])",
         _ex("probtree", first=[{"label": "Rain", "p": "1/4"}, {"label": "Dry", "p": "3/4"}],
             second=[[{"label": "Late", "p": "1/2"}, {"label": "On time", "p": "1/2"}],
                     [{"label": "Late", "p": "1/5"}, {"label": "On time", "p": "4/5"}]], path=[0, 0]),
         _probtree, "first:<i>|second:<i>.<j>", ("common", "econ", "cs"), False, "probtree"),
    Spec("confusion", "checked", Confusion, "2x2 confusion matrix; asks precision, recall or accuracy",
         _ex("confusion", positive="spam", tp=40, fp=10, fn=5, tn=45, metric="recall"), _confusion, "tp|fp|fn|tn",
         ("cs", "econ"), False, "confusion"),
    Spec("timeline", "checked", Timeline, "dated events (year); asks earliest, latest, or the gap in years for `pair`",
         _ex("timeline", events=[{"label": "Plassey", "year": 1757}, {"label": "Buxar", "year": 1764},
                                 {"label": "Revolt", "year": 1857}], question="gap", pair=[0, 2]),
         _timeline, "event:<i>", ("upsc", "econ", "cs"), False, "timeline"),
    Spec("flow", "checked", Flow, "decision flowchart: first check that holds wins, else `otherwise`; asks where it ends",
         _ex("flow", input_label="weekly users", input_value=40,
             checks=[{"op": ">=", "value": 100, "then": "Build it"}, {"op": ">=", "value": 30, "then": "Fake it"}],
             otherwise="Wait"), _flow, "input|check:<i>|otherwise", ("founder", "cs", "design", "me"), False, "flow"),
    Spec("loop", "checked", Loop, "for i in range(start, stop, step): acc = acc op term (optionally even/odd i only); "
         "asks acc at the end", _ex("loop", acc=0, start=1, stop=5, step=1, op="+", term="i*i"), _loop,
         "line:1|line:2|line:3", ("cs", "common"), False, "code"),
    Spec("chart", "checked", Chart, "column chart; asks the biggest rise between neighbours or the average",
         _ex("chart", title="Weekly sign-ups", points=[{"label": "W1", "v": 20}, {"label": "W2", "v": 35},
                                                       {"label": "W3", "v": 41}], question="biggest_rise"),
         _chart, "bar:<i>", ("founder", "econ", "common"), False, "chart"),
    Spec("compound", "checked", Compound, "compound interest, yearly; asks the value after `years`",
         _ex("compound", principal=1000, rate_percent=10, years=2), _compound, "year:<i>", ("econ", "founder"),
         False, ""),
    Spec("market", "checked", Market, "linear demand Qd=a-bP and supply Qs=c+dP; asks the equilibrium price",
         _ex("market", demand_a=100, demand_b=2, supply_c=10, supply_d=1), _market, "demand|supply|cross",
         ("econ", "founder"), False, ""),
    # explain primitives (04b:69): never graded, any family
    Spec("diagram", "explain", Diagram, "boxes and arrows, auto layout; edges are [from_id, to_id, optional label]",
         _ex("diagram", nodes=[{"id": "client", "label": "Client"}, {"id": "server", "label": "Server"}],
             edges=[["client", "server", "request"]]), _explain_check(_diagram), "node:<id>", (), False, ""),
    Spec("compare", "explain", Compare, "two-column comparison, one row per contrast",
         _ex("compare", left="TCP", right="UDP", rows=[["ordered", "unordered"]]), _explain_check(lambda d: None),
         "row:<i>", (), False, ""),
    Spec("steps", "explain", Steps, "numbered steps of a process", _ex("steps", items=["Plan", "Build", "Test"]),
         _explain_check(lambda d: None), "step:<i>", (), False, ""),
    Spec("code", "explain", Code, "a short code block with highlighted lines (1-based)",
         _ex("code", language="python", lines=["x = 1", "print(x)"], highlight=[2]), _explain_check(_code),
         "line:<n>", (), False, "code"),
    Spec("plot", "explain", Plot, "x-y points joined by a line", _ex("plot", x_label="price", y_label="demand",
                                                                    points=[[1, 10], [2, 8], [3, 6]]),
         _explain_check(lambda d: None), "point:<i>", (), False, ""),
    Spec("grid", "explain", Grid, "a small table of words (not graded)",
         _ex("grid", columns=["Model", "Who manages"], rows=[["IaaS", "You: OS up"]]), _explain_check(_grid),
         "row:<i>", (), False, ""),
    # P1: the model composes designed blocks inside a fixed template (board/blocks.py); code lays them out
    Spec("compose", "explain", blocks.Compose,
         "designed blocks placed in a fixed template; code lays them out (see Blocks and Templates)",
         _ex("compose", template="chain", blocks=[
             {"type": "label", "id": "head", "text": "Request to response", "variant": "title"},
             {"type": "node", "id": "client", "label": "Browser", "variant": "start"},
             {"type": "node", "id": "server", "label": "Web server"},
             {"type": "node", "id": "db", "label": "Database", "variant": "end"},
             {"type": "edge", "id": "e1", "from": "client", "to": "server", "label": "request"},
             {"type": "edge", "id": "e2", "from": "server", "to": "db"}]),
         _explain_check(lambda d: None), "<block id>", (), False, ""),
)
LEGACY_EXPLAIN = ("diagram", "compare", "steps", "code", "plot", "grid")  # kept for code-built openers, not offered to the model

BY_NAME = {s.name: s for s in SPECS}
BY_MODEL = {s.model: s for s in SPECS}
GenComponent = Annotated[Union[tuple(s.model for s in SPECS)], Field(discriminator="component")]  # type: ignore[valid-type]  # noqa: UP007  (built at import; `|` needs literal types)
COMPONENT_ADAPTER = TypeAdapter(GenComponent)

_PART_EXPANDERS: dict[str, Callable] = {
    "diagram": lambda d: {f"node:{n.id}" for n in d.nodes},
    "compare": lambda d: {f"row:{i}" for i in range(len(d.rows))},
    "steps": lambda d: {f"step:{i}" for i in range(len(d.items))},
    "code": lambda d: {f"line:{i + 1}" for i in range(len(d.lines))},
    "plot": lambda d: {f"point:{i}" for i in range(len(d.points))},
    "grid": lambda d: {f"row:{i}" for i in range(len(d.rows))},
    "compose": blocks.parts,
}


def spec_of(data) -> Spec:
    return BY_MODEL[type(data)]


def explain_parts(data) -> frozenset[str]:
    return frozenset(_PART_EXPANDERS[spec_of(data).name](data))


def exercise(data) -> Exercise | None:
    """Checked kinds return the code-computed exercise; explain primitives validate and return None."""
    return spec_of(data).answer(data)


def _example_ok(spec: Spec) -> None:
    data = COMPONENT_ADAPTER.validate_python(spec.example)
    got = exercise(data)
    if (got is None) != (spec.tier == "explain"):
        raise AssertionError(f"{spec.name}: example tier mismatch")


def _schema_line(model: type[ClosedModel]) -> str:
    """A compact field list for the prompt: name:type, enums inline. Generated, so it can't drift."""
    schema = model.model_json_schema()
    defs = schema.get("$defs", {})

    def kind(prop: dict) -> str:
        if "$ref" in prop:
            sub = defs[prop["$ref"].split("/")[-1]]
            return "{" + ",".join(f"{k}:{kind(v)}" for k, v in sub["properties"].items()) + "}"
        if "const" in prop:
            return json.dumps(prop["const"])
        if "enum" in prop:
            return "|".join(json.dumps(v) for v in prop["enum"])
        if prop.get("type") == "array":
            lo, hi = prop.get("minItems"), prop.get("maxItems")
            return f"[{kind(prop.get('items', {}))}]{lo if lo is not None else 0}-{hi if hi is not None else 'n'}"
        if "anyOf" in prop:
            return "|".join(kind(p) for p in prop["anyOf"])
        t = prop.get("type", "any")
        if t == "integer" and ("minimum" in prop or "maximum" in prop):
            return f"int {prop.get('minimum', '')}..{prop.get('maximum', '')}"
        if t == "string" and "maxLength" in prop:
            return f"str<={prop['maxLength']}"
        return {"integer": "int", "string": "str"}.get(t, t)

    return ", ".join(f"{k}:{kind(v)}" for k, v in schema["properties"].items() if k != "component")


def prompt_catalogue(names: list[str]) -> str:
    """The catalogue block of the scene prompt, for the given component names only (04b:93 layer 1)."""
    out = []
    for name in names:
        s = BY_NAME[name]
        out.append(f"- {s.name} ({s.tier}): {s.describe}. fields: {_schema_line(s.model)}. parts: {s.parts}. "
                   f"e.g. {json.dumps(s.example, separators=(',', ':'))}")
    return "\n".join(out)


BLOCK_NOTES = {
    "node": "a box with a short label", "edge": "an arrow or line between two items",
    "label": "a title, caption or note; `near` puts it under a block", "badge": "a number chip under a block; value is digits and + - . , / % : only (unit in unit, words in a label)",
    "step": "a numbered step chip", "cell": "one table cell at row, col", "bar": "one column on an axis",
    "axis": "the axis line with its label (axis template)", "tick": "a dated mark on a timeline axis",
    "bracket": "groups 2-6 neighbouring blocks with a short note", "highlight": "a glow on one block",
    "callout": "a card with a short note", "code_line": "one line of code", "term": "one piece of an equation",
}
TEMPLATE_NOTES = {
    "chain": "2-6 nodes, steps or terms left to right in list order; edges only join neighbours",
    "tree": "2-10 nodes top down; edges parent to child; one root",
    "grid": "cells by row 0-5 and col 0-3; row 0 as `head` cells",
    "axis": "one axis plus 2-8 bars (a column chart) or 2-8 ticks (a timeline), never both",
    "compare": "two sides; every node, step, label and callout has side left|right; at most 5 items a side",
    "stack": "1-7 items top to bottom: steps, code lines, callouts, terms, nodes, labels",
}


def prompt_blocks() -> str:
    """The block and template catalogue of the scene prompt, generated from board/blocks.py."""
    rows = [f"- {m.model_fields['type'].annotation.__args__[0]}: {BLOCK_NOTES[m.model_fields['type'].annotation.__args__[0]]}."
            f" fields: {_schema_line(m)}" for m in blocks.Block.__origin__.__args__]
    tpl = [f"- {name}: {note}; blocks: {', '.join(sorted(blocks.TEMPLATE_BLOCKS[name]))}"
           for name, note in TEMPLATE_NOTES.items()]
    return "Blocks (only these; every block has a unique id):\n" + "\n".join(rows) + \
        "\nTemplates:\n" + "\n".join(tpl) + \
        "\nAt most 12 visible blocks (edges, highlights and brackets don't count). Code places everything: no sizes, colours or coordinates."


def catalog_version() -> str:
    blob = json.dumps([[s.name, s.tier, s.describe, s.model.model_json_schema(), s.example] for s in SPECS],
                      sort_keys=True) + prompt_blocks()
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


for _spec in SPECS:  # an example that doesn't validate is a bug in this file, caught at import
    _example_ok(_spec)
