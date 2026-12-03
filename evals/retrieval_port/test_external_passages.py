"""Offline coverage for T212 extraction, citation scoring, and opt-in retrieval."""

from contextlib import contextmanager
from pathlib import Path
from runpy import run_path

import pytest

from evals.retrieval_port import check_gold
from kb import external_passages as index
from kb import retrieve as kb_retrieve
from prototype.api import retrieval_port, retrieve

extractor = run_path(str(Path(__file__).resolve().parents[2] / "pipeline/ext_extract.py"))


@pytest.fixture
def source():
    return {
        "graph": "design", "source_id": "xsrc_example", "sha256": "a" * 64, "source_title": "Accessible design",
        "archive_path": "handbook.md", "doc_type": "guide", "licence_id": "CC-BY-4.0",
        "status": "ship", "nc": False, "skill_ids": ["design_skill", "contrast"],
        "skill_profiles": {
            "design_skill": {"name": "keyboard navigation"},
            "contrast": {"name": "colour contrast"},
        },
    }


def test_extract_tags_only_matching_chunks(source):
    body = (
        b"# Keyboard navigation\nKeyboard navigation needs a visible focus indicator and a logical order.\n"
        b"# A different topic\nThis paragraph discusses schedules, budgets, milestones, and other reporting details.\n"
    )
    [row] = extractor["passage_rows"](source, body, ".md", "unused")
    index.validate(row, "design")
    assert row["pages"] == []
    assert row["skill_ids"] == ["design_skill"]
    assert row["citation"] == "Accessible design, Keyboard navigation"


@pytest.mark.parametrize("fields", [{"status": "link"}, {"doc_type": "exam_solution"},
                                   {"source_title": "Assignment 7"}])
def test_extract_never_reads_or_stores_ineligible_text(source, fields):
    assert list(extractor["passage_rows"](source | fields, b"unused", ".pdf", "/nonexistent")) == []


def test_sql_boundary_rejects_internal_and_non_teaching_rows(source):
    text = b"Keyboard navigation needs a visible focus indicator and a logical order."
    [row] = extractor["passage_rows"](source, text, ".md", "unused")
    for change in ({"status": "link"}, {"licence": "internal_only"}, {"licence": "link_only"}, {"doc_type": "pset"},
                   {"archive_path": "handbook.pdf"}, {"nc": True}, {"graph": "founder"}):
        with pytest.raises(ValueError):
            index.validate(row | change, "design")
    index.validate(row | {"licence": "internal_only", "status": "internal"}, "design")


def test_external_query_uses_published_skill_edges_and_visible_graphs(monkeypatch):
    class Cursor:
        def execute(self, sql, args):
            assert "d.sha256 = p.source_sha256" in sql
            assert "e.dst = ANY(p.skill_ids)" in sql
            assert "e.type = 'covers'" in sql
            assert "NOT IN ('link_only', 'internal_only', 'proprietary')" in sql
            assert "p.passage->>'source_review' = 'approved'" in sql
            assert args == {"q": "target | contrast", "graphs": ["cs", "common"], "skills": ["s1"],
                            "k": 2, "approved": True}

        def fetchall(self):
            return [{"passage": {"skill_ids": ["s1", "s2"], "url": "https://example.org"},
                     "skills": ["s1"], "rank": 0.25, "public_url": False}]

    @contextmanager
    def cursor():
        yield Cursor()

    monkeypatch.setattr(kb_retrieve.db, "cursor", cursor)
    assert kb_retrieve.passages("cs", "target contrast", skills=["s1"], k=2,
                                external_only=True, approved_only=True) == [
        {"skill_ids": ["s1"], "rank": 0.25, "url": None}
    ]


def test_public_port_preserves_legacy_callers_and_external_citations(monkeypatch):
    external = {"id": "x_xsrc_example_p2_1", "text": "A cited page.", "graph": "design", "kind": "ext_chunk",
                "note_id": None,
                "source_id": "xsrc_example", "pages": [2], "skill_ids": ["design_skill"]}
    monkeypatch.setattr(retrieve, "graphs_for", lambda _: ["design"])
    monkeypatch.setenv("RETRIEVAL", "kb")
    monkeypatch.setattr(retrieval_port, "_kb_passages", lambda *args: [{"id": "n_original"}])

    approved = []

    def search(graphs, query, *, k, qv, external_only, approved_only):
        assert graphs == ["design"] and query == "keyboard" and k == 5 and qv is False and external_only
        approved.append(approved_only)
        return [external]

    monkeypatch.setattr(kb_retrieve, "passages", search)
    assert retrieval_port.passages({}, "keyboard") == [{"id": "n_original"}]
    monkeypatch.delenv("EXTERNAL_PASSAGE_APPROVED_ONLY", raising=False)
    assert retrieval_port.passages({}, "keyboard", include_external=True) == [external]
    monkeypatch.setenv("EXTERNAL_PASSAGE_APPROVED_ONLY", "true")
    assert retrieval_port.passages({}, "keyboard", include_external=True) == [external]
    assert approved == [False, True]
    assert check_gold.external_hit(external, "xsrc_example", [2], ["design_skill"])
    assert not check_gold.external_hit(external, "xsrc_example", [3], ["design_skill"])
    assert not check_gold.external_hit(external, "xsrc_example", [2], ["wrong_skill"])


def test_external_only_checks_the_dedicated_gold_file(monkeypatch):
    rows = check_gold._rows(check_gold.GOLD_EXTERNAL)
    assert rows
    expected = {}
    for _, row, _ in rows:
        assert row is not None and row.get("source_id")
        expected[(row["graph"], row["query"])] = row

    def search(graphs, query, *, k):
        assert k == 5
        [graph] = graphs
        row = expected.pop((graph, query))
        return [{"source_id": row["source_id"], "pages": row["pages"], "skill_ids": row["skills"]}]

    monkeypatch.setattr(retrieval_port, "external_passages", search)
    assert check_gold.main(["--external-only"]) == 0
    assert not expected
