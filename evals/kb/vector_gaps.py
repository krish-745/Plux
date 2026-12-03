"""Audit shipped search vectors without loading the app or a database."""

import argparse
from collections import Counter, defaultdict
import json
import locale
from pathlib import Path
import subprocess
import sys
from unicodedata import normalize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "kb" / "src"))
from kb.vectors import MAX_CHARS, sha

MODEL = "text-embedding-3-large@768"
BASE = "4acbef08^1"
TABLES = ("nodes", "courses", "topics", "skills", "edges", "notes", "resources", "note_parts", "questions")


def seed_sort_key(name):
    """Approximate the seed's English sort without relying on the host locale."""
    folded = name.casefold()
    letters_and_digits = "".join(char for char in normalize("NFKD", folded) if char.isalnum())
    return letters_and_digits, folded, name.swapcase(), name


def read_tables(ref=None):
    if ref:
        paths = subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", ref, "--", "seed_data/kg"], cwd=ROOT, text=True
        ).splitlines()
        files = (Path(path) for path in paths)
    else:
        files = sorted(path.relative_to(ROOT) for path in ROOT.glob("seed_data/kg/*/kg_*.json"))
    tables = {table: [] for table in TABLES}
    for path in files:
        table = path.stem.removeprefix("kg_")
        if table not in tables:
            continue
        data = (subprocess.check_output(["git", "show", f"{ref}:{path.as_posix()}"], cwd=ROOT)
                if ref else (ROOT / path).read_bytes())
        tables[table].extend(json.loads(data))
    if not tables["nodes"]:
        raise ValueError(f"No graph seed found in {ref or ROOT}")
    return tables


def search_rows(tables, sort_key):
    """Follow the joins and text rules in migration 013 and kb.vectors."""
    nodes = {row["id"]: row for row in tables["nodes"]}
    skills = {row["id"]: row for row in tables["skills"]}
    topics = {row["id"]: row["name"] for row in tables["topics"]}
    courses = {row["id"]: row["name"] for row in tables["courses"]}
    parents = defaultdict(set)
    for edge in tables["edges"]:
        if edge["type"] == "part_of":
            parents[edge["src"]].add(edge["dst"])
    course_ctx, topic_ctx, skill_ctx = defaultdict(set), {}, defaultdict(set)
    for item, name in topics.items():
        if nodes[item]["kind"] == "topic":
            for parent in parents[item]:
                if nodes[parent]["kind"] in {"course", "area"}:
                    course_ctx[parent].add(name)
                    topic_ctx.setdefault(item, set())
    for item, row in skills.items():
        if nodes[item]["kind"] == "skill":
            for parent in parents[item] & topic_ctx.keys():
                topic_ctx[parent].add(row["name"])
                skill_ctx[item].add(topics[parent])

    def join(separator, *values):
        return separator.join(value for value in values if value is not None)

    def context(names):
        return ", ".join(sorted(names, key=sort_key)) if names else None

    for item, names in course_ctx.items():
        name = courses.get(item)
        if name is None:
            name = topics.get(item)
        yield item, (nodes[item]["kind"], nodes[item]["graph"], join(": ", name, context(names)))
    for item, names in topic_ctx.items():
        yield item, ("topic", nodes[item]["graph"], join(": ", topics[item], context(names)))
    for item, row in skills.items():
        aliases = join(", ", *(row["aliases"] or [])) or None
        yield item, ("skill", nodes[item]["graph"], join(" · ", context(skill_ctx[item]), row["name"], aliases))
    for row in tables["notes"]:
        item = row["id"]
        yield item, ("note", nodes[item]["graph"], row["name"] + "\n\n" + (row["note_text"] or ""))
    for row in tables["resources"]:
        item = row["id"]
        yield item, ("resource", nodes[item]["graph"], join("\n\n", row["name"], row["summary"]))
    for row in tables["note_parts"]:
        note = row["note_id"]
        yield (note, row["ord"]), ("note part", nodes[note]["graph"], row["part_text"] or "")


def shipped_hashes(seed, model, parts=False):
    path = seed / ("part_vectors" if parts else "vectors") / model
    meta_path = path / "meta.json"
    if not meta_path.exists():
        return {}
    meta = json.loads(meta_path.read_bytes())
    if meta["model"] != model:
        raise ValueError(f"Wrong model in {meta_path}")
    hashes = {}
    for shard in sorted(path.glob("part-*.json")):
        for row in json.loads(shard.read_bytes()):
            item = (row["note_id"], row["ord"]) if parts else row["item_id"]
            if item in hashes:
                raise ValueError(f"Duplicate vector key {item!r} in {shard}")
            hashes[item] = row["text_sha"]
    if len(hashes) != meta["rows"]:
        raise ValueError(f"Row count differs from {meta_path}")
    return hashes


def demo_overlap(tables, gaps, question_changes):
    result = {}
    changed_questions = {row["id"] for row in question_changes}
    for goal in ("goal_software_engineer", "goal_ai_engineer", "goal_gate_cs"):
        skills = {edge["dst"] for edge in tables["edges"] if edge["src"] == goal and edge["type"] == "needs"}
        materials = {edge["src"] for edge in tables["edges"] if edge["dst"] in skills and edge["type"] == "covers"}
        practice = {edge["src"] for edge in tables["edges"] if edge["dst"] in skills and edge["type"] == "tests"}
        ancestors = set(skills)
        for _ in range(2):
            ancestors |= {edge["dst"] for edge in tables["edges"] if edge["src"] in ancestors and edge["type"] == "part_of"}
        linked = ancestors | materials
        demo_gaps = [(item, gap["kind"]) for item, gap in gaps.items()
                     if (item[0] if isinstance(item, tuple) else item) in linked]
        result[goal] = {"direct_skills": len(skills), "gaps_by_kind": dict(Counter(kind for _, kind in demo_gaps)),
                        "gap_ids": sorted((item for item, _ in demo_gaps), key=str),
                        "new_or_changed_questions": len(practice & changed_questions)}
    return result


def audit(model, ref, sort_key):
    tables = read_tables()
    baseline = read_tables(ref)
    current = dict(search_rows(tables, sort_key))
    earlier = dict(search_rows(baseline, sort_key))
    seed = ROOT / "seed_data"
    shipped = shipped_hashes(seed, model) | shipped_hashes(seed, model, parts=True)
    counts = defaultdict(Counter)
    gaps = {}
    for item, (kind, graph, text) in current.items():
        text = text[:MAX_CHARS]
        if not text.strip():
            continue
        before = earlier.get(item)
        scope = "new" if before is None else "changed" if before[2][:MAX_CHARS] != text else "unchanged"
        have = shipped.get(item)
        status = "missing" if have is None else "stale" if have != sha(text) else "covered"
        counts[kind][f"{scope}_{status}"] += 1
        if status != "covered":
            gaps[item] = {"kind": kind, "graph": graph, "scope": scope, "status": status, "chars": len(text)}
    before_questions = {row["id"]: row["question_text"] for row in baseline["questions"]}
    question_counts, question_changes = Counter(), []
    for row in tables["questions"]:
        item = row["id"]
        scope = ("new" if item not in before_questions else
                 "changed" if before_questions[item] != row["question_text"] else "unchanged")
        question_counts[scope] += 1
        if scope != "unchanged":
            question_changes.append({"id": item, "scope": scope})
    return {
        "model": model, "baseline": ref, "counts": counts,
        "demo_goal_overlap": demo_overlap(tables, gaps, question_changes),
        "gaps": [{"id": item, **gap} for item, gap in sorted(gaps.items(), key=lambda pair: str(pair[0]))],
        "questions_not_indexed": {"counts": question_counts, "changes": question_changes},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--base", default=BASE, help="Git ref before the integration merge")
    parser.add_argument("--locale", help="Use the host's LC_COLLATE instead of the seed's approximate English sort")
    parser.add_argument("--cost-map", type=Path, help="Local LiteLLM model price JSON, never fetched")
    args = parser.parse_args()
    if args.locale:
        locale.setlocale(locale.LC_COLLATE, args.locale)
    sort_key = (lambda name: (locale.strxfrm(name), name)) if args.locale else seed_sort_key
    result = audit(args.model, args.base, sort_key)
    result["collation"] = args.locale or "seed English approximation"
    tokens = sum((gap["chars"] + 3) // 4 for gap in result["gaps"])
    estimate = {"tokens_at_four_chars_per_token": tokens}
    if args.cost_map:
        prices = json.loads(args.cost_map.read_bytes())
        price = prices[args.model.split("@", 1)[0]]["input_cost_per_token"]
        estimate.update(usd_per_token=price, usd=tokens * price)
    result["cost_estimate"] = estimate
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
