"""Read the checked, serveable supply for a release and its matching seed."""
from collections import defaultdict
from dataclasses import dataclass
import json
import math
from pathlib import Path

from kg import release as bank_release
from prototype.api import grading

ROOT = Path(__file__).resolve().parents[2]
BLUEPRINTS = Path(__file__).with_name("blueprints")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _blocked_ids(gates, manifest):
    blocked = set(manifest["g3_receipts"]["quarantined_item_ids"])
    for name in ("held_generated_items", "g3_serving_quarantine", "served_completeness_quarantine"):
        path = gates / f"{name}.json"
        if path.is_file():
            data = read_json(path)
            if isinstance(data, dict):
                data = ([qid for group in data["groups"] for qid in group["ids"]]
                        if "groups" in data else data["ids"])
            if not isinstance(data, list) or not all(isinstance(qid, str) for qid in data):
                raise ValueError(f"invalid blocked item list: {path}")
            blocked.update(data)
    return blocked


@dataclass(frozen=True)
class Item:
    format: str
    key: grading.Key
    rank: float | None
    absolute_tolerance: float | None
    log_tolerance: float | None
    option_count: int
    source: str | None = None


@dataclass(frozen=True)
class Supply:
    bank_sha: str
    goals: dict
    needs: dict
    items: dict[str, Item]
    tests: dict
    courses: dict
    gate_sections: dict


def _item(q, answer, band_rank, metadata):
    fmt = q["format"]
    raw = answer.get("answer")
    if fmt == "msq" and isinstance(raw, list) and all(isinstance(x, str) for x in raw):
        raw = ", ".join(raw)
    if not isinstance(raw, str) or not raw.strip():
        return None
    options = answer.get("options")
    key = grading.parse_key(fmt, raw, options)
    if not key.gradable or (fmt == "numeric" and not math.isfinite(key.correct)):
        return None
    return Item(fmt, key, band_rank, metadata.get("tolerance"), metadata.get("log_tolerance"),
                len(options or []), q.get("source"))


def load_supply(release_path=None):
    """Pair the manifest with its checkout. Reject mismatched or stale seed bytes."""
    path = release_path or bank_release.latest()[1]
    if path is None:
        raise ValueError("no bank release manifest found")
    manifest = read_json(path)
    seed = bank_release.SEED
    graphs = sorted(p.name for p in seed.iterdir() if p.is_dir())
    sha = bank_release.bank_sha(graphs, seed)
    if sha != manifest["bank_sha"]:
        raise ValueError(f"seed bank SHA {sha} does not match {manifest['bank_sha']}")
    blocked = _blocked_ids(bank_release.HERE / "gates", manifest)
    goals, items, courses = {}, {}, {}
    needs, tests = defaultdict(dict), defaultdict(set)
    for graph in graphs:
        def rows(table):
            return bank_release.read(graph, table, seed)

        goals.update((row["id"], row["name"]) for row in rows("kg_goals"))
        courses.update((row["id"], row.get("course_id")) for row in rows("kg_skills"))
        answers = {row["question_id"]: row for row in rows("kg_answers")}
        metadata = {row["question_id"]: row for row in rows("kg_answer_grading")}
        hints = {row["question_id"] for row in rows("kg_hints")
                 if all((row.get(field) or "").strip() for field in ("nudge", "step"))}
        for question, _, _, _, tier in bank_release.judge(graph, seed):
            qid = question["id"]
            answer = answers.get(qid, {})
            if (tier != "machine-checked" or qid in blocked or qid not in hints
                    or not (answer.get("solution") or "").strip()):
                continue
            item = _item(question, answer, manifest["bands"].get(qid), metadata.get(qid, {}))
            if item:
                items[qid] = item
        for edge in rows("kg_edges"):
            if edge["type"] == "needs":
                needs[edge["src"]][edge["dst"]] = edge["w"]
            elif edge["type"] == "tests" and edge["w"] > 0:
                tests[edge["src"]].add(edge["dst"])

    ratings = bank_release.HERE / "cs" / "gate_ratings.jsonl"
    gate_sections = {}
    if ratings.is_file():
        for line in ratings.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            gate_sections[row["id"]] = row.get("section")
    return Supply(sha, goals, dict(needs), items, dict(tests), courses, gate_sections)
