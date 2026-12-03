import unittest
from merge_chunks import merge


def tag(*skills):
    return ({"covers": [{"skill": s, "w": w} for s, w in skills]}, "C", "full_text")


class MergeTest(unittest.TestCase):
    def test_merges_same_skills_and_averages_weights(self):
        pieces = [{"pid": "n1", "title": "untitled", "pages": [1], "text": "a " * 100},
                  {"pid": "n2", "title": "Heap", "pages": [2], "text": "b " * 300},
                  {"pid": "n3", "title": "Other", "pages": [3], "text": "c " * 50}]
        tags = {("s", "n1"): tag(("x", 0.6)), ("s", "n2"): tag(("x", 1.0)), ("s", "n3"): tag(("y", 1.0))}
        out, nt, dropped = merge(pieces, tags, "s")
        self.assertEqual([p["pid"] for p in out], ["n1", "n3"])
        self.assertEqual(dropped, ["n2"])
        self.assertEqual(out[0]["title"], "Heap")
        self.assertEqual(out[0]["pages"], [1, 2])
        self.assertEqual(nt["n1"], [{"skill": "x", "w": 0.9}])

    def test_cap_and_junk_not_merged(self):
        pieces = [{"pid": "n1", "title": "A", "pages": [1], "text": "a " * 400},
                  {"pid": "n2", "title": "B", "pages": [2], "text": "b " * 300},
                  {"pid": "n3", "title": "C", "pages": [3], "text": "c"}]
        tags = {("s", "n1"): tag(("x", 1.0)), ("s", "n2"): tag(("x", 1.0)),
                ("s", "n3"): ({"junk": True, "covers": []}, "C", "full_text")}
        out, _, dropped = merge(pieces, tags, "s")
        self.assertEqual(len(out), 3)
        self.assertEqual(dropped, [])


if __name__ == "__main__":
    unittest.main()
