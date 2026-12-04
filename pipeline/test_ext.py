"""T019: the external tagging checker and title scrubbing. Run: uv run python -m unittest pipeline/test_ext.py"""
import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ext_check import check  # noqa: E402
from ext_apply import scrub, scrub_url, source_with_provenance  # noqa: E402

BATCH = """# Batch
## CSX03: Data Structure
bfs | Breadth-first search
dfs | Depth-first search

# Rows

=== 1 | teach | Course | Graphs
text
=== 2 | video | Course | Lecture 2
text
"""


def out(*objs):
    return "\n".join(json.dumps(o) for o in objs)


class Checker(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(check(BATCH, out({"k": 1, "covers": [{"skill": "bfs", "w": 0.6}]},
                                          {"k": 2, "missing": "graph colouring", "summary": "A lecture."})), [])

    def test_problems(self):
        self.assertTrue(check(BATCH, out({"k": 1, "covers": [{"skill": "bfs", "w": 0.6}]})))  # row 2 missing
        self.assertTrue(check(BATCH, out({"k": 1, "covers": [{"skill": "made_up", "w": 0.6}]}, {"k": 2, "junk": "toc"})))
        self.assertTrue(check(BATCH, out({"k": 1, "covers": [{"skill": "bfs", "w": 0.7}, {"skill": "dfs", "w": 0.6}]},
                                         {"k": 2, "junk": "toc"})))
        self.assertTrue(check(BATCH, out({"k": 1, "junk": "x", "missing": "y"}, {"k": 2, "junk": "toc"})))
        self.assertTrue(check(BATCH, out({"k": 2, "junk": "toc"}, {"k": 1, "junk": "toc"})))  # order
        self.assertTrue(check(BATCH, out({"k": 1, "junk": "x"}, {"k": 2, "junk": "x", "summary": "mail a" + "@b.com"})))


class Scrub(unittest.TestCase):
    def test_course_codes(self):
        self.assertEqual(scrub("Stanford CS229 notes"), "Stanford CS 229 notes")
        self.assertEqual(scrub("MIT 6.006"), "MIT 6.006")
        self.assertNotIn("CS229", scrub_url("https://x.edu/CS229/"))


class Provenance(unittest.TestCase):
    def test_index_and_legacy_ledger_fallback(self):
        source = {"id": "xsrc_abc", "sha256": "abc", "kind": "guide"}
        member = {"archive": "data.zip", "archive_path": "guide.md", "licence_id": ""}
        ledger = {"licence": "CC-BY-NC-SA-4.0", "status": "ship_nc"}
        row = source_with_provenance(source, member, ledger)
        self.assertEqual(row["id"], source["id"])
        self.assertEqual(row["archive_path"], "guide.md")
        self.assertEqual(row["licence_id"], ledger["licence"])
        self.assertEqual(row["status"], "ship_nc")
        self.assertIs(row["nc"], True)

        self.assertEqual(source_with_provenance(source, member)["status"], "verify")
        self.assertEqual(source_with_provenance(source, None, ledger)["status"], "verify")


if __name__ == "__main__":
    unittest.main()
