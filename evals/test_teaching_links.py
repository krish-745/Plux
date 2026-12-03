import json

import pytest

from evals.teaching_links import evaluate, sample, score
from evals.teaching_reverse import Prompt, build_index, candidate, match_page, tokens
from kg import release
from kg.teaching_links import Corpus, links_for_item


def row(item, source, provenance="internal", *, candidate=False):
    return {"item_id": item, "graph": "cs", "item_source": "pyq", "source_id": source, "source_kind": "note",
            "provenance": provenance, "confidence": 1.0, "skill_ids": ["skill"], "passage_id": None,
            "page": None, "role": "origin_candidate" if candidate else "teach",
            "review_state": "candidate" if candidate else "auto"}


def test_coverage_prefers_internal_and_excludes_candidates():
    items = [("a", "cs", "pyq"), ("b", "cs", "pyq"), ("c", "me", "pyq")]
    rows = [row("a", "external", "external_by_skill"), row("a", "internal"),
            row("b", "origin", "external_by_search", candidate=True)]
    coverage, missing = evaluate(items, rows)
    assert coverage[0]["share"] == 0.5
    assert coverage[0]["internal"] == 1
    assert coverage[0]["external_by_skill"] == 0
    assert [entry["item_id"] for entry in missing] == ["b", "c"]
    assert sample(items, rows)[0]["source_id"] == "internal"


def test_stratified_sample_is_repeatable_and_judge_fails_closed():
    items = [(str(n), "cs" if n < 60 else "me", "pyq") for n in range(61)]
    rows = [row(str(n), "note") for n in range(61)]
    picked = sample(items, rows)
    assert len(picked) == 50
    assert picked == sample(reversed(items), reversed(rows))
    assert any(r["item_id"] == "60" for r in picked)
    labels = [dict(r, teaches=True) for r in picked]
    assert score(picked, labels, 0.9)["pass"]
    assert not score(picked, labels[1:], 0.9)["pass"]
    with pytest.raises(ValueError, match="duplicate"):
        score(picked, labels + labels[:1], 0.9)


def test_linker_uses_teaching_licence_and_graph_rules(tmp_path):
    def table(graph, table, rows):
        folder = tmp_path / graph
        folder.mkdir(exist_ok=True)
        (folder / f"kg_{table}.json").write_text(json.dumps(rows), encoding="utf-8")

    def question(item):
        return {"id": item, "kind": "question", "source": "derived"}

    def note(item):
        return {"id": item, "name": item, "note_text": "A reference note", "pages": [2]}

    def resource(item, role, licence):
        return {"id": item, "name": item, "role": role, "licence": licence, "sha256": item,
                "url": f"https://example.org/{item}", "attribution": "Source attribution"}

    def edge(src, dst, kind):
        return {"src": src, "dst": dst, "type": kind, "w": 1}

    table("cs", "questions", [question(item) for item in ("direct", "shared", "external", "uncovered")])
    table("cs", "notes", [note("z_direct"), note("a_other")])
    table("cs", "resources", [resource("a_practice", "practice", "CC-BY-4.0"),
                              resource("a_private", "teach", "proprietary"),
                              resource("a_nc", "teach", "CC-BY-NC-SA-4.0"),
                              resource("z_open", "teach", "CC-BY-4.0")])
    table("cs", "edges", [
        edge("direct", "skill0", "tests"), edge("direct", "z_direct", "derived_from"),
        edge("a_other", "skill0", "covers"), edge("shared", "skill1", "tests"),
        edge("external", "skill2", "tests"), edge("uncovered", "skill3", "tests"),
        *(edge(item, "skill2", "covers") for item in ("a_practice", "a_private", "a_nc", "z_open")),
    ])
    table("common", "notes", [note("common_note")])
    table("common", "edges", [edge("common_note", "skill1", "covers")])
    table("econ", "notes", [note("econ_note")])
    table("econ", "edges", [edge("econ_note", "skill3", "covers")])
    corpus = Corpus(tmp_path, graph_root=tmp_path)
    assert corpus.teaching_row("direct")["source_id"] == "z_direct"
    assert corpus.teaching_row("shared")["source_id"] == "common_note"
    assert corpus.teaching_row("external")["source_id"] == "z_open"
    assert corpus.teaching_row("uncovered") is None
    assert corpus.teaching_row("uncovered", lambda item, graph, skills: (item, graph, skills)) == (
        "uncovered", "cs", {"skill3"},
    )

    valid = corpus.teaching_row("shared")
    rejected = [dict(valid, role="origin_candidate", review_state="candidate"),
                dict(valid, role="worked_solution", review_state="candidate"),
                dict(valid, review_state="rejected"), dict(valid, graph="econ")]
    (tmp_path / "cs" / "teaching_sources.jsonl").write_text(
        "\n".join(json.dumps(row) for row in [*rejected, valid]) + "\n", encoding="utf-8",
    )
    assert links_for_item("cs", "shared", tmp_path) == [valid]
    assert links_for_item("cs", "unknown", tmp_path) == []


def test_reverse_matching_uses_exact_local_spans_and_candidate_role():
    full = "Five ordinary blocks carry weights numbered one through five before the final test starts today"
    prompt = Prompt("q", "cs", "pyq", ("weights",), tuple(tokens(full)), ("answer_key",))
    prompts = {"q": prompt}
    index = build_index(prompts)
    assert match_page("prefix " + full + " suffix", prompts, index) == {"q": len(prompt.words)}
    assert match_page(full[:30], prompts, index) == {}
    row = candidate(prompt, {"doc_id": "id", "sha256": "sha", "title": "Synthetic source",
                             "attribution": "Synthetic attribution", "url": "", "licence_id": "CC-BY-4.0",
                             "status": "ship"}, 2, len(prompt.words))
    assert row["review_state"] == "candidate"
    assert row["role"] == "origin_candidate"
    assert row["page"] == 2
    assert score([], [], 0.8)["pass"] is False


def test_api_joins_public_citations_by_served_question_id(monkeypatch):
    from prototype.api import kg_read

    monkeypatch.setattr(kg_read, "_ROWS", {"q": {"graph": "cs"}})
    citation = {"source_id": "note", "title": "Topic", "provenance": "internal",
                "confidence": 0.7, "page": 2, "url": None, "licence": "institute"}

    def sources(graph, item):
        assert (graph, item) == ("cs", "q")
        return [dict(citation, span=None, role="teach", item_id=item)]

    monkeypatch.setattr(kg_read, "links_for_item", sources)
    assert kg_read.teaching_sources("quiz_q__skill") == [citation]
    assert kg_read.teaching_sources("held") is None


def test_bank_hash_includes_teaching_rows(tmp_path):
    folder = tmp_path / "cs"
    folder.mkdir()
    path = folder / "teaching_sources.jsonl"
    path.write_text("{}\n", encoding="utf-8")
    baseline = release.bank_sha(["cs"], tmp_path)
    path.write_text('{"item_id":"q"}\n', encoding="utf-8")
    assert release.bank_sha(["cs"], tmp_path) != baseline
