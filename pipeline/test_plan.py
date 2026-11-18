"""Run: python -m unittest pipeline/test_plan.py

ocr_datalab.plan() on a small fake catalogue and inventory: graph scope, ME exclusions, old-code mapping,
and the join on the catalogue's own hash (repaired files hash differently now).
"""
import csv, json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import ocr_datalab as od  # noqa: E402
import paths  # noqa: E402
from codes import to_alias  # noqa: E402

CAT = ["path", "dept", "course_code", "type", "sha256_12"]
INV = ["path", "sha256", "catalog_sha12", "status", "course", "branch", "kind", "level"]


def write(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


class Plan(unittest.TestCase):
    def setUp(self):
        t = Path(tempfile.mkdtemp())
        self.raw, self.work, self.repo = t / "raw", t / "work", t / "repo"
        prog = {"program_id": "me", "semesters": {"2": [to_alias("ME1901")], "3": [to_alias("ME2900")]}}
        (self.repo / "kg" / "me").mkdir(parents=True)
        (self.repo / "kg" / "me" / "program.json").write_text(json.dumps(prog), encoding="utf-8")
        # (file, dept, code, type, catalogue hash, fresh hash, inventory course, branch, kind, level)
        files = [
            ("me_pyq.png", "ME", "ME2900", "pyq", "aaaaaaaaaaaa", "aaaaaaaaaaaa", "ME2900", "me", "pyq", "btech"),
            ("repaired.png", "ME", "ME2900", "notes", "bbbbbbbbbbbb", "ffffffffffff", "ME2900", "me", "notes", "btech"),
            ("mtech.png", "ME", "ME5101", "pyq", "cccccccccccc", "cccccccccccc", "ME5101", "pg", "pyq", "mtech"),
            ("lab.png", "ME", "ME2900", "pyq", "dddddddddddd", "dddddddddddd", "ME2900", "me", "lab", "btech"),
            ("old.png", "ME", "ME291", "pyq", "eeeeeeeeeeee", "eeeeeeeeeeee", "old:ME291", "me(old)", "pyq", "btech"),
            ("first_year.png", "ME", "ME1901", "pyq", "111111111111", "111111111111", "ME1901", "common", "pyq", "btech"),
            ("cs.png", "CS", "CS2900", "pyq", "222222222222", "222222222222", "CS2900", "cse", "pyq", "btech"),
        ]
        write(self.raw / "catalog.csv", CAT, [dict(zip(CAT, (f[0], f[1], f[2], f[3], f[4]))) for f in files])
        write(self.work / "inventory_final.csv", INV,
              [dict(zip(INV, (f[0], f[5] + "0" * 52, f[4], "checked", f[6], f[7], f[8], f[9]))) for f in files])
        write(self.work / "old_code_mapping.csv", ["old_code", "mapped_to", "confirmed_by"],
              [{"old_code": "ME291", "mapped_to": "ME2900", "confirmed_by": "tech-1"}])

    def plan(self, graph="me"):
        with mock.patch.multiple(od, RAW=self.raw, WORK=self.work, REPO=self.repo, KG=self.repo / "kg", OUT=self.work / "02_ocr",
                                 INVENTORY=self.work / "inventory_final.csv"), mock.patch.object(paths, "GRAPH", graph):
            return {f["path"].name: f for f in od.plan()}

    def test_me_scope(self):
        got = self.plan()
        self.assertEqual(set(got), {"me_pyq.png", "repaired.png", "old.png", "first_year.png", "lab.png"})  # no M.Tech or CS
        self.assertEqual(got["me_pyq.png"]["scope"], "me")
        self.assertEqual((got["lab.png"]["kind"], got["me_pyq.png"]["kind"]), ("notes", "assessment"))  # ME labs are notes (2026-11-18)
        self.assertEqual(got["first_year.png"]["scope"], "common")

    def test_repaired_file_joins_on_catalogue_hash(self):
        self.assertEqual(self.plan()["repaired.png"]["sha"], "ffffffffffff" + "0" * 52)

    def test_confirmed_old_code_maps_to_current_course(self):
        self.assertEqual(self.plan()["old.png"]["hint"], "ME2900")

    def test_unconfirmed_old_code_keeps_its_old_hint(self):
        write(self.work / "old_code_mapping.csv", ["old_code", "mapped_to", "confirmed_by"],
              [{"old_code": "ME291", "mapped_to": "ME2900", "confirmed_by": ""}])
        self.assertEqual(self.plan()["old.png"]["hint"], "old:ME291")

    def test_catalogue_row_without_inventory_row_stops_the_plan(self):
        rows = list(csv.DictReader((self.raw / "catalog.csv").open(encoding="utf-8")))
        rows.append({"path": "lost.png", "dept": "ME", "course_code": "ME2900", "type": "pyq", "sha256_12": "999999999999"})
        write(self.raw / "catalog.csv", CAT, rows)
        with self.assertRaises(SystemExit) as e:
            self.plan()
        self.assertIn("lost.png", str(e.exception))

    def test_md_text_pairs_with_its_original_or_stands_alone(self):
        cat = list(csv.DictReader((self.raw / "catalog.csv").open(encoding="utf-8")))
        inv = list(csv.DictReader((self.work / "inventory_final.csv").open(encoding="utf-8")))
        for name, h, src in (("me_pyq.md", "333333333333", "me_pyq.png"), ("alone.md", "444444444444", "")):
            (self.raw / name).write_text("# t\nSource: x\n<!-- page 1 -->\na\n<!-- page 2 -->\nb\n", encoding="utf-8")
            cat.append({"path": name, "dept": "ME", "course_code": "ME2900", "type": "ocr", "sha256_12": h, "source_path": src})
            inv.append({"path": name, "sha256": h + "0" * 52, "catalog_sha12": h, "status": "checked", "course": "ME2900",
                        "branch": "me", "kind": "pyq", "level": "btech"})
        write(self.raw / "catalog.csv", CAT + ["source_path"], cat)
        write(self.work / "inventory_final.csv", INV, inv)
        got = self.plan()
        self.assertNotIn("me_pyq.md", got)  # its original is listed and carries the text
        self.assertEqual(got["me_pyq.png"]["md"].name, "me_pyq.md")
        self.assertEqual((got["alone.md"]["md"].name, got["alone.md"]["pages"]), ("alone.md", 2))
        self.assertNotIn("md", got["repaired.png"])

    def test_misc_is_in_scope_but_dataset_images_and_student_reports_are_not(self):
        row = lambda p, k: {"path": p, "dept": "ME", "course_code": "ME3900", "type": "ocr", "ocr_kind": k}
        self.assertTrue(od.in_scope(row("courses/ME/ME3900/ocr/x/Other/Tutorial 3.md", "misc"), "ME"))
        for name in ("cast_def_0_12.md", "img_7.md", "student-work_3.md"):
            self.assertFalse(od.in_scope(row("courses/ME/ME3900/ocr/x/Other/" + name, "misc"), "ME"), name)

    def test_cs_graph_takes_cs_files_only(self):
        self.assertIn("cs.png", self.plan("cs"))
        self.assertNotIn("me_pyq.png", self.plan("cs"))


if __name__ == "__main__":
    unittest.main()
