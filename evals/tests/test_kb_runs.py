import json
from types import SimpleNamespace

import pytest

from evals import kb_runs

A, B = "a" * 64, "b" * 64
ROWS = [
    {"kind": "topic", "query": "avl", "expect": {"sha256": A, "page": 2, "alt_pages": [[B, 7]]}, "review": "checked"},
    {"kind": "rule", "query": "attendance", "expect": {"sha256_any": [B], "page": 1}, "review": "checked"},
    {"kind": "course_fact", "query": "credits", "expect": {"course_code": "CS1", "credits": "3"}, "review": "checked"},
    {"kind": "multi_page", "query": "two", "expect": {"pages": [[A, 1]]}, "review": "checked"},
]


def test_items_keep_scorable_rows_only_and_ids_are_stable():
    its = kb_runs.items(ROWS)
    assert [i["input"]["kind"] for i in its] == ["topic", "rule", "course_fact"]
    assert its[0]["id"] == kb_runs.items(ROWS)[0]["id"]
    assert "text" not in json.dumps(its)


@pytest.mark.parametrize("kind,expect,out,want", [
    ("topic", ROWS[0]["expect"], [[A, 2]], 1.0),
    ("topic", ROWS[0]["expect"], [[B, 7]], 1.0),          # alt page counts
    ("topic", ROWS[0]["expect"], [[A, 3]] * 5 + [[A, 2]], 0.0),  # rank 6 misses
    ("rule", ROWS[1]["expect"], [[B, 9]], 1.0),
    ("course_fact", ROWS[2]["expect"], 3, 1.0),
    ("course_fact", ROWS[2]["expect"], None, 0.0),
    ("multi_page", ROWS[3]["expect"], [[A, 1]], None),
])
def test_recall_at_5(kind, expect, out, want):
    assert kb_runs.recall_at_5(kind, expect, out) == want


class FakeDataset:
    """Runs task and evaluators the way Langfuse's run_experiment does."""

    def __init__(self, its):
        self.its = [SimpleNamespace(**i) for i in its]

    def run_experiment(self, *, task, evaluators, run_evaluators, **_):
        results = []
        for it in self.its:
            out = task(item=it)
            evs = []
            for ev in evaluators:
                r = ev(input=it.input, output=out, expected_output=it.expected_output)
                evs += r if isinstance(r, list) else [r]
            results.append(SimpleNamespace(evaluations=evs))
        return SimpleNamespace(run_evaluations=[e(item_results=results) for e in run_evaluators])


class FakeLf:
    def __init__(self):
        self.items = []

    def create_dataset(self, **_):
        pass

    def create_dataset_item(self, **kw):
        self.items.append(kw)

    def get_dataset(self, name):
        return FakeDataset(self.items)


def test_upload_then_two_modes_compare_on_the_same_items():
    lf = FakeLf()
    assert kb_runs.upload(lf, ROWS) == 3
    good = lambda q, mode, k: [(A, 2), (B, 1)]
    bad = lambda q, mode, k: [(A, 99)]
    fact = lambda code: "3"
    m_good = kb_runs.run_mode(lf, "hybrid", good, fact).run_evaluations[0]
    m_bad = kb_runs.run_mode(lf, "sparse", bad, fact).run_evaluations[0]
    assert (m_good.name, m_good.value) == ("recall_at_5_mean", 1.0)
    assert m_bad.value == round(1 / 3, 3)  # only the course fact


def test_ocr_rows_never_carry_text():
    rows = kb_runs._ocr_rows([{"id": "p1", "stratum": "x", "word_f1": 0.9, "cer": 0.1, "text": "secret"}])
    assert rows == [{"id": "p1", "stratum": "x", "word_f1": 0.9, "cer": 0.1}]


def test_cli_is_safe_with_tracing_off(monkeypatch, capsys):
    monkeypatch.setattr(kb_runs.tracing, "client", lambda: None)
    assert kb_runs.main(["upload"]) == 0
    assert kb_runs.main([]) == 0
