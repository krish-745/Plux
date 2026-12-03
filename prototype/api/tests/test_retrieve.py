"""S3's four tests (kg-retrieval-plan Step 3) on the loaded graphs, plus R1's merge across two graphs, L6, L7 and L8.

They read the graphs in whichever Postgres DATABASE_URL names (the dev compose db on 5433 by default); nothing is written.
"""

from __future__ import annotations

import pytest

from prototype.api import db, retrieve, sources

GRAPHS = ("cs", "me", "founder", "design")


@pytest.fixture(scope="module", autouse=True)
def _graphs():
    try:
        loaded = all(db.graph_loaded(g) for g in ("common", *GRAPHS))
    except Exception:  # noqa: BLE001
        loaded = False
    if not loaded:
        pytest.skip("the five graphs aren't loaded: docker compose -f prototype/compose.yaml up -d db api")


def _q(sql, *args):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def _skill_in(graph, with_edge, src_kind="%"):
    """A skill of this graph that has the given edge type pointing at it (tests or covers), from a node of src_kind."""
    return _q("""SELECT s.id FROM kg_skills s JOIN kg_nodes n ON n.id = s.id AND n.graph = %s
                 WHERE EXISTS (SELECT 1 FROM kg_edges e JOIN kg_nodes src ON src.id = e.src AND src.kind LIKE %s
                               WHERE e.dst = s.id AND e.type = %s) ORDER BY s.id LIMIT 1""",
              graph, src_kind, with_edge)[0]["id"]


def _graph_of(ids):
    return {r["id"]: r["graph"] for r in _q("SELECT id, graph FROM kg_nodes WHERE id = ANY(%s)", list(ids))}


# ---- 1. every function returns real rows for one skill in each graph ----

@pytest.mark.parametrize("graph", ["cs", "me"])
def test_questions_and_materials_return_real_rows_for_cs_and_me(graph):
    skill = _q(
        """SELECT m.skill FROM kg_skill_material m
           JOIN kg_nodes n ON n.id = m.skill AND n.graph = %s
           JOIN kg_nodes nq ON nq.id = m.item AND nq.graph = n.graph
           JOIN kg_questions q ON q.id = m.item AND q.kind = 'question'
           WHERE m.type = 'tests' AND NOT q.needs_figure
             AND (q.difficulty IS NULL OR q.difficulty BETWEEN 0 AND 10)
           ORDER BY m.skill LIMIT 1""",
        graph,
    )[0]["skill"]
    qs = retrieve.questions_for(graph, skill, (0, 10), limit=5)
    assert qs and all(q["sources"] and q["graph"] in retrieve.visible(graph) for q in qs)
    assert retrieve.skill_materials(graph, _skill_in(graph, "covers", "note"))["notes"]
    assert retrieve.skill_courses(graph, skill)
    assert retrieve.prereqs(graph, _q("SELECT src FROM kg_edges e JOIN kg_nodes n ON n.id = e.src AND n.graph = %s "
                                      "WHERE e.type = 'requires' LIMIT 1", graph)[0]["src"])


def test_public_resource_solution_links_resolve_to_their_exercises():
    rows = _q(
        """SELECT r.id, r.solution_sha256, m.skill
           FROM kg_resources r JOIN kg_skill_material m ON m.item = r.id AND m.type = 'covers'
           WHERE r.solution_sha256 IS NOT NULL ORDER BY r.id, m.skill""",
    )
    solutions = retrieve.resource_solutions()
    assert len(solutions) == 55
    assert {r["solution_sha256"] for r in rows} == solutions.keys()
    row = rows[0]
    material = retrieve.materials_for(["cs"], row["skill"], notes=0, resources=1000)
    resource = next(r for r in material["resources"] if r["id"] == row["id"])
    link = resource["solution"]
    assert link == solutions[row["solution_sha256"]]
    assert link["url"].startswith("https://ocw.mit.edu/courses/")
    assert link["licence"] == "CC-BY-NC-SA-4.0"
    assert link["attribution"] and link["retrieved_on"]
    assert any(source["url"] == link["url"] for source in material["sources"])


@pytest.mark.parametrize("graph", ["founder", "design"])
def test_materials_and_goal_skills_return_real_rows_for_founder_and_design(graph):
    goal = _q("SELECT id FROM kg_nodes WHERE kind = 'goal' AND graph = %s", graph)[0]["id"]
    gs = retrieve.goal_skills(graph, goal)
    assert gs and all(g["weight"] >= 0 for g in gs)
    mats = [retrieve.skill_materials(graph, g["id"]) for g in gs]
    assert any(m["resources"] for m in mats)


def test_goal_skills_for_a_cs_goal():
    assert retrieve.goal_skills("cs", "goal_ai_engineer")


def test_graph_has_no_default():
    with pytest.raises(TypeError):
        retrieve.questions_for(skill="dfs")  # type: ignore[call-arg]
    with pytest.raises(ValueError):
        retrieve.questions_for("nope", "dfs")


# ---- 2. every source resolves to a document and page or a URL, or is flagged ----

def test_every_source_resolves_or_is_flagged_and_labels_stay_anonymous():
    import re

    titles = [re.compile(r"(?<![a-z0-9])" + re.escape(r["title"].lower()) + r"(?![a-z0-9])")
              for r in _q("SELECT DISTINCT title FROM documents WHERE length(title) >= 15")]
    for graph in ("common", *GRAPHS):
        for kind in ("question", "note", "resource"):
            ids = [r["id"] for r in _q("SELECT id FROM kg_nodes WHERE graph = %s AND kind = %s ORDER BY id LIMIT 150", graph, kind)]
            for i, s in sources.sources_of(ids).items():
                assert set(s) == {"kind", "label", "course_code", "exam", "year", "number", "pages", "url", "licence",
                                  "graph", "recorded", "from", "doc_sha"}, s
                assert s["graph"] == graph
                if not s["recorded"]:
                    assert s["label"].startswith(sources.NOT_RECORDED) or "not recorded" in s["label"], s
                    continue
                if s["kind"] in ("pyq", "tutorial", "assignment"):
                    assert s["number"] and s["doc_sha"], s
                elif s["kind"] == "note":
                    assert s["doc_sha"] and (s["pages"] or s["label"] == "Project learning note"), s
                elif s["kind"] == "derived":
                    assert s["from"] and any(k["recorded"] for k in s["from"]), s
                    assert sources.AI_NOTE in s["label"]
                else:
                    assert s["url"] or s["doc_sha"] or s["course_code"], s
                assert not any(t.search(s["label"].lower()) for t in titles), s["label"]


def test_an_unknown_id_is_not_recorded_never_guessed():
    s = sources.source_of("q_does_not_exist")
    assert s["recorded"] is False and s["label"] == sources.NOT_RECORDED and s["from"] == []


@pytest.mark.parametrize(("graph", "skill", "note_id"), [
    ("cs", "x_fermi_estimation", "note_estimation_units_and_millions"),
    ("cs", "x_two_sided_quotes", "note_market_making_two_sided_quotes"),
    ("design", "des_confirm_and_undo", "note_agent_experience_confirm_and_undo"),
    ("cs", "x_analytical_reasoning", "note_gate_aptitude_analytical_and_spatial"),
])
def test_project_learning_notes_cite_the_document_without_inventing_pages(graph, skill, note_id):
    result = retrieve.skill_materials(graph, skill, notes=20, text_chars=100)
    note = next(note for note in result["notes"] if note["id"] == note_id)
    citation = note["sources"][0]
    assert note["text"] and citation["recorded"]
    assert citation["label"] == "Project learning note"
    assert citation["doc_sha"] and citation["pages"] == [] and citation["course_code"] is None
    assert citation["url"] is None


def test_unpaginated_document_without_project_provenance_is_not_recorded():
    citation = sources._note_source({
        "graph": "cs", "pages": [], "course_code": None, "document_id": "document",
        "sha256": "a" * 64, "doc_type": "note",
    })
    assert citation["label"] == sources.NOT_RECORDED and not citation["recorded"]


def test_label_shapes():
    assert sources.pages_text([12, 13, 14]) == "pp. 12–14"
    assert sources.pages_text([5]) == "p. 5"
    assert sources.pages_text([3, 9]) == "pp. 3, 9"
    pyq = next(r["id"] for r in _q("SELECT q.id FROM kg_questions q JOIN kg_question_sources s ON s.question_id = q.id "
                                   "WHERE q.source = 'pyq' AND s.exam = 'ESE' AND s.year IS NOT NULL LIMIT 1"))
    assert sources.source_of(pyq)["label"].startswith("ESE 20")


# ---- 3 and 4. isolation ----

def _all_ids(rows):
    ids = set()
    for r in rows:
        if "id" in r:
            ids.add(r["id"])
        for k in ("notes", "resources"):
            ids |= {x["id"] for x in r.get(k, [])}
    return ids


def test_founder_never_sees_another_graph():
    cs_skill = _skill_in("cs", "tests")
    assert retrieve.questions_for("founder", cs_skill) == []
    assert retrieve.skill_materials("founder", cs_skill)["notes"] == []
    assert retrieve.prereqs("founder", cs_skill) == []
    assert retrieve.find_skills("founder", "data structures algorithms binary tree") == [] or \
        {r["graph"] for r in retrieve.find_skills("founder", "data structures algorithms binary tree")} == {"founder"}
    goal = "goal_founder"
    rows = retrieve.goal_skills("founder", goal)
    mats = [retrieve.skill_materials("founder", r["id"]) for r in rows]
    ids = {r["id"] for r in rows} | _all_ids(mats)
    assert ids and set(_graph_of(ids).values()) == {"founder"}
    assert retrieve.goal_skills("founder", "goal_ai_engineer") == []


def test_me_never_sees_cs():
    cs_only = _q("""SELECT s.id FROM kg_skills s JOIN kg_nodes n ON n.id = s.id AND n.graph = 'cs'
                    WHERE EXISTS (SELECT 1 FROM kg_edges e WHERE e.dst = s.id AND e.type = 'tests') LIMIT 5""")
    for r in cs_only:
        assert retrieve.questions_for("me", r["id"]) == []
        assert retrieve.skill_materials("me", r["id"])["notes"] == []
    me_skill = _skill_in("me", "tests")
    seen = set()
    for q in retrieve.questions_for("me", me_skill, limit=20):
        seen.add(q["id"])
    seen |= _all_ids([retrieve.skill_materials("me", me_skill)])
    seen |= {r["id"] for r in retrieve.prereqs("me", me_skill, 5)}
    seen |= {r["id"] for r in retrieve.find_skills("me", "data structure tree graph", 10)}
    assert set(_graph_of(seen).values()) <= {"me", "common"}
    # a common skill read through `me` returns common's questions
    common_skill = _skill_in("common", "tests")
    qs = retrieve.questions_for("me", common_skill, limit=5)
    assert qs and {q["graph"] for q in qs} == {"common"}


# ---- R1: which graphs, and the merge ----

def test_graphs_for_follows_r1():
    assert retrieve.graphs_for({"programme": "B.Tech Computer Science and Engineering", "goal_id": "GOAL_SDE"}) == ["cs"]
    assert retrieve.graphs_for({"programme": "B.Tech Computer Science and Engineering", "goal_id": "GOAL_FOUNDER"}) == ["cs", "founder"]
    assert retrieve.graphs_for({"programme": "B.Tech Mechanical Engineering", "goal_id": "GOAL_AI"}) == ["me", "cs"]
    assert retrieve.graphs_for({"programme": "ME", "goal_id": "GOAL_DESIGNER"}) == ["me", "design"]
    assert retrieve.graphs_for({"programme": "B.Tech Mechanical Engineering", "goal_id": None}) == ["me"]


def test_merge_across_two_graphs_keeps_rank_and_graph_tags():
    me_name = _q("SELECT k.name FROM kg_skills k JOIN kg_nodes n ON n.id = k.id AND n.graph = 'me' ORDER BY k.id LIMIT 1")[0]["name"]
    cs_name = _q("SELECT k.name FROM kg_skills k JOIN kg_nodes n ON n.id = k.id AND n.graph = 'cs' ORDER BY k.id LIMIT 1")[0]["name"]
    graphs = retrieve.graphs_for({"programme": "Mechanical Engineering", "goal_id": "GOAL_AI"})
    rows = retrieve.find_skills(graphs, f"{me_name} {cs_name}", 10)
    tags = {r["graph"] for r in rows}
    assert {"me", "cs"} <= tags, tags
    assert [r["rank"] for r in rows] == sorted((r["rank"] for r in rows), reverse=True)
    assert len({r["id"] for r in rows}) == len(rows)  # a common skill reached through both graphs is listed once
    assert {r["id"]: r["graph"] for r in rows} == _graph_of([r["id"] for r in rows])  # the tag is the owning graph's


# ---- L7: lookup that doesn't need the exact name ----

def test_find_skill_matches_words_not_substrings():
    assert retrieve.find_skill(["cs"], "verilog how do i test my module") is not None
    assert retrieve.find_skill(["cs"], "") is None
    assert retrieve.find_skill(["cs"], "zzzqqq") is None
    assert retrieve.find_skill(["cs"], "verilognotaword") is None
    assert retrieve.find_skills(["cs"], "verilognotaword") == []
    # This real alias must win over the many skills whose titles merely contain "algorithm".
    assert retrieve.find_skills(["cs"], "A star algorithm", 1)[0]["id"] == "a_star_search"
    assert retrieve.find_skill(["cs"], "  A STAR ALGORITHM  ") == "a_star_search"


# ---- L6: course facts ----

def test_course_facts_come_from_kg_courses_with_the_course_as_source():
    cf = retrieve.course_facts(["cs"], "how many credits is DSA")
    assert cf and cf["course"]["course_code"] == "CSX03"
    row = _q("SELECT credits, semester FROM kg_courses WHERE course_code = 'CSX03'")[0]
    assert f"{float(row['credits']):g} credits" in cf["text"] and f"semester {row['semester']}" in cf["text"]
    s = cf["sources"][0]
    assert s["recorded"] and s["course_code"] == "CSX03" and s["label"] == "Course catalogue · CSX03"
    assert retrieve.course_facts(["cs"], "what is the weather") is None
    assert retrieve.course_facts(["cs"], "credits") is None  # no course named: don't guess


# ---- L8: past papers ----

def test_past_questions_carry_exam_and_year_sources():
    # This skill has cited past papers below many higher-ranked generated practice questions.
    qs = retrieve.past_questions(["cs"], "recurrence_from_code", 5)
    assert qs and all(q["source"] in ("pyq", "tutorial", "assignment") for q in qs)
    assert all(q["sources"][0]["recorded"] and q["sources"][0]["number"] and q["sources"][0]["doc_sha"] for q in qs)
    assert ("MSE", 2025, "3") in {(s["exam"], s["year"], s["number"]) for q in qs for s in q["sources"]}
    assert retrieve.asks_past_questions("any past papers on binary trees?")
    assert not retrieve.asks_past_questions("what is a binary tree")


# ---- Search over all three levels (find_nodes, tech-1 17 Nov) ----

def _is_l2(node):  # a topic directly under a course or a Skill Map area
    return bool(_q("""SELECT 1 FROM kg_edges e JOIN kg_nodes t ON t.id = e.src AND t.kind = 'topic'
                      JOIN kg_nodes p ON p.id = e.dst AND p.kind IN ('course', 'area')
                      WHERE e.src = %s AND e.type = 'part_of'""", node))


def test_find_nodes_puts_the_named_level_first():
    assert [(r["level"], r["id"]) for r in retrieve.find_nodes("cs", "sorting", 1)] == [(2, "sorting")]
    assert [(r["level"], r["id"]) for r in retrieve.find_nodes("cs", "insertion sort", 1)] == [(3, "insertion_sort")]
    assert [(r["level"], r["id"]) for r in retrieve.find_nodes("cs", "Algorithm", 1)] == [(1, "CSX06")]


def test_find_nodes_levels_are_real_levels_and_middle_groups_never_show():
    rows = retrieve.find_nodes("cs", "sorts sorting graph algorithms search trees", 40)
    assert rows and {r["level"] for r in rows} <= {1, 2, 3}
    assert all(_is_l2(r["id"]) for r in rows if r["level"] == 2)  # "Elementary sorts" (a middle group) is not an L2
    assert all(_q("SELECT 1 FROM kg_skills WHERE id = %s", r["id"]) for r in rows if r["level"] == 3)
    l1 = [r["id"] for r in rows if r["level"] == 1]
    assert all(_q("""SELECT 1 FROM kg_edges e JOIN kg_nodes t ON t.id = e.src AND t.kind = 'topic'
                     WHERE e.dst = %s AND e.type = 'part_of'""", i) for i in l1)  # an L1 holds topics


def test_find_nodes_stays_in_its_graph_and_merges_with_tags():
    assert all(r["graph"] == "founder" for r in retrieve.find_nodes("founder", "sorting binary tree pricing", 20))
    both = retrieve.find_nodes(["cs", "founder"], "pricing", 10)
    assert {"cs", "founder"} >= {r["graph"] for r in both} and len({r["id"] for r in both}) == len(both)
    assert [r["rank"] for r in both] == sorted((r["rank"] for r in both), reverse=True)
    assert retrieve.find_nodes("cs", "") == [] and retrieve.find_nodes("cs", "?!") == []


def test_resolve_turns_a_topic_or_course_into_its_skills():
    t = retrieve.resolve(["cs"], "sorting")
    under = set(retrieve.skills_under(["cs"], "sorting"))
    assert (t["level"], t["id"]) == (2, "sorting") and "insertion_sort" in under
    assert t["skills"] and set(t["skills"]) <= under and len(t["skills"]) == len(set(t["skills"]))
    assert retrieve.resolve(["cs"], "insertion sort")["skills"][0] == "insertion_sort"
    assert retrieve.skills_under(["cs"], "insertion_sort") == ["insertion_sort"]
    c = retrieve.resolve(["cs"], "Algorithm", 500)
    assert c["level"] == 1 and c["skills"] and set(c["skills"]) <= set(retrieve.skills_under(["cs"], c["id"]))
    assert retrieve.find_skill(["cs"], "sorting") in under  # a topic's name gives one of its own skills
    assert retrieve.resolve(["cs"], "zzzqqq") is None and retrieve.skills_under(["founder"], "sorting") == []


def test_past_questions_on_a_topic_cover_its_skills():
    t = _q("""SELECT p.dst AS topic FROM kg_edges e JOIN kg_questions q ON q.id = e.src AND q.source = 'pyq'
              JOIN kg_edges p ON p.src = e.dst AND p.type = 'part_of' JOIN kg_nodes n ON n.id = p.dst
              AND n.kind = 'topic' AND n.graph = 'cs' WHERE e.type = 'tests' ORDER BY p.dst LIMIT 1""")[0]["topic"]
    skills = retrieve.skills_under(["cs"], t)
    qs = retrieve.past_questions(["cs"], skills, 5)
    assert qs and len({q["id"] for q in qs}) == len(qs)
    assert retrieve.past_questions(["cs"], skills[:1], 5) == retrieve.past_questions(["cs"], skills[0], 5)


def test_search_reads_the_prototype_database_and_embedding_is_off_without_a_model(monkeypatch):
    from kb import db as kb_db
    assert kb_db._cursor is db.cursor  # kb's find_nodes reads through the prototype's own per-thread cursor
    monkeypatch.delenv("EMBEDDING_MODEL", raising=False)
    assert retrieve.embed_on_start() == {"model": None}  # no model: no thread work, no call out
