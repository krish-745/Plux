"""Graph variants: each module defines DESCRIPTION, PARAMS (defaults) and apply(graph, rng, **params).

apply() takes a deep copy of the base graph and returns the changed graph.
It must use only `rng` for randomness, so the same seed gives the same graph.
Add a variant by dropping a module in this folder; build.py finds it by name.
"""

import importlib
import pkgutil


def names() -> list[str]:
    return sorted(m.name for m in pkgutil.iter_modules(__path__) if not m.name.startswith("_"))


def get(name: str):
    if name not in names():
        raise SystemExit(f"unknown variant '{name}'; have: {', '.join(names())}")
    return importlib.import_module(f"{__name__}.{name}")
