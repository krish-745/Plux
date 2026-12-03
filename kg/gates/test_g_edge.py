import csv
import json

from kg.gates import g_edge


def test_sample_is_stable_and_direct():
    a, b = g_edge.sample("cse"), g_edge.sample("cse")
    assert a == b and len(a) == g_edge.N and len({r["edge"] for r in a}) == g_edge.N
    g = json.loads((g_edge.KG / "cs/cse/out/graph.json").read_text(encoding="utf-8"))
    req = {(e["from"], e["to"]) for e in g["edges"] if e["type"] == "requires"}
    assert all((r["from"], r["to"]) in req for r in a)


def test_sheets_match_the_sample_and_carry_verdicts():
    for prog in g_edge.PROGRAMMES:
        rows = g_edge.read(prog)
        assert [r["edge"] for r in rows] == [r["edge"] for r in g_edge.sample(prog)]
        assert all(r["verdict"] in ("y", "n", "") for r in rows)
        assert all(r["note"] for r in rows if r["verdict"] == "n")


def test_tally_bar():
    rows = [{"verdict": "y"}] * 45 + [{"verdict": "n"}] * 5
    assert g_edge.tally(rows)["status"] == "pass"
    assert g_edge.tally([{"verdict": "y"}] * 44 + [{"verdict": "n"}] * 6)["status"] == "fail"
    assert g_edge.tally([{"verdict": "y"}] * 40 + [{"verdict": ""}] * 10)["status"] == "open"
