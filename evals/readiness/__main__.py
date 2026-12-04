"""Rebuild feature readiness from local Git objects."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from . import bank, crosswalk
from .features import OUTCOME_REQ, features


BASE = "origin/wbs/6.4-unified-backend"
PRD = "a7d4b3105257be28b3f57303c97d48f2fe3a49f5"
MVP = "0edc280a270ae17ee212af3851042bac9148a623"
STOCK = "frontend/src/scenes/stock.ts"
STOCK_SEARCH = "git ls-tree -r <base> -- frontend prototype; search for stock, scene and lesson registries"


def stock(ref, paths):
    if STOCK not in paths:
        return None
    text = bank.source_file(ref, STOCK)
    registry = re.search(r"^export const STOCK: Scene\[\] = \[\n(.*?)^\]", text, re.M | re.S)
    if registry is None:
        return None
    cards = re.findall(r"^\s+card: '([a-zA-Z0-9_-]+)',", registry[1], re.M)
    entries = re.findall(r"^\s+s\(\{", registry[1], re.M)
    if len(entries) != len(cards) or len(set(cards)) != len(cards):
        return None
    return set(cards)


def scene_inventory(base, base_paths, stock_base, mvp, stock_mvp):
    candidates = sorted(p for p in base_paths if (
        p.startswith(("prototype/api/", "prototype/web/", "frontend/"))
        and re.search(r"(?:/|_)(?:stock|scenes?|lessons?)(?:/|\.|_)", p)
    ))
    return {
        "base": {"revision": base, "count": len(stock_base) if stock_base is not None else None,
                 "search": STOCK_SEARCH, "candidate_paths": candidates,
                 "gaps": [crosswalk.gap("scene", "T170", search=STOCK_SEARCH)] if stock_base is None else []},
        "prd": {"count": 10, "evidence": "docs/prd_v2/05-requirements.md:87"},
        "t073": {"count": 10, "evidence": "ops/tasks/T073-code-drawn-lessons-grading-and-stock-fallback.md:22"},
        "mvp": {"revision": mvp, "count": len(stock_mvp) if stock_mvp is not None else None,
                "evidence": STOCK + ":10", "gaps": [
                    crosswalk.gap("scene", "T170", search=f"git show <mvp>:{STOCK}"),
                ] if stock_mvp is None else []},
        "decision": "Open (T170)",
    }


def build(release_ref, base_ref=BASE, mvp_ref=MVP):
    release, base = bank.commit(release_ref), bank.commit(base_ref)
    mvp = bank.commit(mvp_ref)
    release_data = bank.load(release)
    base_paths = bank.tree(base)
    base_scenes = stock(base, base_paths)
    mvp_scenes = stock(mvp, bank.tree(mvp))
    scenes = scene_inventory(base, base_paths, base_scenes, mvp, mvp_scenes)
    cards, routes, coverage = crosswalk.build(release_data, base_scenes)
    for row in cards:
        if "card" not in row:
            continue
        cid = row["card"]
        alias = release_data["frontend_aliases"].get(cid, cid)
        row["mvp_reference_scenes"] = sorted({cid, alias} & mvp_scenes) if mvp_scenes is not None else None
    return {
        "schema_version": 1,
        "inputs": {"release": release, "bank_version": release_data["version"],
                   "bank_sha": release_data["bank_sha"], "base": base, "prd": PRD},
        "bank": {"tiers": release_data["tiers"], "serveable": release_data["eligible"],
                 "mock_forms_seed_0": release_data["mocks"]},
        "stock_scenes": scenes,
        "features": features(release_data, base_paths, scenes["base"]["count"], cards, coverage),
        "goal_unit_supply": coverage,
        "crosswalk": cards,
        "release_routes": routes,
        "outcome_requirement": OUTCOME_REQ,
    }


def markdown(report):
    def show(count):
        return "unknown" if count is None else str(count)

    inputs = report["inputs"]
    scene = report["stock_scenes"]
    lines = [
        "# Feature readiness", "",
        f"{inputs['bank_version']} (`{inputs['release'][:8]}`) and base `{inputs['base'][:8]}`.",
        f"Stock scenes by source — base {show(scene['base']['count'])}, PRD {scene['prd']['count']}, "
        f"T073 {scene['t073']['count']}, committed /mvp {show(scene['mvp']['count'])}. Decision open (T170).",
        "",
    ]
    for feature in report["features"]:
        lines.extend([
            f"## {feature['feature']} — {feature['verdict']}", "", feature["ai_part"], "",
            "| Asset | Count / need | Quality | Requirement | Open tickets |",
            "| --- | --- | --- | --- | --- |",
        ])
        for a in feature["assets"]:
            tickets = ", ".join(g["ticket"] for g in a["gaps"]) or "—"
            lines.append(f"| {a['asset']} | {show(a['count'])} / {a['need']} | {a['quality']} | {a['requirement']} | {tickets} |")
        lines.append("")
        for o in feature["outcomes"]:
            receipt = f"{o['result']}/{o['n']}" if o["status"] == "measured" else f"no outcome yet ({o['ticket']})"
            lines.append(f"- {o['metric']} — {receipt}")
        lines.append("")
    totals = Counter((g["status"], g["asset"], g["ticket"])
                     for r in report["crosswalk"] for g in r["gaps"])
    lines.extend([
        "## Card crosswalk gaps", "",
        "| Status | Asset | Rows | Ticket |", "| --- | --- | --- | --- |",
    ])
    lines.extend(f"| {status} | {asset} | {n} | {ticket} |"
                 for (status, asset, ticket), n in sorted(totals.items()))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", required=True, help="local Git ref of the bank release")
    parser.add_argument("--out", type=Path, required=True, help="write JSON report")
    parser.add_argument("--md", type=Path, help="write Markdown summary")
    parser.add_argument("--base", default=BASE, help="local backend baseline ref")
    parser.add_argument("--mvp", default=MVP, help="local ref of the /mvp stock registry")
    args = parser.parse_args()
    if args.md and args.md.resolve() == args.out.resolve():
        parser.error("--out and --md must be separate files")
    result = build(args.release, args.base, args.mvp)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.md:
        args.md.write_text(markdown(result), encoding="utf-8")


if __name__ == "__main__":
    main()
