"""Read equal cell limits and require explicit authorization for live mode."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Never

from .cells import Cell, load_mapping, parse_cells


def usd(value: object, field: str) -> Decimal:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{field} must be a positive USD amount") from exc
    if not amount.is_finite() or amount <= 0:
        raise ValueError(f"{field} must be a positive USD amount")
    return amount


@dataclass(frozen=True)
class Limits:
    cell_tokens: int
    cell_cost: Decimal
    run_cap: Decimal

    @classmethod
    def from_config(cls, config: dict) -> "Limits":
        cell_budget = config.get("cell_budget")
        if not isinstance(cell_budget, dict):
            raise ValueError("cell_budget must be a mapping")
        tokens = cell_budget.get("max_tokens")
        if type(tokens) is not int or tokens <= 0:
            raise ValueError("cell_budget.max_tokens must be a positive integer")
        return cls(tokens, usd(cell_budget.get("max_cost_usd"), "cell_budget.max_cost_usd"),
                   usd(config.get("run_cap_usd"), "run_cap_usd"))


def require_approval(path: Path, cells: list[Cell], limits: Limits) -> None:
    try:
        approval = load_mapping(path)
    except FileNotFoundError as exc:
        raise ValueError(f"missing {path.name}; tech lead approval is required") from exc
    if approval.get("approver_role") != "tech lead":
        raise ValueError("approver_role must be 'tech lead'")
    if limits.run_cap > usd(approval.get("per_run_cap_usd"), "per_run_cap_usd"):
        raise ValueError("configured run_cap_usd exceeds the approved per_run_cap_usd")

    # Approvals list exact pairs so permission cannot expand across models or efforts.
    entries = approval.get("approved_cells")
    if not isinstance(entries, list) or any(not isinstance(entry, dict) for entry in entries):
        raise ValueError("approved_cells must list exact model and effort pairs")
    approved = parse_cells({"cells": [dict(entry, supported=True) for entry in entries]})
    allowed = {(cell["model"], cell["effort"]) for cell in approved}
    missing = [f"{cell['model']}/{cell['effort']}" for cell in cells
               if cell["supported"] and (cell["model"], cell["effort"]) not in allowed]
    if missing:
        raise ValueError(f"missing model/effort approval for {', '.join(missing)}")


def live_provider() -> Never:
    """Deliberate live-mode stub. This package never invokes a live model."""
    raise NotImplementedError("live provider wiring waits for the approved agent")
