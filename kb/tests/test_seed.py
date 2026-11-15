"""kg/cs/seed/kg.seed.gz: the whole CSE graph in one file (kg/load_pg.py export_seed and load_seed).

- It is anonymous: no private term (.anonymity-local, substring match like scripts/anonymity-check.sh, which skips this
  binary file), no real course code, no email.
- It is fresh: its row counts match what the current kg/ JSON loads, so a seed not re-exported after a change fails.
- It loads into an empty database, refuses a second load, and reloads with reset (test database kb_test, tests/conftest.py; skipped when down).
"""
import gzip
import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SEED = REPO / "kg" / "cs" / "seed" / "kg.seed.gz"  # the CSE graph (D014)
sys.path.insert(0, str(REPO / "kg"))

pytestmark = pytest.mark.skipif(not SEED.exists(), reason="no seed exported")


def seed_text():
    return gzip.decompress(SEED.read_bytes()).decode("utf-8")


def test_seed_is_anonymous():
    text = seed_text()
    local = REPO / ".anonymity-local"
    if local.exists():
        terms = [t.strip() for t in local.read_text(encoding="utf-8").splitlines() if t.strip() and not t.startswith("#")]
        hits = [i for i, t in enumerate(terms) if t.lower() in text.lower()]
        assert not hits, f"private terms (by line number in .anonymity-local) found in the seed: {hits}"
    from build import REAL_CODE
    assert not REAL_CODE.search(text), "a real course code is in the seed"
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), "an email address is in the seed"


def json_counts():
    from build import build, load_items
    from load_pg import rows
    kg = REPO / "kg" / "cs"
    courses = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(kg.glob("*/courses/*.json"))]
    graph, _, _, errors = build(courses)
    assert not errors
    programs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(kg.glob("*/program.json"))]
    sources, qfiles, nfiles = load_items()
    goals = json.loads((kg / "goals.json").read_text(encoding="utf-8")) if (kg / "goals.json").exists() else []
    d = rows(courses, graph, programs, sources, qfiles, nfiles, goals)
    return {"kg_nodes": len(d["nodes"]), "kg_edges": len(d["edges"]), "kg_skills": len(d["skills"]),
            "kg_questions": len(d["questions"]), "kg_notes": len(d["notes"]), "kg_goals": len(d["goals"])}


def seed_counts():
    counts, table = {}, None
    for line in seed_text().splitlines():
        if line.startswith("\\. "):
            table = line.split()[1]
            counts[table] = 0
        else:
            counts[table] += 1
    return counts


def test_seed_matches_the_json():
    s = seed_counts()
    for table, n in json_counts().items():
        assert s[table] == n, f"{table}: seed has {s[table]}, kg/ JSON has {n}: re-run build.py --load --reset --export-seed"


def test_seed_loads_refuses_and_resets(test_dsn):
    psycopg = pytest.importorskip("psycopg")
    from kb.db import migrate
    from load_pg import load_seed
    c = psycopg.connect(test_dsn)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    counts = load_seed(c)
    for table, n in counts.items():
        got = c.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        assert got == n, (table, got, n)
    assert c.execute("SELECT count(*) FROM kg_nodes").fetchone()[0] == counts["kg_nodes"]
    assert c.execute("SELECT count(*) FROM kg_notes WHERE document_id IS NULL").fetchone()[0] == 0
    assert c.execute("SELECT count(*) FROM kg_question_sources WHERE document_id IS NULL").fetchone()[0] == 0
    assert c.execute("SELECT count(*) FROM kg_questions WHERE question_text IS NOT NULL").fetchone()[0] > 3000
    with pytest.raises(SystemExit):
        load_seed(c)
    c.rollback()
    assert load_seed(c, reset=True)["kg_nodes"] == counts["kg_nodes"]
    c.close()


@pytest.mark.parametrize("graph", ["cs", "founder", "design"])
def test_seed_holds_only_its_graph(graph):
    """Graphs share one database (kb/migrations/007): every node in a graph's seed is tagged with that graph."""
    path = REPO / "kg" / graph / "seed" / "kg.seed.gz"
    lines, table = [], None
    for line in gzip.decompress(path.read_bytes()).decode("utf-8").splitlines():
        if line.startswith("\. "):
            table = line.split()[1]
        elif table == "kg_nodes":
            lines.append(line)
    assert lines and {l.split("\t")[-1] for l in lines} == {graph}
