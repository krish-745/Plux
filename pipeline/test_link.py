"""Run: python -m unittest pipeline/test_link.py"""
import json, sys, tempfile, unittest
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_tags import check  # noqa: E402
from link import find, links, note_tags  # noqa: E402
from codes import to_alias  # noqa: E402


class Link(unittest.TestCase):
    def test_find_tolerates_whitespace_differences(self):
        self.assertEqual(find("x\n1.  Explain   quick\nsort", "1. Explain quick sort"), 2)
        self.assertEqual(find("abc", "zzz"), -1)

    def test_tests_weights_are_normalised_and_unknown_skills_dropped(self):
        d = defaultdict(int)
        out = links([{"skill": "a", "w": 2}, {"skill": "b", "w": 2}, {"skill": "nope", "w": 1}, {"skill": "a", "w": 1}],
                    {"a", "b"}, d, "q", True)
        self.assertEqual(out, [{"skill": "a", "w": 0.5}, {"skill": "b", "w": 0.5}])
        self.assertEqual((d["unknown_skill"], d["weights_rescaled"]), (1, 1))

    def test_covers_under_one_are_left_alone(self):
        self.assertEqual(links([{"skill": "a", "w": 0.4}], {"a"}, defaultdict(int), "n", False), [{"skill": "a", "w": 0.4}])

    def test_full_text_tier_wins_over_title_tier(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, new = Path(tmp, "v1"), Path(tmp, "out")
            for d, skill, pids in ((old, "title", ["n1", "n2"]), (new, "full", ["n1"])):
                d.mkdir()
                (d / "notes_CS2900_1.jsonl").write_text("\n".join(json.dumps({"sha": "s", "pid": p, "covers": skill}) for p in pids))
            tags = note_tags([(old, "title"), (new, "full_text")])
        self.assertEqual({k[1]: (v[0]["covers"], v[1], v[2]) for k, v in tags.items()},
                         {"n1": ("full", to_alias("CS2900"), "full_text"), "n2": ("title", to_alias("CS2900"), "title")})

    def test_check_tags_catches_missing_chunk_and_unknown_skill(self):
        batch = "=== chunk sha=s pid=n1 pages=[1] | A\ntext\n=== chunk sha=s pid=n2 pages=[2] | B\ntext\n"
        good = '{"sha":"s","pid":"n1","covers":[{"skill":"a","w":1}]}\n{"sha":"s","pid":"n2","covers":[],"junk":true}\n'
        self.assertEqual(check(batch, good, {"a"}), [])
        self.assertEqual(len(check(batch, '{"sha":"s","pid":"n1","covers":[{"skill":"zz","w":1}]}\n', {"a"})), 2)


if __name__ == "__main__":
    unittest.main()
