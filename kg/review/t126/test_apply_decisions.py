"""Tests for applying offline T126 review exports to isolated target copies."""

from __future__ import annotations

import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from kg.review.t126.apply_decisions import FORMAT, Refusal, _load_export, apply_export


ROOT = Path(__file__).resolve().parents[3]
TARGETS = (
    Path("kg/node_summaries/summaries.jsonl"),
    Path("kg/me/prerequisite_proposals.jsonl"),
    Path("kg/cs/goals.json"),
    Path("kg/common/goals.json"),
)


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _copy_targets(destination: Path) -> None:
    for relative in TARGETS:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, target)


def _fixture(root: Path) -> dict:
    summaries = _jsonl(root / TARGETS[0])
    summary_a, summary_b = summaries[:2]
    prerequisites = _jsonl(root / TARGETS[1])
    edges = [(row["id"], required) for row in prerequisites for required in row["requires"]]
    edge_a, edge_b = edges[:2]
    cs_goals = json.loads((root / TARGETS[2]).read_text(encoding="utf-8"))
    common_goals = json.loads((root / TARGETS[3]).read_text(encoding="utf-8"))
    cs_goal = next(goal for goal in cs_goals if goal["skills"])
    common_goal = next(goal for goal in common_goals if goal["skills"])
    cs_link = cs_goal["skills"][0]
    common_link = common_goal["skills"][0]
    return {
        "format": FORMAT,
        "reviewer_handle": "reviewer-test",
        "decisions": [
            {
                "kind": "summary", "graph": summary_a["graph"], "id": summary_a["id"],
                "verdict": "approved", "reviewer_handle": "reviewer-test", "reason": "",
                "proposed": summary_a["summary"],
                "edited": "Approved summary text describes the reviewed concept with enough context for learners to understand its purpose and relationship to nearby ideas.",
            },
            {
                "kind": "summary", "graph": summary_b["graph"], "id": summary_b["id"],
                "verdict": "rejected", "reviewer_handle": "reviewer-test", "reason": "Needs evidence.",
                "proposed": summary_b["summary"], "edited": "This rejected edit is ignored.",
            },
            {
                "kind": "prerequisite", "graph": "me", "id": edge_a[0], "required_skill_id": edge_a[1],
                "verdict": "approved", "reviewer_handle": "reviewer-test", "reason": "",
            },
            {
                "kind": "prerequisite", "graph": "me", "id": edge_b[0], "required_skill_id": edge_b[1],
                "verdict": "rejected", "reviewer_handle": "reviewer-test", "reason": "Wrong order.",
            },
            {
                "kind": "weight", "graph": cs_link.get("graph", "cs"), "id": cs_link["skill"],
                "required_skill_id": cs_goal["id"], "verdict": "approved", "reviewer_handle": "reviewer-test",
                "edited": "0.25", "edited_weight": "0.25", "current_weight": str(cs_link["w"]), "reason": "",
            },
            {
                "kind": "weight", "graph": common_link.get("graph", "common"), "id": common_link["skill"],
                "required_skill_id": common_goal["id"], "verdict": "rejected", "reviewer_handle": "reviewer-test",
                "edited": "0.5", "edited_weight": "0.5", "current_weight": str(common_link["w"]), "reason": "Keep original.",
            },
        ],
    }


class ApplyDecisionsTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        _copy_targets(self.root)
        self.export = _fixture(self.root)

    def tearDown(self):
        self.temporary.cleanup()

    def test_original_quant_review_row_uses_goal_name(self):
        decision = {
            "kind": "weight", "graph": "cs", "id": "linear_systems",
            "required_skill_id": "", "context": "Quant", "goal": "Quant",
            "verdict": "approved", "reviewer_handle": "reviewer-test",
            "edited_weight": "0.4",
        }
        plan = apply_export(self.root, {"decisions": [decision]}, write=True)
        self.assertEqual(plan["counts"], {"weight:approved": 1})
        goals = json.loads((self.root / TARGETS[2]).read_text(encoding="utf-8"))
        quant = next(goal for goal in goals if goal["id"] == "goal_quant")
        link = next(link for link in quant["skills"] if link["skill"] == "linear_systems")
        self.assertEqual(link["review"], {"status": "approved", "by": "reviewer-test"})

    def test_counts_changes_idempotence_and_unrelated_rows(self):
        before = {relative: (self.root / relative).read_text(encoding="utf-8") for relative in TARGETS}
        plan = apply_export(self.root, self.export, write=True)
        self.assertEqual(plan["counts"], {
            "summary:approved": 1, "summary:rejected": 1,
            "prerequisite:approved": 1, "prerequisite:rejected": 1,
            "weight:approved": 1, "weight:rejected": 1,
        })
        after_first = {relative: (self.root / relative).read_text(encoding="utf-8") for relative in TARGETS}
        self.assertIn(Path("kg/me/rejected_prerequisites.jsonl").as_posix(), {
            path.relative_to(self.root).as_posix() for path in plan["changed"]
        })
        second = apply_export(self.root, self.export, write=True)
        self.assertEqual(second["changed"], {})
        self.assertEqual(after_first, {relative: (self.root / relative).read_text(encoding="utf-8") for relative in TARGETS})

        summary_rows = _jsonl(self.root / TARGETS[0])
        by_id = {(row["graph"], row["id"]): row for row in summary_rows}
        approved, rejected = self.export["decisions"][:2]
        self.assertEqual(by_id[(approved["graph"], approved["id"])]["summary"], approved["edited"])
        self.assertEqual(by_id[(approved["graph"], approved["id"])]["status"], "approved")
        self.assertEqual(by_id[(rejected["graph"], rejected["id"])]["summary"], rejected["proposed"])
        self.assertEqual(by_id[(rejected["graph"], rejected["id"])]["reason"], "Needs evidence.")
        original = _jsonl(ROOT / TARGETS[0])
        changed_ids = {(d["graph"], d["id"]) for d in self.export["decisions"] if d["kind"] == "summary"}
        for row in original:
            key = (row["graph"], row["id"])
            if key not in changed_ids:
                self.assertEqual(by_id[key], row)

    def test_unsure_is_listed_and_left_untouched(self):
        decision = dict(self.export["decisions"][0], verdict="unsure")
        before = (self.root / TARGETS[0]).read_text(encoding="utf-8")
        plan = apply_export(self.root, {"format": FORMAT, "reviewer_handle": "reviewer-test", "decisions": [decision]}, write=True)
        self.assertEqual(len(plan["unsure"]), 1)
        self.assertEqual(plan["changed"], {})
        self.assertEqual(before, (self.root / TARGETS[0]).read_text(encoding="utf-8"))

    def test_unknown_id_is_refused_without_writes(self):
        decision = dict(self.export["decisions"][0], id="not-a-real-summary")
        before = (self.root / TARGETS[0]).read_text(encoding="utf-8")
        with self.assertRaisesRegex(Refusal, "unknown summary id"):
            apply_export(self.root, {"format": FORMAT, "reviewer_handle": "reviewer-test", "decisions": [decision]}, write=True)
        self.assertEqual(before, (self.root / TARGETS[0]).read_text(encoding="utf-8"))

    def test_missing_handle_is_refused(self):
        decision = dict(self.export["decisions"][0], reviewer_handle="")
        with self.assertRaisesRegex(Refusal, "missing reviewer_handle"):
            apply_export(self.root, {"format": FORMAT, "reviewer_handle": "", "decisions": [decision]})

    def test_out_of_range_weight_is_refused(self):
        decision = dict(self.export["decisions"][4], edited="1.01", edited_weight="1.01")
        with self.assertRaisesRegex(Refusal, "within 0..1"):
            apply_export(self.root, {"format": FORMAT, "reviewer_handle": "reviewer-test", "decisions": [decision]})

    def test_empty_approved_summary_is_refused(self):
        decision = dict(self.export["decisions"][0], proposed=" ", edited="")
        with self.assertRaisesRegex(Refusal, "would be empty"):
            apply_export(self.root, {"format": FORMAT, "reviewer_handle": "reviewer-test", "decisions": [decision]})

    def test_rejected_decisions_require_a_reason(self):
        for index in (1, 3, 5):
            decision = dict(self.export["decisions"][index], reason=" ")
            with self.subTest(kind=decision["kind"]), self.assertRaisesRegex(Refusal, "requires a reason"):
                apply_export(self.root, {"format": FORMAT, "reviewer_handle": "reviewer-test", "decisions": [decision]})

    def test_csv_page_export_is_accepted(self):
        decision = dict(self.export["decisions"][0])
        columns = [
            "kind", "graph", "id", "name", "context", "proposed", "required_skill_id",
            "verdict", "reviewer_handle", "reason", "edited", "goal", "current_weight", "edited_weight",
        ]
        csv_path = self.root / "review.csv"
        with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerow({column: decision.get(column, "") for column in columns})
        export = _load_export(csv_path)
        plan = apply_export(self.root, export)
        self.assertIn(self.root / TARGETS[0], plan["changed"])
        self.assertEqual(plan["counts"]["summary:approved"], 1)


if __name__ == "__main__":
    unittest.main()
