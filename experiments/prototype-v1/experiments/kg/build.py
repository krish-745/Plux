"""Build one graph variant from base/ into out/<program>/<variant>/.

    python -m experiments.kg.build <variant> [--program cse] [--seed 0] [--set rate=0.5]
    python -m experiments.kg.build --list

Writes graph.json and manifest.json (base commit, variant, params, seed, counts,
and any validation errors the variant added on top of the base's own).
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import sys

from experiments.kg import kglib, variants


def build(name: str, program: str = "cse", seed: int = 0, params: dict | None = None) -> tuple[dict, dict]:
    mod = variants.get(name)
    unknown = set(params or {}) - set(mod.PARAMS)
    if unknown:
        raise SystemExit(f"{name}: unknown params {sorted(unknown)}; has {sorted(mod.PARAMS)}")
    p = {**mod.PARAMS, **(params or {})}
    base = kglib.load(program)
    graph = mod.apply(copy.deepcopy(base), random.Random(seed), **p)
    base_errors = set(kglib.validate(base))
    added = sorted(set(kglib.validate(graph)) - base_errors)
    manifest = {
        "variant": name,
        "description": mod.DESCRIPTION,
        "params": p,
        "seed": seed,
        "program": program,
        "base": kglib.base_source(),
        "base_errors": len(base_errors),
        "added_errors": added,
        "summary": kglib.summary(graph),
    }
    return graph, manifest


def _value(v: str):
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("variant", nargs="?")
    ap.add_argument("--program", default="cse", choices=kglib.PROGRAMS)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.list or not a.variant:
        for n in variants.names():
            m = variants.get(n)
            print(f"{n:14} {m.DESCRIPTION}  {m.PARAMS or ''}")
        return 0
    params = dict(kv.split("=", 1) for kv in a.set)
    graph, manifest = build(a.variant, a.program, a.seed, {k: _value(v) for k, v in params.items()})
    tag = a.variant + "".join(f"-{k}{v}" for k, v in sorted(params.items())) + f"-s{a.seed}"
    out = kglib.OUT / a.program / tag
    kglib.save(graph, out / "graph.json")
    kglib.save(manifest, out / "manifest.json")
    print(f"{out.relative_to(kglib.HERE.parent.parent)}: {manifest['summary']}")
    if manifest["added_errors"]:
        added = manifest["added_errors"]
        print(f"{len(added)} new validation errors, first: {added[0]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
