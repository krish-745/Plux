"""Rebuild feature readiness from local Git objects."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from . import bank, crosswalk, external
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


def build(release_ref, base_ref=BASE, mvp_ref=MVP, *, coverage_inputs=None):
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
    report = {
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
    if coverage_inputs is not None:
        archives = [
            external.archive_files(path, scope=scope, hash_index=coverage_inputs.first_zip_hashes
                                   if scope == "first_external" else None)
            for path, scope in ((coverage_inputs.first_zip, "first_external"),
                                (coverage_inputs.external_v2_zip, "external"),
                                (coverage_inputs.internal_zip, "internal")) if path is not None
        ]
        root = Path.cwd()
        result = external.measure(
            archives, external.load_graphs(root, base),
            external.passage_ids(coverage_inputs.indexed_passages),
            external.passage_ids(coverage_inputs.served_passages),
        )
        teaching_ref = bank.commit(coverage_inputs.teaching_ref) if coverage_inputs.teaching_ref else base
        links = external.teaching_links(root, teaching_ref, release_data["graphs"])
        result["inputs"] = {
            "graph_ref": base, "bank_release": release, "bank_sha": release_data["bank_sha"],
            "teaching_ref": teaching_ref, "teaching_exports": sorted(links),
            "index_export_supplied": coverage_inputs.indexed_passages is not None,
            "product_capture_supplied": coverage_inputs.served_passages is not None,
        }
        result["teaching_sources"] = external.teaching_coverage(release_data["graphs"], links)
        result["status"] = "fail" if external.exit_status(result) else "pass"
        report["external_coverage"] = result
    return report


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
    if "external_coverage" in report:
        lines.extend(external.markdown(report["external_coverage"]))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", required=True, help="local Git ref of the bank release")
    parser.add_argument("--out", type=Path, required=True, help="write JSON report")
    parser.add_argument("--md", type=Path, help="write Markdown summary")
    parser.add_argument("--base", default=BASE, help="local backend baseline ref")
    parser.add_argument("--mvp", default=MVP, help="local ref of the /mvp stock registry")
    parser.add_argument("--first-zip", type=Path, help="data.zip with the original external folder")
    parser.add_argument("--first-zip-hashes", type=Path, help="optional T211 member digest CSV for data.zip")
    parser.add_argument("--external-v2-zip", type=Path, help="More Data V2 external ZIP")
    parser.add_argument("--internal-zip", type=Path, help="More Data internal ZIP, counted in its own rows")
    parser.add_argument("--indexed-passages", type=Path, help="directory of T212 index-export JSONL files")
    parser.add_argument("--served-passages", type=Path, help="directory of external passages captured from product responses")
    parser.add_argument("--teaching-ref", help="ref with T216 exports, defaults to --base")
    parser.add_argument("--external-out", type=Path, help="write the external-coverage subsection as a standalone receipt")
    args = parser.parse_args()
    outputs = [p.resolve() for p in (args.out, args.md, args.external_out) if p is not None]
    if len(set(outputs)) != len(outputs):
        parser.error("--out, --md and --external-out must be separate files")
    coverage_inputs = args if any((args.first_zip, args.external_v2_zip, args.internal_zip)) else None
    if coverage_inputs is None and any((args.first_zip_hashes, args.external_out, args.indexed_passages,
                                        args.served_passages, args.teaching_ref)):
        parser.error("External coverage needs at least one archive")
    if args.first_zip_hashes and not args.first_zip:
        parser.error("--first-zip-hashes requires --first-zip")
    result = build(args.release, args.base, args.mvp, coverage_inputs=coverage_inputs)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.md:
        args.md.write_text(markdown(result), encoding="utf-8")
    if coverage_inputs is not None:
        coverage = result["external_coverage"]
        if args.external_out:
            args.external_out.write_text(json.dumps(coverage, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if args.md:
            print(f"T210 external coverage licence gate: {coverage['status'].upper()}. See {args.md}.")
        else:
            print("\n".join(external.markdown(coverage)).strip())
        return external.exit_status(coverage)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
