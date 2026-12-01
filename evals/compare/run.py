"""Run the paired comparison against a provider that is scripted locally."""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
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


def _judge_status(labels: list[dict], judge: Callable[[str, str], float] | None) -> dict:
    try:
        from evals.judge.gate import judge_status
    except ImportError:
        return {"status": "UNAVAILABLE", "reason": "judge calibration helper is unavailable"}
    gate = judge_status(labels, min_kappa=0.6, min_n=50)
    available = gate.available and judge is not None
    return {"status": "AVAILABLE" if available else "UNAVAILABLE", "kappa": gate.kappa, "n": gate.n,
            "reason": "no judge scorer supplied" if gate.available and judge is None else gate.reason}


def run_grid(cells: list[Cell], limits: Limits, provider: ScriptedProvider, *,
             labels: list[dict] | None = None, judge: Callable[[str, str], float] | None = None) -> dict:
    """Judge callbacks, when supplied, must be offline. A failed hard check precludes a judge score."""
    calibration = _judge_status(labels or [], judge)
    total_cost = Decimal(0)
    rows: list[dict] = []
    stop = None
    for cell in cells:
        cell_cost = Decimal(0)
        cell_tokens = 0
        for call_type in CALL_TYPES:
            row = dict(cell, call_type=call_type, status="OK", arms={}, lift=None)
            rows.append(row)
            if not cell["supported"]:
                row["status"] = "UNSUPPORTED"
                continue
            if stop is not None:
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

                breached = [name for name, amount, limit in (
                    ("run_cap_usd", total_cost, limits.run_cap),
                    ("cell_max_cost_usd", cell_cost, limits.cell_cost),
                    ("cell_max_tokens", cell_tokens, limits.cell_tokens),
                ) if amount > limit]
                if breached:
                    stop = {"model": cell["model"], "effort": cell["effort"], "call_type": call_type, "arm": arm,
                            "breached": breached, "cell_cost_usd": float(cell_cost), "cell_tokens": cell_tokens}
                    row["status"] = "STOPPED_CAP"
                    break
                if quality and calibration["status"] == "AVAILABLE" and judge is not None:
                    metrics["judge_score"] = judge(call_type, result.text)

            if row["status"] == "OK":
                arms = row["arms"]
                guided = arms["guided"]["quality"]
                row["lift"] = {f"vs_{arm}": guided - arms[arm]["quality"] for arm in ARMS[1:]}

    return {"mode": "fake", "status": "STOPPED_CAP" if stop else "COMPLETE", "judge": calibration,
            "cell_budget": {"max_tokens": limits.cell_tokens, "max_cost_usd": float(limits.cell_cost)},
            "run_cap_usd": float(limits.run_cap), "total_cost_usd": float(total_cost), "stop": stop, "rows": rows}
