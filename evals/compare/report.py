"""Write the machine-readable and human-readable comparison reports."""

import json
from pathlib import Path

from .run import ARMS


def _judge_meta(judge: dict) -> str:
    kappa = judge.get("kappa")
    kappa_str = "n/a" if kappa is None else f"{kappa:.3f}"
    return f"kappa {kappa_str}, n {judge.get('n', 0)}"


def write_reports(report: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    budget = report["cell_budget"]
    judge = report["judge"]
    judge_meta = _judge_meta(judge)
    judge_line = (
        f"Judge **AVAILABLE** ({judge_meta}; {judge['reason']})."
        if judge["status"] == "AVAILABLE"
        else f"Judge **UNAVAILABLE ({judge_meta})** ({judge['reason']})."
    )
    lines = [
        "# Scripted comparison grid",
        "",
        f"Run status **{report['status']}**. Simulated spend ${report['total_cost_usd']:g} "
        f"of ${report['run_cap_usd']:g}.",
        f"Each cell allows {budget['max_tokens']} tokens and ${budget['max_cost_usd']:g} across both model arms.",
        "The provider returns synthetic fixture responses for all model IDs and effort levels.",
        "Latency measures local execution. Token counts use whitespace-delimited words.",
        judge_line,
    ]
    if stop := report["stop"]:
        lines.append(f"Cap crossed at {stop['model']}/{stop['effort']}, {stop['call_type']}, {stop['arm']} "
                     f"({', '.join(stop['breached'])}).")
    lines.extend([
        "",
        "Quality is 1 when all deterministic checks pass and 0 otherwise. Lift is guided quality minus baseline quality.",
        "Each arm shows quality / latency in ms / total tokens / simulated USD.",
        "",
        "| Model | Effort | Call type | Status | Guided | Plain prompt | No model | Lift vs plain | Lift vs no model | Judge |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---|",
    ])
    for row in report["rows"]:
        model = row["model"].replace("|", "\\|").replace("\n", " ")
        values = [model, row["effort"], row["call_type"], row["status"]]
        for arm in ARMS:
            if metrics := row["arms"].get(arm):
                values.append(f"{metrics['quality']} / {metrics['latency_ms']:.3f} / "
                              f"{metrics['total_tokens']} / {metrics['cost_usd']:g}")
            else:
                values.append("-")
        lift = row["lift"]
        values.extend(str(lift[f"vs_{arm}"]) if lift is not None else "-" for arm in ARMS[1:])
        if row["status"] != "OK":
            judge_cell = "-"
        elif judge["status"] != "AVAILABLE":
            judge_cell = f"UNAVAILABLE ({judge_meta})"
        else:
            scored = [
                f"{arm}={metrics['judge_score']:g}"
                for arm in ARMS
                if (metrics := row["arms"].get(arm)) and metrics.get("judge_score") is not None
            ]
            judge_cell = f"{', '.join(scored)} ({judge_meta})" if scored else "-"
        values.append(judge_cell)
        lines.append("| " + " | ".join(values) + " |")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
