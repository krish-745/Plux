"""Project the bank release into IDs, graph edges and quality receipts."""

from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}").strip()


def tree(ref):
    return set(git("ls-tree", "-r", "--name-only", ref).splitlines())


def source_file(ref, path):
    return git("show", f"{ref}:{path}")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def archive_paths(paths):
    """Select the seed, verifier and joins, without pulling unrelated data."""
    files = {
        "kg/release.py", "kg/cards.json", "engine/data/cards.sample.json",
        "evals/cohort/crosswalk.yaml", "prototype/api/grading.py",
        "kg/gates/g1_shape.py", "kg/gates/keygates.py", "kg/cs/gate_ratings.jsonl",
    }
    files.update(p for p in paths if (
        p.startswith(("seed_data/kg/", "bank/mocks/blueprints/"))
        or p in {
            "bank/mocks/__init__.py", "bank/mocks/bands.py", "bank/mocks/supply.py",
            "bank/mocks/build.py", "bank/games/market_making/engine.py",
            "bank/games/market_making/scenarios.json", "bank/scripts/roleplay/briefs.json",
            "bank/scripts/viva/briefs.json", "bank/scripts/sim_customers/customers.json",
        }
        or p.startswith("bank/notes/") and p.endswith(".md")
        or p.startswith("kg/gates/") and p.rsplit("/", 1)[-1] in {
            "pyq_context_review.json", "pyq_source_metadata.json", "pyq_key_normalizations.json",
            "g3_legacy_pins.json", "g3_serving_quarantine.json",
            "served_completeness_quarantine.json", "g4_receipts.json", "held_generated_items.json",
        }
        or p.startswith("kg/") and p.rsplit("/", 1)[-1] in {"keys.json", "keys_disputed.json"}
    ))
    releases = [p for p in paths if p.startswith("kg/releases/bank_v") and p.endswith(".json")]
    manifest = max(releases, key=lambda p: int(Path(p).stem.split("_v")[1]))
    return manifest, sorted((files & paths) | {manifest})


def load(ref):
    """Run the chosen local release's own offline trust and serving rules."""
    manifest, paths = archive_paths(tree(ref))
    with tempfile.TemporaryDirectory(prefix="readiness-") as scratch:
        root = Path(scratch)
        archive = root / "release.tar"
        with archive.open("wb") as output:
            subprocess.run(["git", "archive", ref, *paths], check=True, stdout=output)
        with tarfile.open(archive) as packed:
            for member in packed:
                if member.isfile():
                    packed.extract(member, root, filter="data")
        output = subprocess.check_output(
            [sys.executable, "-I", str(Path(__file__).resolve()), scratch, manifest], text=True,
        )
    return json.loads(output)


def project(root, manifest_path):
    # Use the release's package, even when the integration checkout has older rules.
    sys.path.insert(0, str(root))
    from bank.mocks.bands import band_of, level_policy
    from bank.mocks.build import build_form
    from bank.mocks.supply import load_supply
    from kg import release
    import yaml

    manifest = read(root / manifest_path)
    supply = load_supply(root / manifest_path)  # Checks bank SHA, key, solution, hint and serving policy.
    crosswalk = level_policy()["crosswalk"]
    generated = release.g4_receipts()
    graphs = {}
    for name in sorted(manifest["counts"]):
        prefix = root / "seed_data" / "kg" / name
        tables = {}
        for table in ("goals", "skills", "topics", "notes", "resources", "edges", "question_sources"):
            path = prefix / f"kg_{table}.json"
            if path.exists():
                tables[table] = read(path)
        direct_sources = {
            q["question_id"]: q["sha256"] for q in tables.get("question_sources", [])
            if q.get("sha256")
        }
        parents = {
            e["src"]: e["dst"] for e in tables.get("edges", []) if e["type"] == "derived_from"
        }
        questions = {}
        counts = Counter()
        for q, _, code_key, _, tier in release.judge(name):
            qid = q["id"]
            counts[q["source"], q["format"] or "none", tier] += 1
            origin = direct_sources.get(qid) or direct_sources.get(parents.get(qid))
            if origin:
                origin = f"source-sha256:{origin}"
            elif code_key:
                origin = f"generator-receipt:{generated[qid]}"
            questions[qid] = {
                "tier": tier,
                "band": band_of(manifest["bands"].get(qid), crosswalk) or "unknown",
                "eligible": qid in supply.items,
                "source": origin,
            }
        expected = {
            (r["source"], r["format"], r["tier"]): r["items"] for r in manifest["counts"][name]
        }
        if dict(counts) != expected:
            raise ValueError(f"{name}: item trust counts disagree with the release manifest")
        # No question text, keys, note text, titles or URLs leave the projection.
        graphs[name] = {
            "nodes": {kind: sorted(r["id"] for r in tables[kind]) for kind in (
                "goals", "skills", "topics", "notes", "resources",
            ) if kind in tables},
            "edges": [[e["src"], e["type"], e["dst"], e["w"]] for e in tables.get("edges", [])],
            "available": sorted([*tables, *(["questions"] if (prefix / "kg_questions.json").is_file() else [])]),
            "questions": questions,
            "note_sources": {
                note["id"]: f"source-sha256:{note['sha256']}"
                for note in tables.get("notes", []) if note.get("sha256")
            },
        }
    authored = {}
    for path in sorted(root.glob("bank/notes/**/*.md")):
        parts = path.read_text(encoding="utf-8").split("---", 2)
        if len(parts) == 3 and not parts[0].strip():
            data = yaml.safe_load(parts[1])
            if data.get("sources"):
                authored[data["id"]] = path.relative_to(root).as_posix()
    root_cards = root / "kg/cards.json"
    engine_cards = root / "engine/data/cards.sample.json"
    alias_path = root / "evals/cohort/crosswalk.yaml"
    mocks = {}
    blueprint_root = root / "bank/mocks/blueprints"
    if blueprint_root.is_dir():
        for path in sorted(blueprint_root.glob("goal_*.json")):
            form = build_form(path.stem, 0, supply)
            mocks[path.stem] = {"status": form["status"], "short_slots": len(form["short_slots"])}
    return {
        "version": manifest["version"],
        "bank_sha": manifest["bank_sha"],
        "tiers": manifest["tiers"],
        "eligible": len(supply.items),
        "graphs": graphs,
        "cards": [{"id": c["id"], "journeys": c["journeys"]} for c in read(root_cards)] if root_cards.exists() else None,
        "engine_topics": {c["id"]: c["topics"] for c in read(engine_cards)["cards"]} if engine_cards.exists() else {},
        "frontend_aliases": {
            c: r["frontend"] for c, r in yaml.safe_load(alias_path.read_text(encoding="utf-8"))["cards"].items()
            if r["frontend"]
        } if alias_path.exists() else {},
        "authored_note_sources": authored,
        "mocks": mocks if blueprint_root.is_dir() else None,
        "studio": {
            asset: len(read(root / path)) if (root / path).is_file() else None
            for asset, path in {
                "simulated customers": "bank/scripts/sim_customers/customers.json",
                "role-play briefs": "bank/scripts/roleplay/briefs.json",
                "viva briefs": "bank/scripts/viva/briefs.json",
                "market-making scenarios": "bank/games/market_making/scenarios.json",
            }.items()
        },
    }


if __name__ == "__main__":
    print(json.dumps(project(Path(sys.argv[1]), sys.argv[2])))
