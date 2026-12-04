import json
import unittest

from evals.t190.draft_quality import check_drafts, normalize_stem, read_drafts, token_key

PATH = "kg/common/common/courses/MAX01.json"
SKILL = "addition"
SOURCE = {
    SKILL: {
        "curriculum": {"path": PATH, "topic": "Addition"},
        "evidence": [{"kind": "reference", "url": "https://example.org/arithmetic"}],
    }
}


def draft(qid="g_a", question="Add 1 and 2.", **changes):
    return {
        "graph": "common",
        "draft": {
            "id": qid,
            "format": "mcq",
            "question_text": question,
            "solution": "1 + 2 = 3.",
            "reasoning_form": "compute",
            "tests": [{"skill": SKILL, "w": 1}],
            "needs_figure": False,
            "options": ["3", "2", "1", "4"],
            "answer": "A",
            "provenance": {"kind": "original", "reference": f"{PATH}#{SKILL}"},
            **changes,
        },
    }


def bank(stem):
    return [("cs", "known", token_key(stem), token_key(normalize_stem(stem)))]


class DraftQualityTest(unittest.TestCase):
    def test_clean_draft_passes(self):
        row, = check_drafts([draft()], [], SOURCE)
        self.assertEqual(row["verdict"], "pass")
        self.assertEqual(row["reasons"], [])
        self.assertEqual(row["sources"][SKILL]["curriculum"], f"{PATH}#{SKILL}")

    def test_reports_exact_and_normalized_dupes_in_both_inventories(self):
        rows = [
            draft(), draft("g_a", "Case 9 (transfer): ADD １ and 2?"),
            draft("g_c", "Add 1 and 3."), draft("g_d", "Add 1 and 3."),
        ]
        a, b, c, d = check_drafts(rows, bank("Add 1 and 2."), SOURCE)
        self.assertEqual(a["reasons"], ["draft_duplicate_id", "draft_normalized_duplicate",
                                       "v37_exact_duplicate"])
        self.assertEqual(b["reasons"], ["draft_duplicate_id", "draft_normalized_duplicate",
                                       "v37_normalized_duplicate"])
        self.assertEqual(c["duplicates"]["draft_exact_duplicate"], [4])
        self.assertEqual(d["duplicates"]["draft_exact_duplicate"], [3])
        self.assertTrue(all(row["verdict"] == "drop" for row in (a, b, c, d)))

    def test_preserves_changed_numbers_and_operators(self):
        rows = [draft(), draft("g_b", "Add 1 and -2."), draft("g_c", "Add 1 and 3.")]
        self.assertEqual([r["verdict"] for r in check_drafts(rows, [], SOURCE)], ["pass"] * 3)

    def test_key_format_and_source_faults_are_fix(self):
        rows = [
            draft(answer="A,C", solution="", provenance={}),
            draft("g_b", "Other prompt", options=["3", " ３", "2", "1"]),
            draft("g_c", "Another prompt", options=["3", "2", "1", "Alternative 4"]),
            draft("g_d", "Yet another", provenance={"kind": "original", "reference": f"{PATH}#another"}),
        ]
        result = check_drafts(rows, [], SOURCE)
        self.assertEqual([row["verdict"] for row in result], ["fix"] * 4)
        self.assertEqual(result[0]["reasons"],
                         ["invalid_key", "missing_solution_or_reasoning_form", "source_locator_missing"])
        self.assertEqual(result[1]["reasons"], ["ambiguous_options", "key_not_unique"])
        self.assertEqual(result[2]["reasons"], ["placeholder_options"])
        self.assertEqual(result[3]["reasons"], ["source_locator_unresolved"])

    def test_broken_manifest_and_wrong_skill_do_not_pass(self):
        bad_source = {SKILL: {**SOURCE[SKILL], "evidence": [{}]}}
        draft_row, = check_drafts([draft()], [], bad_source)
        self.assertEqual(draft_row["reasons"], ["source_locator_unresolved"])
        wrong_skill = draft(provenance={"kind": "original", "reference": PATH, "skill": "wrong"})
        draft_row, = check_drafts([wrong_skill], [], SOURCE)
        self.assertEqual(draft_row["reasons"], ["source_locator_unresolved"])

    def test_jsonl_keeps_each_unreadable_record_at_its_line(self):
        payload = b'broken\n\xff\n\n"\\ud800"\n' + json.dumps(draft()).encode() + b"\n"
        rows = check_drafts(read_drafts(payload), [], SOURCE)
        self.assertEqual([row["line"] for row in rows], [1, 2, 3, 4, 5])
        self.assertEqual([row["verdict"] for row in rows], ["drop"] * 4 + ["pass"])
        self.assertTrue(all(row["reasons"] == ["unreadable_draft"] for row in rows[:4]))


if __name__ == "__main__":
    unittest.main()
