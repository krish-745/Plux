"""Checked Board components. The public draw data contains inputs only."""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class ClosedModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


Label = Annotated[str, StringConstraints(min_length=1, max_length=48)]
Number = Annotated[int, Field(ge=-10_000, le=10_000)]
Positive = Annotated[int, Field(ge=1, le=10_000)]
Pair = Annotated[list[Number], Field(min_length=2, max_length=2)]
Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


class Tree(ClosedModel):
    component: Literal["tree"]
    keys: list[Number] = Field(min_length=1, max_length=10)
    insert: Number


class Stage(ClosedModel):
    label: Label
    count: Positive


class Funnel(ClosedModel):
    component: Literal["funnel"]
    stages: list[Stage] = Field(min_length=3, max_length=8)


class Stack(ClosedModel):
    component: Literal["stack"]
    function: Literal["factorial", "sum"]
    n: Annotated[int, Field(ge=2, le=10)]


class TableRow(ClosedModel):
    label: Label
    values: list[Number] = Field(min_length=1, max_length=4)


class Table(ClosedModel):
    component: Literal["table"]
    columns: list[Label] = Field(min_length=1, max_length=4)
    rows: list[TableRow] = Field(min_length=2, max_length=8)
    op: Literal["at_least", "greater_than", "reach_impact_effort"]
    threshold: Number = 0


class Equation(ClosedModel):
    component: Literal["equation"]
    formula: Literal["ltv_cac", "precision"]
    values: list[Number] = Field(min_length=2, max_length=4)


class Process(ClosedModel):
    label: Label
    arrive: Annotated[int, Field(ge=0, le=100)]
    burst: Annotated[int, Field(ge=1, le=100)]


class Schedule(ClosedModel):
    component: Literal["schedule"]
    processes: list[Process] = Field(min_length=2, max_length=8)


class Matrix(ClosedModel):
    component: Literal["matrix"]
    a: list[Pair] = Field(min_length=2, max_length=2)
    b: list[Pair] = Field(min_length=2, max_length=2)
    row: Literal[0, 1]
    column: Literal[0, 1]


class Contrast(ClosedModel):
    component: Literal["contrast"]
    foreground: Color
    background: Color
    size: Literal["body", "large"]


Component = Annotated[
    Tree | Funnel | Stack | Table | Equation | Schedule | Matrix | Contrast,
    Field(discriminator="component"),
]


@dataclass(frozen=True)
class Exercise:
    prompt: str
    value: Fraction | str
    choices: tuple[str, ...] = ()
    parts: frozenset[str] = frozenset()
    round_places: int | None = None


def _unique(values: list) -> None:
    if len(set(values)) != len(values):
        raise ValueError("component labels or keys must be unique")


def _winner(scores: list[Fraction], labels: list[str], *, lowest: bool = False) -> str:
    best = min(scores) if lowest else max(scores)
    if scores.count(best) != 1:
        raise ValueError("graded comparison has a tie")
    return labels[scores.index(best)]


def _tree(data: Tree) -> Exercise:
    _unique([*data.keys, data.insert])
    links: dict[tuple[int, str], int] = {}

    def location(value: int) -> tuple[int, str]:
        node = data.keys[0]
        while True:
            edge = (node, "left" if value < node else "right")
            if edge not in links:
                return edge
            node = links[edge]

    for key in data.keys[1:]:
        links[location(key)] = key
    parent, side = location(data.insert)
    choices = tuple(f"{direction} of {key}" for key in data.keys for direction in ("left", "right")
                    if (key, direction) not in links)
    return Exercise(f"Where does {data.insert} go?", f"{side} of {parent}", choices,
                    frozenset(f"node:{key}" for key in data.keys))


def _table(data: Table) -> Exercise:
    labels = [row.label for row in data.rows]
    _unique(labels)
    _unique(data.columns)
    if any(len(row.values) != len(data.columns) for row in data.rows):
        raise ValueError("table rows must match columns")
    parts = frozenset(f"row:{i}" for i in range(len(labels)))
    if data.op == "reach_impact_effort":
        if len(data.columns) != 3 or any(min(row.values) < 1 for row in data.rows):
            raise ValueError("prioritisation needs positive reach, impact and effort")
        winner = _winner([Fraction(a * b, c) for a, b, c in (row.values for row in data.rows)], labels)
        return Exercise("Which idea scores highest?", winner, tuple(labels), parts)
    column = data.columns[0]
    if data.op == "at_least":
        count = sum(row.values[0] >= data.threshold for row in data.rows)
        return Exercise(f"How many rows have {column} at least {data.threshold}?", Fraction(count), parts=parts)
    count = sum(row.values[0] > data.threshold for row in data.rows)
    return Exercise(f"How many rows have {column} greater than {data.threshold}?", Fraction(count), parts=parts)


def _schedule(data: Schedule) -> Exercise:
    _unique([p.label for p in data.processes])
    remaining = list(data.processes)
    now = wait = 0
    while remaining:
        now = max(now, min(p.arrive for p in remaining))
        job = min((p for p in remaining if p.arrive <= now), key=lambda p: (p.burst, p.arrive, p.label))
        wait += now - job.arrive
        now += job.burst
        remaining.remove(job)
    return Exercise("What is the average wait under shortest job first? Use a fraction or round to three places.",
                    Fraction(wait, len(data.processes)),
                    parts=frozenset(f"job:{i}" for i in range(len(data.processes))), round_places=3)


def _luminance(color: str) -> float:
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def exercise(data: Component) -> Exercise:
    if isinstance(data, Tree):
        return _tree(data)
    if isinstance(data, Funnel):
        labels = [stage.label for stage in data.stages]
        _unique(labels)
        counts = [stage.count for stage in data.stages]
        rates = [Fraction(b, a) for a, b in zip(counts, counts[1:])]
        if max(rates) > 1:
            raise ValueError("funnel counts cannot increase")
        return Exercise("Which step loses the largest share?", _winner(rates, labels[1:], lowest=True),
                        tuple(labels[1:]), frozenset(f"stage:{i}" for i in range(len(labels))))
    if isinstance(data, Stack):
        result = math.factorial(data.n) if data.function == "factorial" else sum(range(1, data.n + 1))
        return Exercise(f"What does {data.function}({data.n}) return?", Fraction(result),
                        parts=frozenset(f"frame:{i}" for i in range(data.n)))
    if isinstance(data, Table):
        return _table(data)
    if isinstance(data, Equation):
        values = data.values
        if data.formula == "precision" and len(values) == 2 and min(values) >= 0 and sum(values) > 0:
            return Exercise("What is the precision?", Fraction(values[0], sum(values)),
                            parts=frozenset({"input:0", "input:1"}))
        if data.formula == "ltv_cac" and len(values) == 4 and min(values) > 0 and values[1] <= 100:
            price, margin_percent, months, cac = values
            return Exercise("What is the ratio of lifetime value to acquisition cost?",
                            Fraction(price * margin_percent * months, 100 * cac),
                            parts=frozenset(f"input:{i}" for i in range(4)))
        raise ValueError("invalid formula inputs")
    if isinstance(data, Schedule):
        return _schedule(data)
    if isinstance(data, Matrix):
        value = sum(data.a[data.row][i] * data.b[i][data.column] for i in range(2))
        return Exercise(f"What goes in row {data.row + 1}, column {data.column + 1}?",
                        Fraction(value), parts=frozenset({"left", "right"}))
    low, high = sorted((_luminance(data.foreground), _luminance(data.background)))
    passes = (high + 0.05) / (low + 0.05) >= (3 if data.size == "large" else 4.5)
    return Exercise("Does this text meet WCAG AA contrast?", "Pass" if passes else "Fail",
                    ("Pass", "Fail"), frozenset({"swatch"}))
