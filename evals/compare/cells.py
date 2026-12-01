"""Load the comparison grid without loading a provider."""

from pathlib import Path
from typing import TypedDict

import yaml

EFFORTS = ("none", "low", "medium", "high")  # 'none' = no reasoning effort sent
CALL_TYPES = ("reply", "explain", "route", "hint", "side_question", "admin_digest")


class _CellRequired(TypedDict):
    model: str
    effort: str
    supported: bool


class Cell(_CellRequired, total=False):
    price_in: float
    price_out: float


def load_mapping(path: Path | str) -> dict:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a YAML mapping")
    return data


def parse_cells(config: dict) -> list[Cell]:
    entries = config.get("cells")
    if not isinstance(entries, list) or not entries:
        raise ValueError("cells must be a nonempty list")
    cells: list[Cell] = []
    seen: set[tuple[str, str]] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("each cell must be a mapping")
        model, effort, supported = (entry.get(key) for key in ("model", "effort", "supported"))
        if not isinstance(model, str) or not model.strip() or model != model.strip():
            raise ValueError("each cell needs a nonempty model ID with no surrounding whitespace")
        if type(supported) is not bool:
            raise ValueError(f"{model}: expected a boolean supported flag")
        if effort not in EFFORTS:
            raise ValueError(f"{model}: expected one of {', '.join(EFFORTS)} for effort")
        if (model, effort) in seen:
            raise ValueError(f"duplicate cell: {model}/{effort}")
        seen.add((model, effort))
        cell: Cell = {"model": model, "effort": effort, "supported": supported}
        for price_key in ("price_in", "price_out"):
            if price_key in entry and entry[price_key] is not None:
                price = entry[price_key]
                if isinstance(price, bool) or not isinstance(price, (int, float)) or price < 0:
                    raise ValueError(f"{model}: {price_key} must be a non-negative number")
                cell[price_key] = float(price)
        cells.append(cell)
    return cells


def load_cells(path: Path | str) -> list[Cell]:
    """Return the model, effort, and declared support for each configured cell."""
    return parse_cells(load_mapping(path))
