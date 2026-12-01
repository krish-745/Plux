"""Fixed cases and gate checks for the unpublished candidate."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from bank.common import check_item, leaf_skills
from kg.gates.g1_shape import check
from .candidate import agree, generate
from .regenerate import ROOT, build_drafts, output_path


class CandidateTest(unittest.TestCase):
    def test_fixed_answer_keys_and_deterministic_rows(self):
        items = generate()
        self.assertEqual(items, generate())
        self.assertEqual([row["answer"] for row in items],
                         ["5", "4", "11", "0", "-12", "-1.375", ["A", "D"], ["B", "D"], ["A", "C"]])
        self.assertEqual(Counter((row["proposal_marks"], row["format"]) for row in items),
                         {(1, "numeric"): 6, (2, "msq"): 3})
        self.assertEqual(len({row["id"] for row in items}), 9)
        self.assertEqual(len({row["question_text"] for row in items}), 9)

    def test_seed_shape_and_known_skills(self):
        for row in generate():
            with self.subTest(item=row["id"]):
                self.assertIn(row["tests"][0]["skill"], leaf_skills("cs"))
                self.assertTrue(row["solution"])
                self.assertEqual(check({**row, "kind": "question"}, row), [])
                if row["format"] == "numeric":
                    self.assertEqual(check_item(row), [])
                    self.assertRegex(row["answer"], r"^-?\d+(\.\d+)?$")
                    if "." in row["answer"]:
                        self.assertIn("three decimal places", row["question_text"])
                else:
                    self.assertEqual(len(set(row["options"])), 4)
                    self.assertEqual(len(row["answer"]), 2)

    def test_disagreement_fails_closed(self):
        with self.assertRaises(ValueError):
            agree(["A"], ["B"])

    def test_outside_path_and_symlink(self):
        with TemporaryDirectory() as temporary:
            outside = Path(temporary) / "draft"
            self.assertEqual(output_path(outside), outside.resolve())
            (Path(temporary) / "repo").symlink_to(ROOT, target_is_directory=True)
            with self.assertRaises(ValueError):
                output_path(Path(temporary) / "repo" / "unshipped")

    def test_candidate_forms_rebuild_without_changing_builder(self):
        from bank.mocks import gate

        original = deepcopy(gate.FORM_QUOTAS)
        first = build_drafts()
        self.assertEqual(first, build_drafts())
        self.assertEqual(gate.FORM_QUOTAS, original)
        self.assertEqual(len(first), 3)
        included = {item["id"] for form in first for section in form["sections"] for item in section["items"]}
        ambiguous_tcp = {"g_cs_core2_0040", "g_cs_core2_0046", "g_cs_core2_0047", "g_cs_core2_0048"}
        self.assertTrue(ambiguous_tcp.isdisjoint(included))


if __name__ == "__main__":
    unittest.main()
