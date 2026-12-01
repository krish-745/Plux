import json

from kg.paper_signals import Item, Paper, exam_skill_marks, exam_topics, paper_badge


def test_badge_counts_each_paper_once_and_respects_course():
    papers = [
        Paper("p1", "A", "MSE", 2022, (Item("q1", 2, 10, (("s", 1), ("s", .5))), Item("q2", 3, 10, (("s", 1),)))),
        Paper("p2", "A", "ESE", 2023, (Item("q3", 2, 10, (("s", 1),)),)),
        Paper("p3", "A", "MSE", 2024, ()),
        Paper("p4", "B", "MSE", 2024, (Item("q4", 2, 10, (("s", 1),)),)),
        Paper("p5", "B", "ESE", 2025, ()),
        Paper("p6", "B", "MSE", 2026, ()),
    ]
    papers.append(papers[0])
    assert paper_badge(papers, "A", "s").data == {"n": 2, "m": 3, "years": [2022, 2023]}
    assert paper_badge(papers, "B", "s").data == {"n": 1, "m": 3, "years": [2024]}


def test_badge_boundaries():
    papers = [Paper(f"p{i}", "A", "MSE", 2020 + i, (Item(f"q{i}", 1, 10, (("s", 1),) if i < 2 else ()),)) for i in range(3)]
    assert paper_badge(papers, "A", "s").state == "ok"
    assert paper_badge(papers[:2], "A", "s").state == "empty"
    assert paper_badge(papers[1:], "A", "s").state == "empty"


def write_graph(root, graph, *, docs, questions, sources, edges, courses=(), topics=(), skills=()):
    folder = root / graph
    folder.mkdir(parents=True)
    for name, rows in {"documents": docs, "kg_questions": questions, "kg_question_sources": sources,
                       "kg_edges": edges, "kg_courses": courses, "kg_topics": topics, "kg_skills": skills}.items():
        (folder / f"{name}.json").write_text(json.dumps(rows), encoding="utf-8")


def test_load_papers_filters_and_merges_graph_copies(tmp_path):
    from kg.paper_signals import load_papers

    doc = {"id": "d1", "sha256": "paper-hash", "course_code": "A"}
    qs = [{"id": q, "source": source} for q, source in [("q1", "pyq"), ("q2", "pyq"), ("q3", "generated"), ("q4", "derived"), ("q5", "pyq")]]
    src = [
        {"question_id": "q1", "sha256": "paper-hash", "exam": "quiz", "year": 2022, "marks": 2, "paper_marks": 20},
        {"question_id": "q1", "sha256": "paper-hash", "exam": "MSE", "year": 2022, "marks": 2, "paper_marks": 20},
        {"question_id": "q2", "sha256": "paper-hash", "exam": "MSE", "year": 2022, "marks": 2, "paper_marks": 20},
        {"question_id": "q1", "sha256": "paper-hash", "exam": "ESE", "year": None, "marks": 2, "paper_marks": 20},
        {"question_id": "q5", "sha256": "paper-hash", "exam": "MSE", "year": None, "marks": 2, "paper_marks": 20},
    ]
    edges = [{"src": q, "dst": "s", "type": "tests", "w": 1} for q in ("q1", "q2", "q3", "q4", "q5")]
    write_graph(tmp_path, "common", docs=[doc], questions=qs, sources=src, edges=edges)
    write_graph(tmp_path, "cs", docs=[doc], questions=qs, sources=src, edges=edges)
    papers = load_papers(tmp_path)
    assert len(papers) == 1
    assert [i.question_id for i in papers[0].items] == ["q1", "q2"]
    assert paper_badge(papers, "A", "s").data == {"n": 1, "m": 1, "years": [2022]}


def test_load_course_topics_walks_part_of_downward(tmp_path):
    from kg.paper_signals import load_course_topics

    write_graph(tmp_path, "cs", docs=[], questions=[], sources=[], edges=[
        {"src": "topic", "dst": "course", "type": "part_of", "w": None},
        {"src": "leaf", "dst": "topic", "type": "part_of", "w": None},
    ], courses=[{"id": "course", "course_code": "A"}], topics=[{"id": "topic", "kind": "topic"}],
       skills=[{"id": "leaf"}])
    assert load_course_topics("A", tmp_path) == {"topic": ("leaf",)}


def test_exam_topics_counts_distinct_papers_and_keeps_empty_topics_sorted():
    papers = [
        Paper("p2", "A", "MSE", 2022, (Item("q1", 1, 10, (("s1", 1), ("s1", .5))), Item("q2", 1, 10, (("s2", 1),)))),
        Paper("p1", "A", "ESE", 2023, (Item("q3", 1, 10, (("s1", 1),)),)),
        Paper("p3", "A", "MSE", 2024, ()),
        Paper("other", "B", "MSE", 2024, (Item("q4", 1, 10, (("s1", 1),)),)),
    ]
    papers.append(papers[0])
    topics = {"z": ("s1", "s2"), "c": ("s2",), "a": ("missing",), "b": ("s2",)}
    result = exam_topics(papers, "A", topics)
    assert result.state == "ok"
    assert result.data == [
        {"topic_id": "z", "n": 2, "m": 3},
        {"topic_id": "b", "n": 1, "m": 3},
        {"topic_id": "c", "n": 1, "m": 3},
        {"topic_id": "a", "n": 0, "m": 3},
    ]
    assert (exam_topics(papers[:2], "A", topics).state, exam_topics(papers[:2], "A", topics).data) == ("unavailable", None)
    assert (exam_topics(papers, "A", {}).state, exam_topics(papers, "A", {}).data) == ("unavailable", None)


def test_exam_skill_marks_weights_missing_marks_exam_and_course_scopes_and_order():
    papers = [
        Paper("p1", "A", "MSE", 2022, (
            Item("q1", 4, 10, (("shared", .5), ("low", 1))),
            Item("q2", None, 10, (("shared", 1), ("ignored", 1))),
        )),
        Paper("p2", "A", "MSE", 2023, (Item("q3", 2, 10, (("shared", 1), ("low", 1), ("same-z", 1), ("same-a", 1))),)),
        Paper("p3", "A", "ESE", 2024, (Item("q4", 100, 10, (("shared", 1),)),)),
        Paper("p4", "B", "MSE", 2024, (Item("q5", 100, 10, (("shared", 1),)),)),
    ]
    papers.append(papers[0])
    topics = {"topic-a": ("shared", "low", "ignored", "same-z", "same-a"), "topic-b": ("shared",)}
    result = exam_skill_marks(papers, "A", "MSE", topics)
    assert result.state == "ok"
    assert result.data == [
        {"topic_id": "topic-a", "skill_id": "low", "marks": 6.0, "papers_used": 2},
        {"topic_id": "topic-a", "skill_id": "shared", "marks": 4.0, "papers_used": 2},
        {"topic_id": "topic-a", "skill_id": "same-a", "marks": 2.0, "papers_used": 1},
        {"topic_id": "topic-a", "skill_id": "same-z", "marks": 2.0, "papers_used": 1},
        {"topic_id": "topic-b", "skill_id": "shared", "marks": 4.0, "papers_used": 2},
    ]
    assert exam_skill_marks(papers, "A", "ESE", topics).data[0]["marks"] == 100
    missing = exam_skill_marks(papers, "missing", "MSE", topics)
    no_kind = exam_skill_marks(papers, "A", "quiz", topics)
    empty = exam_skill_marks(papers, "A", "ESE", {"empty": ("missing",)})
    assert (missing.state, missing.data) == ("unavailable", None)
    assert (no_kind.state, no_kind.data) == ("unavailable", None)
    assert (empty.state, empty.data) == ("empty", None)
