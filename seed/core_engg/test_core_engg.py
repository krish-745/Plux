"""Cross-checks for the staged core-engineering data (seed/core_engg).

Every skill id must exist in the shipped graph, every collected row must say where
it came from and when, items must carry a key, and nothing may hold a real
institute course code. Run: python3 -m pytest seed/core_engg -q
"""
import glob
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
REAL_CODE = re.compile(r"(?<![0-9A-Za-z_])[A-Z]{2}\d{4}(?![0-9A-Za-z])")


def graph_skills():
    ids = set()
    for f in glob.glob(str(ROOT / "seed_data/kg/*/kg_skills.json")):
        ids |= {s["id"] for s in json.load(open(f))}
    return ids


def jsonl(path):
    return [json.loads(line) for line in open(path) if line.strip()]


SKILLS = graph_skills()


def test_graph_loaded():
    assert len(SKILLS) > 1000


def test_goal_skills_exist():
    p = HERE / "goal/goal_gate_me.json"
    if not p.exists():
        return
    goal = json.load(open(p))
    missing = [s["skill"] for s in goal["skills"] if s["skill"] not in SKILLS]
    assert not missing, missing[:10]


def test_resource_covers_exist_and_are_sourced():
    p = HERE / "resources/resources_me.jsonl"
    if not p.exists():
        return
    for row in jsonl(p):
        assert row.get("url") and row.get("as_of") and row.get("licence"), row.get("id")
        bad = [c["skill"] for c in row.get("covers", []) if c["skill"] not in SKILLS]
        assert not bad, (row["id"], bad)


def test_items_keyed_and_tagged():
    files = glob.glob(str(HERE / "items/*/out.jsonl"))
    for f in files:
        for it in jsonl(f):
            assert it.get("answer") not in (None, ""), it["id"]
            assert it.get("checked_by"), it["id"]
            tags = [t["skill"] for t in it.get("tests", [])]
            assert tags and all(t in SKILLS for t in tags), (it["id"], tags)
            assert abs(sum(t["w"] for t in it["tests"]) - 1.0) < 1e-6, it["id"]


PLACEHOLDER = re.compile(r"a\*b|\(a ?\* ?b\)|parameteri[sz]ed check|with a=\d+, b=\d+", re.I)


def test_items_are_real_physics_not_placeholders():
    """Caught on 4 Dec: a lane shipped 135 items of the form 'q=(a*b)/c with a=7, b=4'."""
    for f in glob.glob(str(HERE / "items/*/out.jsonl")):
        items = jsonl(f)
        bad = [it["id"] for it in items if PLACEHOLDER.search(it["question_text"])]
        assert not bad, (f, bad[:5])
        units = sum(1 for it in items if re.search(r"\b(mm|m|s|min|N|kN|MPa|GPa|K|°C|W|kW|J|kJ|Hz|V|mV|Ω|ohm|kg|%)\b", it["question_text"]))
        assert not items or units / len(items) >= 0.3, (f, "at least 30% of stems should carry physical units")


def test_item_ids_unique():
    seen = set()
    for f in glob.glob(str(HERE / "items/*/out.jsonl")):
        for it in jsonl(f):
            assert it["id"] not in seen, it["id"]
            seen.add(it["id"])


def test_collected_rows_sourced():
    for f in glob.glob(str(HERE / "collected/*.jsonl")):
        for row in jsonl(f):
            assert row.get("source_url") or row.get("url"), (f, row)
            assert row.get("as_of") or row.get("last_checked"), (f, row)


def test_no_real_course_codes():
    hits = []
    for f in glob.glob(str(HERE / "**/*"), recursive=True):
        p = Path(f)
        if p.is_file() and p.suffix in {".json", ".jsonl", ".md", ".py"} and p.name != "test_core_engg.py":
            for m in REAL_CODE.finditer(p.read_text(errors="ignore")):
                hits.append((p.name, m.group()))
    assert not hits, hits[:10]
