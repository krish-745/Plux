"""Write the machine-readable and human-readable comparison reports."""

import json
from pathlib import Path

from .run import ARMS


def write_reports(report: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    budget = report["cell_budget"]
    judge = report["judge"]
    lines = [
        "# Scripted comparison grid",
        "",
        f"Run status **{report['status']}**. Simulated spend ${report['total_cost_usd']:g} "
        f"of ${report['run_cap_usd']:g}.",
        f"Each cell allows {budget['max_tokens']} tokens and ${budget['max_cost_usd']:g} across both model arms.",
        "The provider returns synthetic fixture responses for all model IDs and effort levels.",
        "Latency measures local execution. Token counts use whitespace-delimited words.",
        f"Judge **{judge['status']}** ({judge['reason']}).",
    ]
    if stop := report["stop"]:
        lines.append(f"Cap crossed at {stop['model']}/{stop['effort']}, {stop['call_type']}, {stop['arm']} "
                     f"({', '.join(stop['breached'])}).")
    lines.extend([
        "",
        "Quality is 1 when all deterministic checks pass and 0 otherwise. Lift is guided quality minus baseline quality.",
        "Each arm shows quality / latency in ms / total tokens / simulated USD.",
        "",
        "| Model | Effort | Call type | Status | Guided | Plain prompt | No model | Lift vs plain | Lift vs no model |",
        "|---|---|---|---|---:|---:|---:|---:|---:|",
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
        lines.append("| " + " | ".join(values) + " |")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
