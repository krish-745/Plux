"""R8 parity: the graph the planner gets from Postgres (prototype/api/pg_graph.py) equals the graph.json stream 4 builds.

Compares, for cse, aids and me: courses, nodes and edges (counts, then every id and every field), the elective slots
against program.json, and 20 sampled prerequisite chains (the transitive `requires` closure of 20 leaf skills).

The plan named graph.json "as built at 00ae118". It has been rebuilt since (synced from stream 4's e05d5a84 at
83d86cae), so this compares with the file in the repo now. Needs the shared Postgres (read only); skips without it.

Differences the tables cannot carry, checked as exactly this and nothing else (see the pg_graph docstring):
- `status` on question, note and goal nodes (not in Postgres);
- `source` on topic nodes (kg_skills has it, kg_topics does not);
- `course_id` of a topic that a ref gives several parents (graph.json keeps the course that defined it).
"""

from __future__ import annotations

import json
import random
import subprocess
from collections import defaultdict
from pathlib import Path

import psycopg
import pytest
from psycopg.rows import dict_row

from prototype.api import pg_graph
from prototype.api.config import ROOT, get_p1_settings

OUT = {"cse": "kg/cs/cse/out/graph.json", "aids": "kg/cs/aids/out/graph.json", "me": "kg/me/me/out/graph.json"}
PROGRAM = {"cse": "kg/cs/cse/program.json", "aids": "kg/cs/aids/program.json", "me": "kg/me/me/program.json"}
MAX_TOPIC_COURSE_DIFFS = 5  # observed: 3 (cse), a topic with several parents


@pytest.fixture(scope="module")
def conn():
    try:
        c = psycopg.connect(get_p1_settings().database_url, connect_timeout=3, row_factory=dict_row)
    except Exception:
        pytest.skip("Postgres not running (prototype/up.sh)")
    if not c.execute("SELECT EXISTS (SELECT 1 FROM kg_nodes) AS x").fetchone()["x"]:
        pytest.skip("kg_* tables are empty")
    yield c
    c.rollback()
    c.close()


def _disk(prog: str) -> dict:
    return json.loads((ROOT / OUT[prog]).read_text(encoding="utf-8"))


def _closure(edges: list[dict], start: str) -> set[str]:
    req = defaultdict(set)
    for e in edges:
        if e["type"] == "requires":
            req[e["from"]].add(e["to"])
    seen, stack = set(), [start]
    while stack:
        for r in req.get(stack.pop(), ()):
            if r not in seen:
                seen.add(r)
                stack.append(r)
    return seen


@pytest.mark.parametrize("prog", ["cse", "aids", "me"])
def test_adapter_matches_graph_json(conn, prog):
    disk, pg = _disk(prog), pg_graph.load(prog, conn)
    print(f"\n{prog}: courses {len(disk['courses'])}/{len(pg['courses'])}, nodes {len(disk['nodes'])}/{len(pg['nodes'])}, "
          f"edges {len(disk['edges'])}/{len(pg['edges'])} (graph.json / Postgres)")
    assert set(pg) == set(disk) == {"program", "courses", "nodes", "edges"}
    assert pg["program"] == disk["program"]
    assert len(pg["courses"]) == len(disk["courses"])
    assert len(pg["nodes"]) == len(disk["nodes"])
    assert len(pg["edges"]) == len(disk["edges"])

    # courses, field for field
    assert {c["course_id"]: c for c in pg["courses"]} == {c["course_id"]: c for c in disk["courses"]}

    # nodes: same ids, same fields, but for the three known gaps
    a, b = {n["id"]: n for n in disk["nodes"]}, {n["id"]: n for n in pg["nodes"]}
    assert set(a) == set(b)
    other, topic_course = [], []
    for i, n in a.items():
        for k in set(n) | set(b[i]):
            if n.get(k) == b[i].get(k):
                continue
            is_topic = "type" not in n and not n["is_leaf"]
            if k == "status" and n.get("type") in ("question", "note", "goal") and k not in b[i]:
                continue
            if k == "source" and is_topic and b[i].get(k) is None:
                continue
            if k == "course_id" and is_topic:
                topic_course.append(i)
                continue
            other.append((i, k, n.get(k), b[i].get(k)))
    assert not other, other[:5]
    assert len(topic_course) <= MAX_TOPIC_COURSE_DIFFS, topic_course

    # edges: same (from, type, to), same weight
    ea = {(e["from"], e["type"], e["to"]): e.get("w") for e in disk["edges"]}
    eb = {(e["from"], e["type"], e["to"]): e.get("w") for e in pg["edges"]}
    assert set(ea) == set(eb)
    assert ea == eb
    assert all(set(e) <= {"from", "to", "type", "w"} for e in pg["edges"])


@pytest.mark.parametrize("prog", ["cse", "aids", "me"])
def test_the_planner_seed_is_identical_in_content_and_order(conn, prog):
    """What the planner actually consumes: realdata.build_seed over both graphs, byte for byte (key and list order
    included, since ties in the planner follow dict order), and the card-to-leaf map. A count-and-set match missed
    that goal targets came out in another order, which moved the E1 numbers."""
    from experiments.prototype_1_3 import realdata as R

    disk, pg = _disk(prog), pg_graph.load(prog, conn)
    cards = R.load_cards()
    prog_json = json.loads((ROOT / PROGRAM[prog]).read_text(encoding="utf-8")).get("electives", {})
    slots = {code: slot for slot, codes in prog_json.items() for code in codes}
    sa = R.build_seed(disk, cards, "kg", slots=slots)
    sb = R.build_seed(pg, cards, "kg", slots=pg_graph.elective_slots(prog, conn))
    for k in sa:
        assert json.dumps(sa[k]) == json.dumps(sb[k]), f"seed part {k!r} differs"
    assert json.dumps(R.card_leaves(cards, R.GraphIndex(disk))) == json.dumps(R.card_leaves(cards, R.GraphIndex(pg)))
    # the order of the edge groups the seed reads one by one
    for t in ("part_of", "requires", "needs"):
        a = [(e["from"], e["to"]) for e in disk["edges"] if e["type"] == t]
        b = [(e["from"], e["to"]) for e in pg["edges"] if e["type"] == t]
        if t == "needs":  # the order of the goals themselves is goals.json's and is not in Postgres; each goal's order is
            a, b = sorted(a, key=lambda x: x[0]), sorted(b, key=lambda x: x[0])  # (stable sort keeps the inner order)
        assert a == b, t


@pytest.mark.parametrize("prog", ["cse", "aids", "me"])
def test_twenty_sampled_prerequisite_chains_match(conn, prog):
    disk, pg = _disk(prog), pg_graph.load(prog, conn)
    with_req = sorted({e["from"] for e in disk["edges"] if e["type"] == "requires"})
    sample = random.Random(15).sample(with_req, 20)
    longest = 0
    for leaf in sample:
        want = _closure(disk["edges"], leaf)
        assert _closure(pg["edges"], leaf) == want, leaf
        longest = max(longest, len(want))
    assert longest > 1, "the sample should include a real chain"


@pytest.mark.parametrize("prog", ["cse", "aids", "me"])
def test_elective_slots_match_program_json(conn, prog):
    electives = json.loads((ROOT / PROGRAM[prog]).read_text(encoding="utf-8")).get("electives", {})
    want = {code: slot for slot, codes in electives.items() for code in codes}
    assert want
    assert pg_graph.elective_slots(prog, conn) == want


def test_graph_json_was_rebuilt_since_00ae118():
    """Not a gate: records whether the parity above ran against a rebuilt file (it did, at 83d86cae)."""
    try:
        old = subprocess.run(["git", "show", "00ae118:" + OUT["cse"]], cwd=ROOT, capture_output=True, check=True).stdout
    except Exception:
        pytest.skip("00ae118 is not in this clone")
    now = (ROOT / OUT["cse"]).read_bytes()
    print(f"\ngraph.json cse: {len(old)} bytes at 00ae118, {len(now)} now; rebuilt since: {old != now}")
