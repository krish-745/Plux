"""Generate or check the seven T197 case files and review exports without a DB."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from evals.plux.graph import graph_receipt, load
from evals.plux.graph_cases import check_claims, check_why, claims, claims_hard, why
from evals.plux.privacy_cases import check_guard, check_memory, guard, memory
from evals.plux.review import approved_count, blind_salt, review_csv
from evals.plux.spec import CASE_COUNTS, ROOT, Case, encode, read_cases, sha256, validate_schema
from evals.plux.tool_cases import check_tools, tool_cases
from evals.plux.turn_cases import check_paths, check_side, paths, side


def check(suite: str, rows: list[Case]) -> None:
    validate_schema(suite, rows)
    if suite == "claims":
        check_claims(load(), rows)
    elif suite == "claims_hard":
        if rows != claims_hard(load()):
            raise ValueError("claims_hard: pending set disagrees with the graph")
    elif suite == "why":
        check_why(load(), rows)
    else:
        {"tools": check_tools, "paths": check_paths, "side": check_side,
         "guard": check_guard, "memory": check_memory}[suite](rows)


def generate(root: Path) -> dict[str, str]:
    blind_salt(create=True)
    builders = {"claims": lambda: claims(load()), "why": lambda: why(load()), "tools": tool_cases,
                "paths": paths, "side": side, "guard": guard, "memory": memory,
                "claims_hard": lambda: claims_hard(load())}
    products = {}
    for suite, builder in builders.items():
        rows = builder()
        check(suite, rows)
        data = "".join(encode(row) + "\n" for row in rows).encode()
        review = root / "review" / f"{suite}.csv"
        draft = review_csv(suite, rows)
        previous = review.read_text(encoding="utf-8") if review.exists() else None
        if previous != draft and (review.with_suffix(".approvals.json").exists()
                                  or any(row.get("label") or row.get("reviewer")
                                         for row in csv.DictReader((previous or "").splitlines()))):
            raise ValueError(f"{review}: regeneration would overwrite human review; generate into a new directory")
        products[suite] = (data, draft)
    (root / "cases").mkdir(parents=True, exist_ok=True)
    (root / "review").mkdir(parents=True, exist_ok=True)
    for suite, (data, draft) in products.items():
        (root / "cases" / f"{suite}.jsonl").write_bytes(data)
        (root / "review" / f"{suite}.csv").write_bytes(draft.encode())
    return {suite: sha256(data) for suite, (data, _) in products.items()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT, help="output or checked directory")
    parser.add_argument("--check", action="store_true", help="validate an existing fixture tree without editing it")
    args = parser.parse_args()
    if args.check:
        hashes = {}
        for suite in CASE_COUNTS:
            rows, hashes[suite] = read_cases(args.out, suite)
            check(suite, rows)
            print(f"{suite} review {approved_count(args.out, suite, rows)}/{len(rows)}")
    else:
        hashes = generate(args.out)
    for suite, fingerprint in hashes.items():
        print(f"{suite} {CASE_COUNTS[suite]} {fingerprint}")
    print(f"graph {encode(graph_receipt(load()))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
