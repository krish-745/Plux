import unittest
from apply_groups import merge_pieces
from check_groups import check

BATCH = """# Notes for X, batch 1 of 1
Skill lists: skills/X.txt

=== chunk sha=aa pid=n1 words=100 pages=[1] | A
text one
=== chunk sha=aa pid=n2 words=200 pages=[2, 3] | B
text two
=== chunk sha=aa pid=n3 words=450 pages=[4] | C
text three
"""
LEAVES = {"s1", "s2"}


def line(pids, **kw):
    import json
    return json.dumps({"sha": "aa", "pids": pids, "title": "t", "covers": [{"skill": "s1", "w": 0.8}], "junk": False, "missing": None, **kw})


class GroupsTest(unittest.TestCase):
    def test_valid_output_passes(self):
        self.assertEqual(check(BATCH, line(["n1", "n2"]) + "\n" + line(["n3"]), LEAVES), [])

    def test_catches_missing_chunk_oversize_unknown_skill_and_bad_junk(self):
        self.assertTrue(check(BATCH, line(["n1", "n2"]), LEAVES))  # n3 missing
        self.assertTrue(any("more than 600" in e for e in check(BATCH, line(["n1", "n2", "n3"]), LEAVES)))
        self.assertTrue(any("unknown skill" in e for e in check(BATCH, line(["n1", "n2"], covers=[{"skill": "zz", "w": 1}]) + "\n" + line(["n3"]), LEAVES)))
        self.assertTrue(any("junk group" in e for e in check(BATCH, line(["n1", "n2"]) + "\n" + line(["n3"], junk=True), LEAVES)))

    def test_merge_pieces_joins_text_pages_and_keeps_first_pid(self):
        pieces = [{"pid": "n1", "title": "A", "pages": [1], "text": "one"}, {"pid": "n2", "title": "B", "pages": [2, 3], "text": "two"},
                  {"pid": "n3", "title": "C", "pages": [4], "text": "three"}]
        out = merge_pieces(pieces, [{"pids": ["n1", "n2"], "title": "AB"}, {"pids": ["n3"], "title": "C2"}])
        self.assertEqual([p["pid"] for p in out], ["n1", "n3"])
        self.assertEqual(out[0]["text"], "one\n\ntwo")
        self.assertEqual(out[0]["pages"], [1, 2, 3])
        self.assertEqual(out[0]["merged_pids"], ["n2"])
        self.assertNotIn("merged_pids", out[1])


if __name__ == "__main__":
    unittest.main()
