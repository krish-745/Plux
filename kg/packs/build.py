"""Build dated, metadata-only T179 packs from the active bank release."""
import argparse
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import date
from functools import lru_cache
import json
import subprocess
from pathlib import Path

import yaml

from bank.mocks.build import build_form
from bank.mocks.supply import load_supply
from kg import release as bank_release
from scripts.check_deep_goal_mocks import quant_report, runtime_gate_report

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MAP = ROOT / "docs/sources/deep-goals/source-map.yaml"
CARDS = ROOT / "evals/students/cards_deep_goals.yaml"
BANK_VERSION, RELEASE = bank_release.latest()


@lru_cache(maxsize=1)
def release_info():
    """Version, path and date of the newest bank release, read from kg/releases (the manifest carries no date,
    so the date is when the release file was committed)."""
    number, path = bank_release.latest()
    when = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(path)], cwd=ROOT,
                          capture_output=True, text=True).stdout.strip()
    if not when:
        raise ValueError(f"no commit date for {path}: commit the release before building packs")
    return number, path, when
GOAL_IDS = {"quant": "goal_quant", "designer": "goal_designer", "founder": "goal_founder", "gate": "goal_gate_cs"}
ORIGINAL = "project-original"
ALLOWED_LICENCES = {
    ORIGINAL, "CC BY 4.0", "CC BY-NC-SA 4.0", "CC BY 2.5 CA",
    "GNU FDL or CC BY-SA 3.0 US (author's source page)",
    "OGL v3.0", "W3C Document License 2023", "public domain (home-page statement)",
}
ASSETS = {
    "market_game": ("bank/games/market_making/scenarios.json", None, "bank/games/market_making/engine.py"),
    "interview": ("bank/scripts/interview/scripts.json", None, "bank/scripts/interview/score.py"),
    "flows": ("bank/scripts/flows/flows.json", None, "bank/scripts/flows/check.py"),
    "viva": ("bank/scripts/viva/briefs.json", None, "bank/scripts/viva/check.py"),
    "pitch": ("bank/scripts/pitch/panel.json", "scripts", "bank/scripts/pitch/check.py"),
    "sop": ("bank/scripts/sop/prompts.json", None, "bank/scripts/sop/check.py"),
    "gre_quant": ("bank/out/gre_quant_set.json", "items", "bank/families/gre_quant/select.py"),
}
STUDIO_CODE_ASSETS = {
    "planted_screens": ("bank/scripts/planted_screens/screens_*.json", "bank/scripts/planted_screens/check.py"),
    "ax": ("bank/scripts/ax/scenarios_*.json", "bank/scripts/ax/check.py"),
    "founder_cases": ("bank/scripts/founder_cases/cases_*.json", "bank/scripts/founder_cases/check.py"),
    "design_framing": ("bank/scripts/design_framing/cases.json", "bank/scripts/design_framing/check.py"),
    "gs_prelims": ("bank/scripts/gs_prelims/items.json", "bank/scripts/gs_prelims/check.py"),
    "design_ranges": ("bank/scripts/design_ranges/tasks.json", "bank/scripts/design_ranges/check.py"),
    "framing_cases": ("bank/scripts/framing_cases/cases_*.json", "bank/scripts/framing_cases/check.py"),
    "first_version": ("bank/scripts/flows/first_version_briefs.json", "bank/scripts/flows/first_version/harness.py"),
}
STUDIO_PRACTICE_ASSETS = {
    "mains_writing": ("bank/scripts/mains_writing/prompts.json", "bank/scripts/mains_writing/check.py"),
    "sop_structure": ("bank/scripts/sop_structure/prompts.json", "bank/scripts/sop_structure/check.py"),
}
STUDIO_ASSETS_BY_KIND = {
    "studio_code_asset": STUDIO_CODE_ASSETS,
    "studio_practice_asset": STUDIO_PRACTICE_ASSETS,
}
RUBRIC_ONLY_ASSET_PATHS = set(json.loads((ROOT / "bank/scripts/skill_map.json").read_text(encoding="utf-8"))[
    "rules"]["rubric_only"]["never_prove_paths"]
)
NOTE_GROUPS = {
    "estimation": "notes_estimation", "market_making": "notes_market_making",
    "gate_aptitude": "notes_gate_aptitude", "agent_experience": "notes_ax",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def relative(path):
    return path.relative_to(ROOT).as_posix()


def front_matter(path):
    opening, metadata, body = path.read_text(encoding="utf-8").split("---", 2)
    if opening or not metadata.startswith("\n") or not metadata.endswith("\n"):
        raise ValueError(f"bad note front matter: {path}")
    return yaml.safe_load(metadata), body


def original(path, kind, **fields):
    return {"kind": kind, "path": relative(path), "licence": ORIGINAL, "access_date": release_info()[2], **fields}


def note_catalogue():
    notes = defaultdict(dict)
    for folder, key in NOTE_GROUPS.items():
        for path in sorted((ROOT / "bank/notes" / folder).glob("*.md")):
            meta, _ = front_matter(path)
            notes[key][meta["id"]] = original(path, "note", title=meta["title"])
    for path in sorted((HERE / "notes").glob("*.md")):
        meta, _ = front_matter(path)
        notes[meta["map_key"]][meta["id"]] = original(
            path, "note", title=meta["title"], licence=meta["licence"], access_date=str(meta["as_of"])
        )
    return notes


def external_catalogue(source_map):
    sources = {}
    for path in sorted((ROOT / "kg").glob("*/ext/resources/*.json")):
        for record in read_json(path)["resources"]:
            map_key, licence = record.get("source_key"), record.get("licence")
            policy = source_map["sources"].get(map_key, {})
            if (
                policy.get("status") in {"ship", "ship_nc"} and licence in ALLOWED_LICENCES
                and record.get("as_of") and record.get("sha256") and record.get("url")
                and record["role"] == "teach"
            ):
                sources[record["id"]] = {
                    "kind": "resource", "path": relative(path), "map_key": map_key,
                    "title": record["title"], "url": record["url"], "licence": licence,
                    "access_date": record["as_of"], "sha256": record["sha256"],
                    "noncommercial": "NC" in licence,
                }
    return sources


def family_catalogue(supply):
    """Only tracked original family outputs with a currently serveable key."""
    families = {}
    units = defaultdict(lambda: defaultdict(list))
    for path in sorted((ROOT / "bank/out").glob("*.jsonl")):
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                item = json.loads(line)
                qid = item.get("id")
                checked = supply.items.get(qid)
                if checked is None or checked.source != "generated" or not qid.startswith("g_"):
                    continue
                family = item.get("family")
                if not family:
                    continue
                family_id = f"bank:{path.stem}"
                families[family_id] = original(path, "bank_family", family=family, bank_version=release_info()[0])
                for unit in sorted(supply.tests.get(qid, ())):
                    units[unit][family_id].append(qid)
    return families, units


def coverage(units, bank_units):
    return {
        unit: [
            {"source": family, "count": len(ids), "sample_items": sorted(ids)[:3]}
            for family, ids in sorted(bank_units.get(unit, {}).items())
        ]
        for unit in sorted(units)
    }


def covered(source_ids, **fields):
    return {"status": "covered", "sources": sorted(set(source_ids)), **fields}


def defer(reason, candidate, **fields):
    return {"status": "deferred", "reason": reason, "candidate": candidate, **fields}


def local_asset(key, sources, supply, units=(), card_id=None):
    filename, group, check = ASSETS[key]
    document = read_json(ROOT / filename)
    rows = document[group] if group else document
    selection = {}
    if key == "gre_quant":
        rows = [qid for qid in rows if qid in supply.items and supply.items[qid].source == "generated"]
        selection = {"item_ids": rows}
    elif key in {"flows", "interview"}:
        rows = [row for row in rows if set(row["skills"]).intersection(units)]
        selection = {"asset_ids": [row["id"] for row in rows]}
    if not rows or not (ROOT / check).is_file():
        return None
    asset = f"local:{key}:{card_id}" if key in {"flows", "interview"} else f"local:{key}"
    sources[asset] = original(ROOT / filename, "practice_asset", count=len(rows), verifier=check, **selection)
    return asset


def studio_asset_rows(pattern, verifier):
    rows = []
    for path in sorted(ROOT.glob(pattern)):
        document = read_json(path)
        if not isinstance(document, list):
            raise ValueError(f"{relative(path)} must contain a JSON array")
        rows.extend((path, row, verifier) for row in document)
    return rows


def studio_sources_for_units(group, units, kind, goal_id=None):
    """Return metadata-only pointers whose combined skill IDs cover the assessment."""
    registry = STUDIO_ASSETS_BY_KIND[kind]
    if group not in registry:
        raise ValueError(f"unknown {kind} group: {group}")
    selected, covered_units = [], set()
    for path, row, verifier in studio_asset_rows(*registry[group]):
        skill_ids = set(row.get("skill_ids", ()))
        goal_ids = row.get("goal_ids")
        if skill_ids.intersection(units) and (goal_id is None or goal_ids is None or goal_id in goal_ids):
            source_id = f"studio:{group}:{row['id']}"
            goal_link = {"goal_ids": goal_ids} if goal_ids is not None else {}
            selected.append((source_id, original(
                path, kind, asset_group=group, asset_id=row["id"],
                skill_ids=sorted(skill_ids), verifier=relative(ROOT / verifier), **goal_link,
            )))
            covered_units.update(skill_ids)
    if not set(units) <= covered_units:
        return []
    return selected


def link_records(source_map, keys):
    links = {}
    for key in sorted(keys):
        row = source_map["sources"][key]
        if row["status"] != "link":
            raise ValueError(f"{key} is not link-only in {MAP.name}")
        links[key] = {
            "mode": "link_only", "licence": row["licence"],
            "access_date": str(source_map["as_of"]) if row["verified_by"] == "page" else None,
            "url": row.get("url"), "locator": row.get("locator"),
            "path": relative(MAP), "redistributed": False,
        }
    return links


def make_mock(goal, supply, sources):
    if goal == "ms":
        asset = local_asset("gre_quant", sources, supply)
        if asset and sources[asset]["count"] == len(read_json(ROOT / ASSETS["gre_quant"][0])["items"]):
            return covered([asset], origin="project_original")
        return defer("The GRE selection is not fully present in the checked seed.", "Validated GRE selection")
    if goal == "upsc":
        return defer("No released blueprint with checked original GS and CSAT supply.", "Official UPSC notice as a link and original prelims blueprint")
    goal_id = GOAL_IDS[goal]
    path = ROOT / f"bank/mocks/blueprints/{goal_id}.json"
    source = f"mock:{goal_id}"
    sources[source] = original(path, "mock_blueprint")
    original_supply = replace(supply, items={qid: item for qid, item in supply.items.items() if item.source == "generated"})
    forms = [build_form(goal_id, seed, original_supply) for seed in range(3)]
    receipt = [
        {"seed": form["seed"], "short_slots": form["short_slots"], "sections": [
            {"name": section["name"], "items": len(section["items"])} for section in form["sections"]
        ]}
        for form in forms
    ]
    info = {"blueprint": source, "selection": f"generated_v{BANK_VERSION}_only", "forms": receipt}
    if any(form["short_slots"] for form in forms):
        return defer("Original-only checked supply does not fill every blueprint slot.", "Original checked items for the recorded short slots", **info)
    if goal == "founder":
        return defer("The original checked section exists; the full staged studio mock has unverified practice steps.",
                     "T195 studio assets and T196 human labels", **info)
    if goal == "gate":
        reports = [runtime_gate_report(form, original_supply) for form in forms]
        if not all(row["format"]["pass"] and row["items"]["pass"] for row in reports):
            raise ValueError("original GATE selection fails the mock check")
    if goal == "quant":
        scenario_path = ROOT / ASSETS["market_game"][0]
        scenarios = {scenario["description"]: scenario for scenario in read_json(scenario_path)}
        if not all(quant_report(form, scenarios)["pass"] for form in forms):
            raise ValueError("original Quant selection fails the mock check")
    return covered([source], origin="project_original", **info)


def make_card(goal, card_id, config, mapped, catalogue, notes, families, bank_units, supply, mock, sources):
    units = config.get("units", ())
    if config.get("all_goal_units"):
        units = supply.needs[GOAL_IDS[goal]]
    missing = set(units) - supply.courses.keys()
    if missing:
        raise ValueError(f"{goal}/{card_id}: unknown KG units {sorted(missing)}")
    stock = coverage(units, bank_units)
    family_refs = {ref["source"] for entries in stock.values() for ref in entries}
    sources.update({ref: families[ref] for ref in family_refs})
    learn_ids = [ref for ref in config.get("resources", ()) if ref in catalogue]
    sources.update({ref: catalogue[ref] for ref in learn_ids})
    for key in config.get("notes", ()):
        sources.update(notes.get(key, {}))
        learn_ids.extend(notes.get(key, {}))
    if config.get("worked_bank"):
        learn_ids.extend(family_refs)
    candidate = config.get("candidate", ", ".join(mapped.get("learn", ())))
    learn = (covered(learn_ids, **({"use": "worked_solutions"} if config.get("worked_bank") else {})) if learn_ids
             else defer("No dated eligible learning resource or original note was found in the checkout.", candidate or card_id))
    practice = local_asset(config["practice"], sources, supply) if "practice" in config else None
    asset = None
    if config.get("asset") == "mock" and mock["status"] == "covered":
        asset = mock["blueprint"]
    elif "asset" in config and config["asset"] != "mock":
        asset = local_asset(config["asset"], sources, supply, units, card_id)
    studio_candidates = []
    studio_assessed = set()
    for group in config.get("studio_assets", ()):
        group_units = config.get("studio_units", {}).get(group, units)
        candidates = studio_sources_for_units(group, group_units, "studio_code_asset", GOAL_IDS.get(goal))
        if candidates:
            studio_candidates.extend(candidates)
            studio_assessed.update(group_units)
    assessment = {key: config[key] for key in ("assessment_scope", "human_gate") if key in config}
    practice_ids = []
    if practice:
        practice_ids.append(practice)
    for group in config.get("studio_practice_assets", ()):
        for source_id, source in studio_sources_for_units(group, units, "studio_practice_asset"):
            sources[source_id] = source
            practice_ids.append(source_id)
    if practice_ids:
        assessment["practice_sources"] = sorted(set(practice_ids))
    if studio_candidates:
        sources.update(dict(studio_candidates))
        prove = covered([source_id for source_id, _ in studio_candidates], evidence="code_graded_studio_asset",
                        skill_ids=sorted(studio_assessed), **assessment)
    elif "prove_defer" in config:
        prove = defer(config["prove_defer"], ", ".join(mapped.get("prove", ())) or card_id, **assessment)
    elif asset:
        prove = covered([asset], evidence="code_or_known_answer")
    elif family_refs and mapped["proof"] in {"code", "known"} and config.get("asset") != "mock":
        prove = covered(family_refs, evidence="checked_bank")
    else:
        proof_candidate = ", ".join(mapped.get("prove", ()))
        prove = defer("No released assessment for the declared proof, or a human gate is pending.",
                      proof_candidate or card_id, **assessment)
    return {"units": stock, "learn": learn, "prove": prove,
            "link_refs": sorted(set(config.get("links", ())) | set(mapped.get("links", ()))),
            "declared_proof": mapped["proof"], "labelled_by": None}


def build_packs():
    source_map, crosswalk = read_yaml(MAP), read_yaml(HERE / "cards.yaml")
    mapped_goals = source_map["goals"]
    higher = mapped_goals["higher_studies"]["cards"]
    mapped_cards = {goal: mapped_goals[goal]["cards"] for goal in ("quant", "designer", "founder", "upsc")}
    mapped_cards["gate"] = {key: value for key, value in higher.items() if key == "h_gate_cs"}
    mapped_cards["ms"] = {key: value for key, value in higher.items() if key != "h_gate_cs"}
    frozen = set(read_yaml(CARDS)["cards"])
    if not frozen <= {card for group in mapped_cards.values() for card in group}:
        raise ValueError("source map omits frozen deep-goal cards")
    if set(crosswalk) != set(mapped_cards):
        raise ValueError("deep-goal packs differ from the source map")
    bank_version, release_path, _ = release_info()
    supply = load_supply(release_path)
    families, bank_units = family_catalogue(supply)
    catalogue, notes = external_catalogue(source_map), note_catalogue()
    packs = {}
    for goal, configs in crosswalk.items():
        if set(configs) != set(mapped_cards[goal]):
            raise ValueError(f"{goal}: crosswalk differs from the source map")
        sources = {}
        mock = make_mock(goal, supply, sources)
        cards = {
            card: make_card(goal, card, config, mapped_cards[goal][card], catalogue, notes, families,
                            bank_units, supply, mock, sources)
            for card, config in configs.items()
        }
        for card in cards.values():  # a source the map marks not_usable is never shown as a link
            card["link_refs"] = [k for k in card["link_refs"] if source_map["sources"][k]["status"] == "link"]
        link_keys = {key for card in cards.values() for key in card["link_refs"]}
        label_sizes = {
            key: {"required": row["items"], "entries": [], "labelled_by": None}
            for key, row in source_map["needs_a_person"].items()
            if row["goal"] == ({"ms": "higher_studies"}.get(goal, goal))
        }
        pack = {
            "schema_version": 1, "goal": goal, "bank_version": bank_version, "bank_sha": supply.bank_sha,
            "external_source_status": "existing_kg_metadata_only_t124_manifest_pending",
            "cards": cards, "sources": sources, "links": link_records(source_map, link_keys),
            "mock": mock, "labels": {"labelled_by": None, "slots": label_sizes},
        }
        validate_pack(pack, source_map)
        packs[goal] = pack
    return packs


def validate_pack(pack, source_map):
    """Fail closed on source licences, restricted references and unresolved pointers."""
    if pack["schema_version"] != 1 or pack["labels"]["labelled_by"] is not None:
        raise ValueError("unexpected schema version or human label")
    sources, links = pack["sources"], pack["links"]
    restricted = {key for key, row in source_map["sources"].items() if row["status"] == "link"}
    restricted_urls = {row["url"] for key, row in source_map["sources"].items() if key in restricted and row.get("url")}
    documents = {}
    for key, source in sources.items():
        if (
            key in restricted or source.get("map_key") in restricted or source.get("url") in restricted_urls
            or source.get("mode") == "link_only"
        ):
            raise ValueError(f"{key}: link-only source cannot enter the source catalogue")
        if source["licence"] not in ALLOWED_LICENCES:
            raise ValueError(f"{key}: licence is not allowed")
        date.fromisoformat(source["access_date"])
        path = (ROOT / source["path"]).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f"{key}: missing source path")
        if source["kind"] == "resource":
            allowed = {"kind", "path", "map_key", "title", "url", "licence", "access_date", "sha256", "noncommercial"}
            policy = source_map["sources"].get(source.get("map_key"), {})
            if set(source) != allowed or policy.get("status") not in {"ship", "ship_nc"}:
                raise ValueError(f"{key}: external resource must contain eligible metadata only")
            if path not in documents:
                documents[path] = {row["id"]: row for row in read_json(path)["resources"]}
            record = documents[path].get(key, {})
            matches = {
                "map_key": "source_key", "title": "title", "url": "url", "licence": "licence",
                "access_date": "as_of", "sha256": "sha256",
            }
            if any(source[field] != record.get(original_field) for field, original_field in matches.items()):
                raise ValueError(f"{key}: external metadata differs from the KG record")
            if source["noncommercial"] != ("NC" in source["licence"]):
                raise ValueError(f"{key}: mismatched noncommercial restriction")
        elif source["kind"] in STUDIO_ASSETS_BY_KIND:
            allowed = {"kind", "path", "licence", "access_date", "asset_group", "asset_id", "skill_ids", "verifier"}
            group = source.get("asset_group")
            registry = STUDIO_ASSETS_BY_KIND[source["kind"]]
            if set(source) - {"goal_ids"} != allowed or group not in registry:
                raise ValueError(f"{key}: malformed studio asset metadata")
            pattern, verifier = registry[group]
            if not path.relative_to(ROOT).match(pattern) or source["verifier"] != verifier:
                raise ValueError(f"{key}: unapproved studio asset path or verifier")
            if not (ROOT / verifier).is_file() or key != f"studio:{group}:{source['asset_id']}" or not source["skill_ids"]:
                raise ValueError(f"{key}: invalid studio asset pointer")
            if path not in documents:
                documents[path] = {row["id"]: row for row in read_json(path)}
            row = documents[path].get(source["asset_id"])
            if row is None or sorted(row.get("skill_ids", ())) != source["skill_ids"]:
                raise ValueError(f"{key}: unresolved studio asset ID or mismatched skills")
            if source.get("goal_ids") != row.get("goal_ids"):
                raise ValueError(f"{key}: mismatched goal links")
    if links != link_records(source_map, links):
        raise ValueError("link-only records cannot redistribute material or alter source metadata")
    for name, slot in pack["labels"]["slots"].items():
        if slot["labelled_by"] is not None or slot["entries"]:
            raise ValueError(f"{name}: generated packs cannot assign human labels")
    outcomes = [pack["mock"]]
    for card in pack["cards"].values():
        if card["labelled_by"] is not None:
            raise ValueError("generated packs cannot assign human labels")
        if not set(card["link_refs"]) <= links.keys():
            raise ValueError("unresolved link-only reference")
        outcomes.extend((card["learn"], card["prove"]))
        for entries in card["units"].values():
            for entry in entries:
                if entry["source"] not in sources or not 0 < len(entry["sample_items"]) <= entry["count"]:
                    raise ValueError("unresolved bank-family reference")
    for outcome in outcomes:
        if outcome["status"] == "covered":
            if not outcome["sources"] or not set(outcome["sources"]) <= sources.keys():
                raise ValueError("coverage requires a usable source")
            if any(
                sources[source_id]["kind"] == "studio_practice_asset"
                or sources[source_id]["path"] in RUBRIC_ONLY_ASSET_PATHS
                for source_id in outcome["sources"]
            ):
                raise ValueError("rubric-only asset cannot be a prove source")
        elif outcome["status"] != "deferred" or not outcome["reason"] or not outcome["candidate"]:
            raise ValueError("missing coverage needs an explicit defer")
        if not set(outcome.get("practice_sources", ())) <= sources.keys():
            raise ValueError("unresolved practice source")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with tracked JSON without writing")
    args = parser.parse_args()
    for goal, pack in build_packs().items():
        path = HERE / f"{goal}.json"
        expected = json.dumps(pack, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
        if args.check:
            if path.read_text(encoding="utf-8") != expected:
                raise SystemExit(f"{relative(path)} is stale; run python -m kg.packs.build")
        else:
            path.write_text(expected, encoding="utf-8")
        counts = Counter((card["learn"]["status"], card["prove"]["status"]) for card in pack["cards"].values())
        print(f"{goal}: {len(pack['sources'])} sources, learn/prove {dict(counts)}, mock {pack['mock']['status']}")


if __name__ == "__main__":
    main()
