"""The retrieval gold files, checked without a database (evals/retrieval_port/README.md). The id checks against the
graph need the compose db: `python -m evals.retrieval_port.check_gold` and the `retrieval_port` suite run those."""

import json

import pytest

from evals.retrieval_port import check_gold, run
from prototype.api import retrieve

TAGS = {"plain", "hinglish", "short", "typo", "exam", "multi"}


def _rows(files):
    return [(f.name, n, row) for f in files if f.exists() for n, row, _ in check_gold._rows(f)]


def test_the_default_gold_set_is_the_four_files():
    assert [f.name for f in run.GOLDS] == ["retrieval_gold_extra.jsonl", "gold_v2.jsonl"]
    assert [f.name for f in run.OFFS] == ["offtopic.jsonl", "offtopic_v2.jsonl"]
    assert all(f.exists() for f in run.GOLDS + run.OFFS)


@pytest.mark.parametrize("files,on", [(run.GOLDS, True), (run.OFFS, False)])
def test_rows_parse_with_known_fields_and_graphs(files, on):
    for name, n, row in _rows(files):
        assert row is not None, f"{name}:{n} is not a JSON object"
        assert not set(row) - (check_gold.ON_KEYS if on else check_gold.OFF_KEYS), f"{name}:{n}"
        assert row["graph"] in retrieve.GRAPHS, f"{name}:{n}"
        assert row["query"].strip(), f"{name}:{n}"
        if on:
            assert row.get("skills"), f"{name}:{n}"
            assert row.get("notes") or row.get("resources"), f"{name}:{n}"
            assert row.get("review", "draft") in ("draft", "checked"), f"{name}:{n}"
            assert row.get("review") != "checked" or row.get("reviewed_by"), f"{name}:{n}"


def test_ids_and_queries_are_unique_across_every_file():
    rows = _rows(run.GOLDS + run.OFFS)
    ids = [r["id"] for _, _, r in rows]
    queries = [" ".join(r["query"].lower().split()) for _, _, r in rows]
    assert len(ids) == len(set(ids))
    assert len(queries) == len(set(queries))


def test_new_rows_use_the_agreed_tags():
    for name, n, row in _rows([run.GOLDS[1]]):
        assert row.get("tags") and set(row["tags"]) <= TAGS, f"{name}:{n} {row.get('tags')}"


def test_no_row_holds_a_real_code_an_email_or_a_private_term():
    terms, real = check_gold.private_terms(), check_gold._real_code()
    for name, n, row in _rows(run.GOLDS + run.OFFS):
        text = " ".join(str(row.get(k) or "") for k in ("query", "why", "written_by", "reviewed_by"))
        assert not check_gold._anonymity(text, terms, real), f"{name}:{n}"


def test_bars_name_what_fell_short():
    ok = {"hits_at_3": 69, "in_pool": 80, "leaks": ["o45"]}
    assert run.bars(ok)["pass"]
    bad = run.bars({"hits_at_3": 60, "in_pool": 80, "leaks": ["o01", "o45"]})
    assert not bad["pass"]
    assert [m.split()[0] for m in bad["missed"]] == ["hits_at_3", "leaks"]


def test_review_counts_and_shipped_numbers_from_stored_candidates():
    pos = [{"id": "a", "graph": "cs", "expect": ["n1"], "review": "checked", "pages": [3],
            "cands": [{"id": "n1", "note": True, "cos": 0.6, "pages": [3]}]},
           {"id": "b", "graph": "cs", "expect": ["r9"], "review": "draft", "pages": [],
            "cands": [{"id": "r1", "note": False, "cos": 0.7, "pages": []}]}]
    neg = [{"id": "o", "graph": "cs", "cands": [{"id": "r2", "note": False, "cos": 0.58, "pages": []}]}]
    assert run.review_counts(pos) == {"checked": 1, "draft": 1}
    s = run.shipped(pos, neg, (0.43, 0.59))
    assert (s["hits_at_3"], s["in_pool"], s["leaks"], s["pages_right"]) == (1, 1, [], "1/1")
    assert run.shipped(pos, neg, (0.43, 0.52))["leaks"] == ["o"]


def test_tracing_off_sends_nothing(monkeypatch):
    from evals import tracing

    monkeypatch.setattr(tracing, "client", lambda: None)
    report = {"model": "m", "chosen": {"note": 0.4, "link": 0.5}, "shipped": None, "bars": None}
    run.trace(report, [], [], None)  # no keys: a no-op, no import of langfuse, no error


def test_the_gold_files_stay_plain_json_lines():
    for f in run.GOLDS + run.OFFS:
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                assert isinstance(json.loads(line), dict)
