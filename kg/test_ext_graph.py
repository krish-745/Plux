"""T019 (D016): external areas, courses and files. Run: uv run --project kb python -m unittest kg/test_ext_graph.py"""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from build import build
from ext import check_resources, load_resources


def course(cid, skills, ctype="Core", sem=3, origin=None, requires=()):
    c = {"course_id": cid, "course_name": cid, "course_type": ctype, "semester": sem, "credits": 3,
         "topics": [{"id": f"{cid.lower()}_t", "name": "t", "children": [
             {"id": s, "name": s, **({"requires": list(requires)} if requires and s == skills[0] else {})} for s in skills]}]}
    if origin:
        c["origin"] = origin
    return c


class Areas(unittest.TestCase):
    def test_external_area_may_require_any_cse_skill(self):
        de = course("CSX99", ["late_skill"], ctype="DE", sem=8)
        area = course("area_x", ["new_skill"], ctype="External", sem=99, origin="external", requires=["late_skill"])
        self.assertEqual(build([de, area])[3], [])

    def test_cse_skill_may_not_require_an_external_one(self):
        area = course("area_x", ["new_skill"], ctype="External", sem=99, origin="external")
        core = course("CSX98", ["old_skill"], requires=["new_skill"])
        self.assertTrue(any("taught later" in e for e in build([area, core])[3]))


def res(**kw):
    r = {"id": "r_abc", "title": "Lecture 1", "role": "teach", "ord": 1, "url": "https://x", "from_source": "xsrc_1",
         "covers": [{"skill": "bfs", "w": 0.6}], "review": {"status": "proposed"}}
    r.update(kw)
    return {"x.json": {"course": {"id": "x_c", "name": "C"}, "resources": [r]}}


class Resources(unittest.TestCase):
    leaves, sources = {"bfs", "dfs"}, {"xsrc_1"}

    def errs(self, **kw):
        return check_resources(res(**kw), self.leaves, self.sources, set())

    def test_valid(self):
        self.assertEqual(self.errs(), [])

    def test_duration(self):
        self.assertEqual(self.errs(role="video", duration_s=169), [])
        for bad in (0, -1, 1.5, "3:00"):
            self.assertTrue(any("duration_s" in e for e in self.errs(role="video", duration_s=bad)), bad)
        self.assertTrue(any("duration_s" in e for e in self.errs(duration_s=60)))  # not a video

    def test_rules(self):
        self.assertTrue(self.errs(role="lecture"))
        self.assertTrue(self.errs(covers=[]))
        self.assertTrue(self.errs(covers=[{"skill": "nope", "w": 0.5}]))
        self.assertTrue(self.errs(covers=[{"skill": "bfs", "w": 0.7}, {"skill": "dfs", "w": 0.6}]))
        self.assertTrue(self.errs(from_source="xsrc_9"))
        self.assertTrue(self.errs(from_source=None, url=None))
        self.assertTrue(self.errs(review={"status": "approved"}))
        self.assertTrue(self.errs(id="R-1"))


class ResourceRightsTest(unittest.TestCase):
    def test_reviewed_links_are_projected_without_rewriting_source(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "ext/resources/example.json"
            source.parent.mkdir(parents=True)
            keys = ("open", "closed", "held", "unreviewed")
            content = res()["x.json"]
            content["resources"] = [
                {**content["resources"][0], "id": key, "url": f"https://example.com/{key}",
                 "licence": "CC-BY-4.0" if key == "unreviewed" else "proprietary", "from_source": None}
                for key in keys
            ]
            source.write_text(json.dumps(content), encoding="utf-8")
            policy = root / "ext/resource_rights.json"
            rights = {
                "open": {"source_url": "https://example.com/open", "disposition": "eligible",
                         "content_licence": "CC-BY-4.0"},
                "closed": {"source_url": "https://example.com/closed", "disposition": "link_only",
                           "url": "https://example.com/", "homepage": True},
                "held": {"source_url": "https://example.com/held", "disposition": "unverified"},
            }
            with self.assertRaisesRegex(ValueError, "missing resource rights decision for open"):
                load_resources(root)
            policy.write_text(json.dumps(rights), encoding="utf-8")

            open_link, closed_link, unchanged = load_resources(root)["ext/resources/example.json"]["resources"]
            self.assertEqual((open_link["id"], open_link["licence"], open_link["reference_only"]),
                             ("open", "CC-BY-4.0", True))
            self.assertEqual((closed_link["id"], closed_link["url"], closed_link["role"], closed_link["licence"]),
                             ("closed", "https://example.com/", "platform", "link_only"))
            self.assertTrue(closed_link["title"].endswith("(publisher homepage)"))
            self.assertEqual(unchanged, content["resources"][-1])
            self.assertEqual(json.loads(source.read_text(encoding="utf-8")), content)

            rights["closed"]["source_url"] = "https://example.com/replaced"
            policy.write_text(json.dumps(rights), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "no longer matches closed"):
                load_resources(root)


class SameTest(unittest.TestCase):
    def test_groups(self):
        from build import check_same
        leaves = {"a", "b", "c", "d"}
        self.assertEqual(check_same({"_review": {}, "a": ["b"], "c": ["d"]}, leaves), [])
        self.assertTrue(check_same({"a": ["zz"]}, leaves))  # not a skill
        self.assertTrue(check_same({"a": ["b"], "c": ["b"]}, leaves))  # in two groups
        self.assertTrue(check_same({"a": ["b"], "b": ["c"]}, leaves))  # a chain, not flat
        self.assertTrue(check_same({"a": []}, leaves))


if __name__ == "__main__":
    unittest.main()
