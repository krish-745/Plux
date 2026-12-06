import json

import pytest

from evals.teaching_links import evaluate, sample, score
from evals.teaching_reverse import Prompt, build_index, candidate, match_page, tokens
from kg import release
from kg.teaching_links import (ChunkSearch, Corpus, bind_teaching_digest, check_bank_membership, links_for_item,
                               teaching_sources_sha)


def row(item, source, provenance="internal", *, candidate=False):
    return {"item_id": item, "graph": "cs", "item_source": "pyq", "source_id": source, "source_kind": "note",
            "provenance": provenance, "confidence": 1.0, "skill_ids": ["skill"], "passage_id": None,
            "page": None, "role": "origin_candidate" if candidate else "teach",
            "review_state": "candidate" if candidate else "auto"}


def write_rows(path, rows):
    body = ",\n".join(json.dumps(value, ensure_ascii=False, sort_keys=True) for value in rows)
    path.write_text(f"[\n{body}\n]\n" if rows else "[]\n", encoding="utf-8")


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
    write_rows(tmp_path / "cs" / "teaching_sources.json", [*rejected, valid])
    assert links_for_item("cs", "shared", tmp_path) == [valid]
    assert links_for_item("cs", "unknown", tmp_path) == []


def test_chunk_fallback_requires_published_source_skill_scope_and_text_match(tmp_path):
    seed = tmp_path / "seed"
    cs = seed / "cs"
    cs.mkdir(parents=True)
    digest = "a" * 64
    for name, rows in {
        "documents": [{"sha256": digest}],
        "kg_questions": [
            {"id": "direct", "kind": "question", "question_text": "Bayesian posterior likelihood probability"},
            {"id": "fallback", "kind": "question", "question_text": "Bayesian posterior likelihood probability"},
            {"id": "no_match", "kind": "question", "question_text": "Bread sourdough fermentation starter"},
        ],
        "kg_resources": [{"id": "resource", "name": "Probability", "role": "teach", "sha256": digest,
                          "licence": "CC-BY-4.0"}],
        "kg_edges": [
            {"src": "resource", "dst": "probability", "type": "covers", "w": 1},
            {"src": "direct", "dst": "probability", "type": "tests", "w": 1},
            {"src": "fallback", "dst": "bayesian", "type": "tests", "w": 1},
            {"src": "no_match", "dst": "bayesian", "type": "tests", "w": 1},
        ],
    }.items():
        (cs / f"{name}.json").write_text(json.dumps(rows), encoding="utf-8")
    ext = tmp_path / "cs" / "ext"
    ext.mkdir(parents=True)
    source = {"id": "xsrc_example", "sha256": digest, "status": "ship", "licence_id": "CC-BY-4.0",
              "archive_path": "probability.pdf"}
    (ext / "sources.json").write_text(json.dumps([source]), encoding="utf-8")
    chunk = {"id": "chunk", "graph": "cs", "kind": "ext_chunk", "provenance": "external",
             "source_id": source["id"], "source_sha256": digest, "source_title": "Probability",
             "doc_type": "chapter", "status": "ship", "licence": source["licence_id"],
             "archive_path": source["archive_path"], "skill_ids": ["probability", "bayesian"],
             "text": "Use the likelihood and prior probability to derive a Bayesian posterior.", "pages": [2],
             "citation": "Probability, p. 2"}
    path = tmp_path / "cs.jsonl"
    variants = [dict(chunk, id="restricted", licence="internal_only"), dict(chunk, id="solution", doc_type="exam_solution"),
                dict(chunk, id="out_of_scope", graph="design"), dict(chunk, id="unpublished", source_sha256="b" * 64)]
    corpus = Corpus(seed, graph_root=tmp_path)
    path.write_text("".join(json.dumps(row) + "\n" for row in variants), encoding="utf-8")
    assert corpus.teaching_row("fallback", ChunkSearch(corpus, tmp_path)) is None
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(chunk) + "\n")
    search = ChunkSearch(corpus, tmp_path)
    direct = corpus.teaching_row("direct", search)
    fallback = corpus.teaching_row("fallback", search)
    assert direct["provenance"] == "external_by_skill"
    assert fallback["provenance"] == "external_by_search" and fallback["review_state"] == "auto"
    assert fallback["confidence"] < direct["confidence"]
    assert (fallback["passage_id"], fallback["page"], fallback["skill_ids"]) == ("chunk", 2, ["bayesian"])
    assert corpus.teaching_row("no_match", search) is None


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


def test_teaching_digest_is_bound_separately_from_the_bank_hash(tmp_path):
    folder = tmp_path / "cs"
    folder.mkdir()
    path = folder / "teaching_sources.json"
    write_rows(path, [{"item_id": "before"}])
    bank = release.bank_sha(["cs"], tmp_path)
    baseline = teaching_sources_sha(["cs"], tmp_path)
    write_rows(path, [{"item_id": "q"}])
    assert release.bank_sha(["cs"], tmp_path) == bank
    manifest = tmp_path / "bank.json"
    manifest.write_text(json.dumps({"bank_sha": bank, "version": 56}), encoding="utf-8")
    assert bind_teaching_digest(manifest, tmp_path)
    saved = json.loads(manifest.read_text(encoding="utf-8"))
    assert saved["bank_sha"] == bank and saved["version"] == 56
    assert saved["teaching_sources_sha"] == teaching_sources_sha(["cs"], tmp_path) != baseline


def test_packaged_bank_keeps_v55_served_ids():
    check_bank_membership()
    version, path = release.latest()
    manifest = json.loads(path.read_text(encoding="utf-8"))
    graphs = sorted(p.name for p in release.SEED.iterdir() if p.is_dir())
    assert manifest["version"] == f"bank v{version}"
    assert manifest["bank_sha"] == release.bank_sha(graphs)
    assert manifest["teaching_sources_sha"] == teaching_sources_sha(graphs)


def test_membership_guard_fails_when_item_moves_graphs(tmp_path, monkeypatch):
    required = tmp_path / "required.json"
    required.write_text(json.dumps({"required_by_graph": {"cs": ["q", "blocked"]}}), encoding="utf-8")
    monkeypatch.setattr(release, "serving_quarantine", lambda: {"blocked"})
    rows = [{"id": "q", "kind": "question"}]
    monkeypatch.setattr(release, "read", lambda graph, name, seed: rows if graph == "econ" else [])
    with pytest.raises(ValueError, match="cs missing 1"):
        check_bank_membership(tmp_path, required)
