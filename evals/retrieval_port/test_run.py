from evals.retrieval_port.legacy import audit
from evals.retrieval_port.run import GOLDS, OFFS, T120_BARS, _rows, bars, print_slices, shipped


def test_programme_and_leak_slices_cover_the_default_set(capsys):
    candidate = {"id": "answer", "note": True, "cos": 0.9}
    pos = [{**row, "expect": ["answer"], "pages": [], "cands": [candidate] if row["graph"] != "econ" else []}
           for path in GOLDS for row in _rows(path)]
    neg = [{**row, "cands": [candidate, candidate] if row["id"] == "o45" else []}
           for path in OFFS for row in _rows(path)]
    result = shipped(pos, neg, (0.5, 0.5))
    assert result["on_topic"] == 86
    assert result["off_topic"] == 60
    assert result["leaks"] == ["o45"]
    assert T120_BARS["hits_at_3"] == 72
    assert bars(result, T120_BARS)["missed"] == ["in_pool 76 < 80", "leaks ['o45'] > 0"]
    print_slices(result)
    assert capsys.readouterr().out.splitlines() == [
        "programme_hits_at_3: common 12/12, cs 22/22, design 13/13, econ 0/10, founder 13/13, me 16/16",
        "off_topic_leaks: 1/60",
    ]


def test_legacy_audit_keeps_uncovered_rows_in_the_receipt():
    coverage, ready = audit()
    assert [r["line"] for r in coverage] == list(range(1, 51))
    assert [r["id"] for r in ready] == ["12", "17", "23"]
    assert all(r["skills"] and r["items"] for r in ready)
    assert [r["line"] for r in coverage if r["status"] == "partial_page_coverage"] == [42, 44]
