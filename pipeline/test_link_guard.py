"""Run: python -m unittest pipeline/test_link_guard.py

link.py writes course files first, then removes only stale ones under its own root, and stops before writing
if a branch would lose more than 5% of its items.
"""
import json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from link import check_drop, write_items  # noqa: E402


def q(n):
    return {"stems": [], "questions": [{"id": f"q{i}"} for i in range(n)], "unmatched": []}


class Guard(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.cs, self.me = self.tmp / "cs", self.tmp / "me"
        for root in (self.cs, self.me):
            (root / "cse" / "questions").mkdir(parents=True)
            (root / "cse" / "questions" / "AAX01.json").write_text(json.dumps(q(10)), encoding="utf-8")
            (root / "cse" / "questions" / "AAX02.json").write_text(json.dumps(q(1)), encoding="utf-8")
            (root / "cse" / "notes").mkdir(parents=True)
            (root / "cse" / "notes" / "AAX01.json").write_text(json.dumps([{"id": "n1"}]), encoding="utf-8")

    def test_rewrites_and_removes_only_stale_files_in_its_root(self):
        before = {p: p.read_bytes() for p in self.me.rglob("*.json")}
        stale = write_items(self.cs, {("cse", "AAX01"): q(11)}, {("cse", "AAX01"): [{"id": "n1"}]})
        self.assertEqual(stale, [self.cs / "cse" / "questions" / "AAX02.json"])
        self.assertEqual(len(json.loads((self.cs / "cse" / "questions" / "AAX01.json").read_text())["questions"]), 11)
        self.assertEqual({p: p.read_bytes() for p in self.me.rglob("*.json")}, before)  # sibling root untouched

    def test_large_drop_stops_before_anything_is_written(self):
        before = {p: p.read_bytes() for p in self.cs.rglob("*.json")}
        with self.assertRaises(SystemExit) as e:
            check_drop(self.cs, {("cse", "AAX01"): q(3)}, {("cse", "AAX01"): [{"id": "n1"}]}, allow=False)
        self.assertIn("cse questions: 11 -> 3", str(e.exception))
        self.assertEqual({p: p.read_bytes() for p in self.cs.rglob("*.json")}, before)

    def test_shared_branches_go_to_kg_common_and_its_drops_are_guarded(self):
        common = self.tmp / "common"
        (common / "common" / "questions").mkdir(parents=True)
        (common / "common" / "questions" / "MAX01.json").write_text(json.dumps(q(10)), encoding="utf-8")
        with self.assertRaises(SystemExit):  # the shared root counts toward the drop check
            check_drop(self.cs, {("cse", "AAX01"): q(11), ("common", "MAX01"): q(2)}, {("cse", "AAX01"): [{"id": "n1"}]},
                       allow=False, shared=common)
        write_items(self.cs, {("cse", "AAX01"): q(11), ("common", "MAX01"): q(12)}, {("cse", "AAX01"): [{"id": "n1"}]},
                    shared=common)
        self.assertEqual(len(json.loads((common / "common" / "questions" / "MAX01.json").read_text())["questions"]), 12)
        self.assertFalse((self.cs / "common").exists())
        before = {p: p.read_bytes() for p in common.rglob("*.json")}
        write_items(self.me, {("cse", "AAX01"): q(11)}, {})  # a run without the shared root never touches kg/common
        self.assertEqual({p: p.read_bytes() for p in common.rglob("*.json")}, before)

    def test_drop_allowed_or_small_passes(self):
        check_drop(self.cs, {("cse", "AAX01"): q(3)}, {("cse", "AAX01"): [{"id": "n1"}]}, allow=True)
        check_drop(self.cs, {("cse", "AAX01"): q(11)}, {("cse", "AAX01"): [{"id": "n1"}]}, allow=False)  # 11 -> 11
        check_drop(self.tmp / "empty", {("cse", "AAX01"): q(1)}, {}, allow=False)  # first run: nothing on disk


if __name__ == "__main__":
    unittest.main()
