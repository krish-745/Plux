"""Run: python -m unittest kg/test_build.py"""
import json
import unittest
from pathlib import Path

from kg.build import (build, check_items, check_questions, check_weights, graph_files, level_cycles, level_sizes, levels,
                      load_items, module_for, program_view, prune_shared)

HERE = Path(__file__).parent / "cs"  # the CSE graph (D014); load_items() reads it too, FUNDA_GRAPH defaults to cs
COMMON = Path(__file__).parent / "common"  # the first year and the IDE/HSS pool, read by both cs and me


def course_files(root):
    """A graph's course files: its own folder plus kg/common."""
    return list(graph_files("*/courses/*.json", root).values())


def course(cid, sem, topics):
    return {"course_id": cid, "course_name": cid, "course_type": "Core", "semester": sem,
            "ltpc": "3-0-0-3", "credits": 3, "topics": topics}


class RealData(unittest.TestCase):
    def test_courses_build_clean(self):
        courses = [json.loads(p.read_text(encoding="utf-8")) for p in course_files(HERE)]
        graph, ontology, modules, errors = build(courses)
        self.assertEqual(errors, [])
        leaf_ids = {n["id"] for n in graph["nodes"] if n["is_leaf"]}
        for m in modules:
            self.assertTrue(set(m["teaches_micro"]) <= leaf_ids)
            self.assertFalse(set(m["requires_micro"]) & set(m["teaches_micro"]))

    def test_programme_course_references_resolve(self):
        for program in sorted(HERE.glob("*/program.json")):
            with self.subTest(programme=program.parent.name):
                out = program.parent / "out"
                graph = json.loads((out / "graph.json").read_text(encoding="utf-8"))
                courses = {c["course_id"] for c in graph["courses"]}
                dangling = [(n["id"], key, n[key]) for n in graph["nodes"]
                            for key in ("course_id", "home_course") if key in n and n[key] not in courses]
                self.assertEqual(dangling, [])
                nodes = {n["id"]: n for n in graph["nodes"]}
                course_levels = json.loads((out / "levels.json").read_text(encoding="utf-8"))
                for course in course_levels:
                    for topic in course["topics"]:
                        for skill in topic["micro"]:
                            self.assertIn(skill["home_course"], courses, skill["id"])
                            self.assertEqual(skill["home_course"], nodes[skill["id"]]["course_id"], skill["id"])


class Levels(unittest.TestCase):
    """Three levels (course -> topic -> micro-topic), stored as exactly that tree."""

    def test_a_topic_inside_a_topic_is_refused(self):
        a = course("A1", 1, [{"id": "t", "name": "T", "children": [
            {"id": "x", "name": "X"},
            {"id": "g", "name": "G", "children": [{"id": "y", "name": "Y"}, {"id": "z", "name": "Z"}]}]}])
        self.assertIn("A1: 'g' is a topic inside topic 't' (only course > topic > skill)", build([a])[3])

    def test_a_ref_to_a_topic_inside_a_topic_is_refused(self):
        a = course("A1", 1, [{"id": "g", "name": "G", "children": [{"id": "y", "name": "Y"}, {"id": "z", "name": "Z"}]}])
        b = course("B1", 2, [{"id": "t", "name": "T", "children": [{"id": "x", "name": "X"}, {"ref": "g"}]}])
        self.assertIn("B1: 'g' is a topic inside topic 't' (only course > topic > skill)", build([a, b])[3])

    def test_sections_keep_syllabus_order(self):
        a = course("A1", 1, [{"id": "t", "name": "T", "children": [
            {"id": "x", "name": "X"}, {"id": "y", "name": "Y"}, {"id": "w", "name": "W"}]}])
        graph, _, modules, errors = build([a])
        self.assertEqual(errors, [])
        self.assertEqual(modules[0]["sections"], [{"heading": None, "micro": ["x", "y", "w"]}])
        lv = levels(["A1"], graph, modules)
        self.assertEqual([m["id"] for m in lv[0]["topics"][0]["micro"]], ["x", "y", "w"])

    def test_shared_micro_topic_names_its_home_course(self):
        a = course("A1", 1, [{"id": "t1", "name": "T1", "children": [{"id": "x", "name": "X"}]}])
        b = course("B1", 2, [{"id": "t2", "name": "T2", "children": [{"ref": "x"}, {"id": "y", "name": "Y"}]}])
        graph, _, modules, _ = build([a, b])
        micro = levels(["B1"], graph, modules)[0]["topics"][0]["micro"]
        self.assertEqual([(m["id"], m["home_course"]) for m in micro], [("x", "A1"), ("y", "B1")])

    def test_real_programmes_every_leaf_in_one_topic_per_course_and_no_empty_topic(self):
        courses = [json.loads(p.read_text(encoding="utf-8")) for p in course_files(HERE)]
        graph, ontology, modules, errors = build(courses)
        self.assertEqual(errors, [])
        for prog in sorted(HERE.glob("*/program.json")):
            view, errs = program_view(json.loads(prog.read_text(encoding="utf-8")), graph, ontology, modules)
            self.assertEqual(errs, [])
            for c in view["levels"]:
                ids = [m["id"] for t in c["topics"] for m in t["micro"]]
                self.assertTrue(all(t["micro"] for t in c["topics"]), f"{c['course_id']}: empty topic")
                self.assertEqual(len(ids), len(set(ids)), f"{c['course_id']}: a micro-topic sits in two topics")
            self.assertEqual(level_cycles(view["levels"], graph), [])
            z = level_sizes(view["levels"])  # KG_SPLIT_PLAN bar: 90% of L2 hold 3 to 8, none holds one
            self.assertGreaterEqual(z["share_inside"], 0.9)
            self.assertEqual((z["one_item"], z["over"]), ([], []))

    def test_l2_cycle_is_found(self):
        a = course("A1", 1, [{"id": "t1", "name": "T1", "children": [{"id": "x", "name": "X"},
                                                                     {"id": "w", "name": "W", "requires": ["y"]}]},
                             {"id": "t2", "name": "T2", "children": [{"id": "y", "name": "Y", "requires": ["x"]}]}])
        graph, _, modules, errors = build([a])
        self.assertEqual(errors, [])
        self.assertEqual(level_cycles(levels(["A1"], graph, modules), graph), [["A1", "t1", "t2", "t1"]])


def graph_ids(paths):
    """Course, topic and skill ids of the graph built from these course files."""
    graph, _, _, errors = build([json.loads(p.read_text(encoding="utf-8")) for p in paths])
    assert errors == [], errors
    return {n["id"] for n in graph["nodes"]} | {c["course_id"] for c in graph["courses"]}


class TwoGraphs(unittest.TestCase):
    """D014: cs and me read one shared copy of the first year and the IDE/HSS pool in kg/common, and ME's own ids
    never reuse a CS id (Postgres is one schema, with the shared courses loaded once)."""
    ME = Path(__file__).parent / "me"

    def test_shared_courses_live_only_in_kg_common(self):
        for root in (HERE, self.ME):
            for folder in ("common", "ide"):
                self.assertFalse((root / folder).exists(), f"{root.name}/{folder}: shared courses belong in kg/common")
        self.assertTrue(list(COMMON.glob("common/courses/*.json")) and list(COMMON.glob("ide/courses/*.json")))

    def test_me_ids_do_not_reuse_cs_ids(self):
        common = sorted(COMMON.glob("*/courses/*.json"))
        me_only = graph_ids(course_files(self.ME)) - graph_ids(common)
        clash = me_only & graph_ids(course_files(HERE))
        self.assertEqual(clash, set(), "ME ids that a CS course already uses (name ME skills apart, e.g. me_...)")

    def test_shared_item_links_to_a_skill_the_graph_lacks_are_left_out(self):
        key = next(iter(graph_files("*/questions/*.json", COMMON)))
        q = {"id": "q1", "tests": [{"skill": "a", "w": 0.5}, {"skill": "gone", "w": 0.5}]}
        only = {"id": "q2", "tests": [{"skill": "gone", "w": 1}]}
        qfiles, nfiles = {key: {"questions": [q, only]}}, {}
        import kg.build as b
        root, b.ROOT = b.ROOT, self.ME
        try:
            self.assertEqual(prune_shared(qfiles, nfiles, {"a"}), (2, {"q1"}))
        finally:
            b.ROOT = root
        self.assertEqual(qfiles[key]["questions"], [{"id": "q1", "tests": [{"skill": "a", "w": 0.5}]}])  # as tagged
        where = f"{key}: q1"
        self.assertEqual(check_weights(where, qfiles[key]["questions"][0]["tests"], False), [])
        self.assertTrue(check_weights(where, qfiles[key]["questions"][0]["tests"], True))  # an unpruned one must sum to 1


class Rules(unittest.TestCase):
    def test_two_files_with_one_course_id_fail(self):
        self.assertIn("A1: course defined twice", build([course("A1", 1, []), course("A1", 6, [])])[3])

    def test_shared_node_rolls_up_into_both_courses(self):
        a = course("A1", 1, [{"id": "t1", "name": "T1", "children": [{"id": "x", "name": "X"}]}])
        b = course("B1", 2, [{"id": "t2", "name": "T2", "children": [{"ref": "x"}, {"id": "y", "name": "Y", "requires": ["x"]}]}])
        _, ontology, modules, errors = build([a, b])
        self.assertEqual(errors, [])
        self.assertEqual(ontology, {"t1": ["x"], "t2": ["x", "y"]})
        self.assertEqual(modules[1]["requires_micro"], [])  # x is taught in the same module

    def test_requires_on_a_topic_expands_to_its_leaves(self):
        a = course("A1", 1, [{"id": "t1", "name": "T1", "children": [{"id": "x", "name": "X"}, {"id": "z", "name": "Z"}]},
                             {"id": "t2", "name": "T2", "children": [{"id": "y", "name": "Y", "requires": ["t1"]}]}])
        _, _, modules, errors = build([a])
        self.assertEqual(errors, [])
        self.assertEqual(modules[1]["requires_micro"], ["x", "z"])

    def test_rejects_requires_cycle(self):
        a = course("A1", 1, [{"id": "t", "name": "T", "children": [
            {"id": "x", "name": "X", "requires": ["y"]}, {"id": "y", "name": "Y", "requires": ["x"]}]}])
        self.assertIn("requires cycle among: x, y", build([a])[3])

    def test_rejects_requiring_own_ancestor(self):
        a = course("A1", 1, [{"id": "t", "name": "T", "children": [{"id": "x", "name": "X", "requires": ["t"]}]}])
        self.assertTrue(build([a])[3][0].startswith("requires cycle"))

    def test_rejects_ref_to_ancestor(self):
        a = course("A1", 1, [{"id": "t", "name": "T", "children": [{"ref": "t"}]}])
        self.assertTrue(build([a])[3][0].startswith("part_of cycle"))

    def test_rejects_unknown_ids_and_duplicates(self):
        a = course("A1", 1, [{"id": "t", "name": "T", "children": [
            {"ref": "nope"}, {"id": "x", "name": "X", "requires": ["gone"]}, {"id": "x", "name": "X2"}]}])
        errors = build([a])[3]
        self.assertIn("t: ref to unknown node 'nope'", errors)
        self.assertIn("x: requires unknown node 'gone'", errors)
        self.assertTrue(any("defined twice" in e for e in errors))

    def test_rejects_prerequisite_from_a_later_semester(self):
        a = course("A1", 1, [{"id": "t1", "name": "T1", "children": [{"id": "x", "name": "X", "requires": ["y"]}]}])
        b = course("B1", 2, [{"id": "t2", "name": "T2", "children": [{"id": "y", "name": "Y"}]}])
        self.assertEqual(build([a, b])[3], ["x (sem 1) requires y (sem 2): taught later"])


class Electives(unittest.TestCase):
    def test_rejects_prerequisite_from_another_elective(self):
        a = course("E1", 6, [{"id": "t1", "name": "T1", "children": [{"id": "x", "name": "X"}]}])
        a["course_type"] = "DE"
        b = course("E2", 7, [{"id": "t2", "name": "T2", "children": [{"id": "y", "name": "Y", "requires": ["x"]}]}])
        self.assertEqual(build([a, b])[3], ["y (E2) requires x from elective E1: ref it here or require a core skill"])

    def test_allows_it_when_the_course_refs_the_skill(self):
        a = course("E1", 6, [{"id": "t1", "name": "T1", "children": [{"id": "x", "name": "X"}]}])
        a["course_type"] = "DE"
        b = course("E2", 7, [{"id": "t2", "name": "T2", "children": [{"ref": "x"}, {"id": "y", "name": "Y", "requires": ["x"]}]}])
        self.assertEqual(build([a, b])[3], [])


class Questions(unittest.TestCase):
    modules = [{"node_id": "A1_M1"}]

    def test_valid_question(self):
        q = {"question_id": "q1", "parent_node_id": "A1_M1", "tested_micro_skills": ["x"], "difficulty_weight": 0.5}
        self.assertEqual(check_questions([q], self.modules, {"x"}), [])

    def test_bad_question(self):
        q = {"question_id": "q1", "parent_node_id": "A1_M9", "tested_micro_skills": ["t"], "difficulty_weight": 2}
        self.assertEqual(len(check_questions([q, q], self.modules, {"x"})), 7)


class Difficulty(unittest.TestCase):
    def test_rank_is_comparative_one_to_ten(self):
        from kg.load_pg import difficulty_ranks
        r = difficulty_ranks({"a": 4, "b": 4, "c": 10, "d": 16, "e": 8})
        self.assertEqual(r["d"], 10)                      # the hardest always gets 10
        self.assertEqual(r["a"], 1)                       # the easiest always gets 1
        self.assertEqual(r["a"], r["b"])                  # ties share a value
        self.assertTrue(all(1 <= v <= 10 for v in r.values()))
        self.assertEqual(difficulty_ranks({}), {})
        many = {f"q{i}": 4 + i % 13 for i in range(300)}  # 13 distinct scores: every level 1..10 is used
        self.assertEqual(set(difficulty_ranks(many).values()), set(range(1, 11)))


class Aliases(unittest.TestCase):
    def test_alias_rules(self):
        from kg.build import check_aliases
        self.assertEqual(check_aliases({"_review": {"status": "proposed"}, "x": ["BST", "binary search tree"]}, {"x"}), [])
        errs = check_aliases({"zz": ["a"], "x": ["BST", "bst"], "y": []}, {"x", "y"})
        for text in ("not a leaf", "listed twice", "non-empty"):
            self.assertTrue(any(text in e for e in errs), text)


class Goals(unittest.TestCase):
    """kg/goals.json: goal -> leaf skill links with a relevance in (0, 1]."""

    def test_goal_rules(self):
        from kg.build import check_goals
        ok = {"id": "goal_se", "name": "Software engineer", "skills": [{"skill": "x", "w": 1.0}, {"skill": "y", "w": 0.4}],
              "review": {"status": "proposed"}}
        self.assertEqual(check_goals([ok], {"x", "y"}, {"tech-1"}), [])
        bad = {**ok, "id": "se", "skills": [{"skill": "zz", "w": 0.5}, {"skill": "x", "w": 0}, {"skill": "x", "w": 1.0}]}
        errs = check_goals([bad], {"x", "y"}, {"tech-1"})
        for text in ("goal_", "not a leaf", "(0, 1]", "listed twice"):
            self.assertTrue(any(text in e for e in errs), text)


class Items(unittest.TestCase):
    """Question and note layers: kg/*/questions/*.json, kg/*/notes/*.json, kg/sources.json."""
    sources = [{"id": "src_a"}]
    leaves = {"x", "y"}

    def q(self, **kw):
        base = {"id": "q_a_1", "course_id": "A1", "source_kind": "pyq", "from_source": "src_a", "format": "short",
                "tests": [{"skill": "x", "w": 0.6}, {"skill": "y", "w": 0.4}], "review": {"status": "proposed"}}
        return {**base, **kw}

    def check(self, questions=(), notes=(), stems=()):
        return check_items(self.sources, {"q.json": {"stems": list(stems), "questions": list(questions)}},
                           {"n.json": list(notes)}, self.leaves, {"tech-1"})

    def test_valid_question_and_note(self):
        n = {"id": "n_a_1", "course_id": "A1", "from_source": "src_a", "covers": [{"skill": "x", "w": 0.8}],
             "review": {"status": "approved", "by": "tech-1"}}
        self.assertEqual(self.check([self.q(stem="s1")], [n], [{"id": "s1", "from_source": "src_a", "review": {"status": "proposed"}}]), [])

    def test_tests_must_be_leaf_skills_with_weights_summing_to_one(self):
        errs = self.check([self.q(tests=[{"skill": "topic", "w": 0.5}, {"skill": "x", "w": 0.2}])])
        self.assertTrue(any("not a leaf skill" in e for e in errs))
        self.assertTrue(any("sum to 0.70" in e for e in errs))

    def test_empty_tests_unknown_source_and_bad_format_fail(self):
        errs = self.check([self.q(tests=[], from_source="src_zz", format="essay")])
        self.assertEqual(len(errs), 4)  # empty tests, weight sum 0, unknown source, format

    def test_derived_needs_a_known_note_and_pyq_must_not_have_one(self):
        self.assertTrue(self.check([self.q(source_kind="derived")]))
        self.assertTrue(self.check([self.q(derived_from="n_missing")]))

    def test_derived_must_be_objective(self):
        n = {"id": "n_a_1", "course_id": "A1", "from_source": "src_a", "covers": [{"skill": "x", "w": 1}],
             "review": {"status": "proposed"}}
        ok = self.q(id="n_a_1_d1", source_kind="derived", derived_from="n_a_1", format="mcq")
        self.assertEqual(self.check([ok], [n]), [])
        self.assertTrue(any("objective" in e for e in self.check([{**ok, "format": "short"}], [n])))

    def test_approved_needs_a_team_handle(self):
        errs = self.check([self.q(review={"status": "approved", "by": "someone"})])
        self.assertTrue(any("handle" in e for e in errs))

    def test_note_covers_cannot_exceed_one(self):
        n = {"id": "n_a_1", "from_source": "src_a", "covers": [{"skill": "x", "w": 0.8}, {"skill": "y", "w": 0.5}],
             "review": {"status": "proposed"}}
        self.assertTrue(any("more than 1" in e for e in self.check(notes=[n])))

    def test_duplicate_ids_and_unknown_stem_fail(self):
        errs = self.check([self.q(stem="nope"), self.q()])
        self.assertTrue(any("duplicate id" in e for e in errs))
        self.assertTrue(any("stem" in e for e in errs))

    def test_parent_module_is_the_course_module_with_most_overlap(self):
        mods = [{"node_id": "A1_M1", "course_id": "A1", "teaches_micro": ["x"]},
                {"node_id": "A1_M2", "course_id": "A1", "teaches_micro": ["y", "z"]},
                {"node_id": "B1_M1", "course_id": "B1", "teaches_micro": ["w"]}]
        self.assertEqual(module_for(["y", "z"], "A1", mods), "A1_M2")
        self.assertEqual(module_for(["w"], "A1", mods), "B1_M1")  # skill from another course


class RealItems(unittest.TestCase):
    def test_question_and_note_files_pass_every_rule(self):
        courses = [json.loads(p.read_text(encoding="utf-8")) for p in course_files(HERE)]
        graph, _, _, _ = build(courses)
        leaf_ids = {n["id"] for n in graph["nodes"] if n["is_leaf"]}
        sources, qfiles, nfiles = load_items()
        from build import prune_shared
        _, partial = prune_shared(qfiles, nfiles, leaf_ids)
        self.assertEqual(check_items(sources, qfiles, nfiles, leaf_ids, {"tech-lead", "product-lead", "tech-1"}, partial), [])


if __name__ == "__main__":
    unittest.main()
