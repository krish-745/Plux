import json

from evals import kb_gold

H = "a" * 64


def _write(tmp_path, rows):
    p = tmp_path / "q.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return p


def test_missing_file_skips(tmp_path):
    fails, _ = kb_gold.check(tmp_path / "none.jsonl")
    assert fails is None


def test_good_rows_pass(tmp_path):
    rows = [{"kind": "topic", "query": "avl", "expect": {"sha256": H, "page": 2}, "review": "checked"},
            {"kind": "multi_page", "query": "two", "expect": {"pages": [[H, 1]]}, "review": "checked"}]
    fails, s = kb_gold.check(_write(tmp_path, rows))
    assert fails == [] and s["scored_by_retrieval_eval"] == 1 and s["need_scorer"] == 1


def test_bad_rows_fail(tmp_path):
    rows = [{"kind": "topic", "query": "x", "expect": {"sha256": "nope"}, "review": "seeded"},
            {"kind": "topic", "query": "X", "expect": {"sha256": H, "page": 1}, "review": "checked"},
            {"kind": "mystery", "query": "y", "expect": {}}]
    fails, _ = kb_gold.check(_write(tmp_path, rows))
    text = " ".join(fails)
    for want in ("expect.page", "not a sha256", "seeded", "same query", "unknown kind"):
        assert want in text
