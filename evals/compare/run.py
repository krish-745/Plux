"""Run the paired comparison against a provider that is scripted locally."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from time import perf_counter

from .budget import Limits
from .cells import CALL_TYPES, Cell
from .fixtures import CASES
from .verifiers import verify

PLAIN_PROMPT = "Respond to the request."
ARMS = ("guided", "plain_prompt", "no_model")


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    cost: Decimal


class ScriptedProvider:
    """Local fixture responses with word-count tokens and optional simulated costs."""

    def __init__(self, cost_per_call: Decimal = Decimal(0)) -> None:
        self.cost_per_call = cost_per_call

    def complete(self, *, model: str, effort: str, call_type: str, system: str, user: str) -> Completion:
        case = CASES[call_type]
        text = case.plain if system == PLAIN_PROMPT else case.guided
        return Completion(text, len(system.split()) + len(user.split()), len(text.split()), self.cost_per_call)


def _judge_status(labels: Path | str | list[dict] | None, judge: Callable[[str, str], float] | None) -> dict:
    try:
        from evals.judge.gate import judge_status
    except ImportError:
        return {"status": "UNAVAILABLE", "kappa": None, "n": 0, "reason": "judge calibration helper is unavailable"}
    gate = judge_status([] if labels is None else labels, min_kappa=0.6, min_n=50)
    available = gate.available and judge is not None
    return {"status": "AVAILABLE" if available else "UNAVAILABLE", "kappa": gate.kappa, "n": gate.n,
            "reason": "no judge scorer supplied" if gate.available and judge is None else gate.reason}


def run_grid(cells: list[Cell], limits: Limits, provider: ScriptedProvider, *,
             call_types: Sequence[str] | None = None,
             labels: Path | str | list[dict] | None = None,
             judge: Callable[[str, str], float] | None = None) -> dict:
    """Judge callbacks, when supplied, must be offline. A failed hard check precludes a judge score."""
    active_call_types = tuple(CALL_TYPES if call_types is None else call_types)
    calibration = _judge_status(labels, judge)
    total_cost = Decimal(0)
    rows: list[dict] = []
    run_stop = None
    cell_stops: list[dict] = []
    for cell in cells:
        cell_cost = Decimal(0)
        cell_tokens = 0
        cell_stop = None
        for call_type in active_call_types:
            row = dict(cell, call_type=call_type, status="OK", arms={}, lift=None)
            rows.append(row)
            if not cell["supported"]:
                row["status"] = "UNSUPPORTED"
                continue
            if run_stop is not None or cell_stop is not None:
                row["status"] = "NOT_RUN"
                continue

            case = CASES[call_type]
            for arm in ARMS:
                started = perf_counter()
                if arm == "no_model":
                    result = Completion(case.no_model, 0, 0, Decimal(0))
                else:
                    system = case.guided_prompt if arm == "guided" else PLAIN_PROMPT
                    result = provider.complete(model=cell["model"], effort=cell["effort"], call_type=call_type,
                                               system=system, user=case.user)
                latency = (perf_counter() - started) * 1000
                tokens = result.input_tokens + result.output_tokens
                cell_tokens += tokens
                cell_cost += result.cost
                total_cost += result.cost
                checks = verify(call_type, result.text)
                quality = int(all(checks.values()))
                metrics = {"quality": quality, "checks": checks, "judge_score": None, "latency_ms": latency,
                           "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
                           "total_tokens": tokens, "cost_usd": float(result.cost)}
                row["arms"][arm] = metrics

                run_breached = ["run_cap_usd"] if total_cost > limits.run_cap else []
                cell_breached = [name for name, amount, limit in (
                    ("cell_max_cost_usd", cell_cost, limits.cell_cost),
                    ("cell_max_tokens", cell_tokens, limits.cell_tokens),
                ) if amount > limit]
                breached = run_breached + cell_breached
                if breached:
                    event = {"model": cell["model"], "effort": cell["effort"], "call_type": call_type, "arm": arm,
                             "breached": breached, "cell_cost_usd": float(cell_cost), "cell_tokens": cell_tokens}
                    row["status"] = "STOPPED_CAP"
                    if run_breached:
                        run_stop = event
                    else:
                        cell_stop = event
                        cell_stops.append(event)
                    break
                if quality and calibration["status"] == "AVAILABLE" and judge is not None:
                    metrics["judge_score"] = judge(call_type, result.text)

            if row["status"] == "OK":
                arms = row["arms"]
                guided = arms["guided"]["quality"]
                row["lift"] = {f"vs_{arm}": guided - arms[arm]["quality"] for arm in ARMS[1:]}

    stop = run_stop or (cell_stops[0] if cell_stops else None)
    return {"mode": "fake", "status": "STOPPED_CAP" if stop else "COMPLETE", "judge": calibration,
            "cell_budget": {"max_tokens": limits.cell_tokens, "max_cost_usd": float(limits.cell_cost)},
            "run_cap_usd": float(limits.run_cap), "total_cost_usd": float(total_cost), "stop": stop,
            "cell_stops": cell_stops, "rows": rows}
