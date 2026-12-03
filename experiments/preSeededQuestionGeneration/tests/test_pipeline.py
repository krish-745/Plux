"""Planted-defect mutant tests (100% catch rate) + 24 gold items + orchestrator tests.

Runnable via both `pytest` and stdlib `python3 -m unittest`.
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parents[1]
if str(EXP_DIR) not in sys.path:
    sys.path.insert(0, str(EXP_DIR))

import qgen_cli as cli  # noqa: E402
import verify_code as vc  # noqa: E402

GOLD_PATH = Path(__file__).resolve().parent / "gold_items.json"


def _load_gold() -> tuple[dict[str, dict[str, str]], list[dict]]:
    data = json.loads(GOLD_PATH.read_text(encoding="utf-8"))
    return data["chunks"], data["items"]


class TestGoldItems(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.chunks, cls.items = _load_gold()

    def test_exact_24_gold_items_two_per_skill(self) -> None:
        skills_cfg = cli.load_skills()["skills"]
        self.assertEqual(len(skills_cfg), 12)
        self.assertEqual(len(self.items), 24)
        counts: dict[str, int] = {}
        for it in self.items:
            counts[it["skill"]] = counts.get(it["skill"], 0) + 1
        for s in skills_cfg:
            self.assertEqual(counts.get(s["id"], 0), 2, f"Expected 2 gold items for {s['id']}")

    def test_all_24_gold_items_pass_checks(self) -> None:
        for idx, it in enumerate(self.items):
            sid = it["skill"]
            if it["track"] == "A":
                ok, reasons, notes = cli.check_track_a_item(it, self.chunks[sid])
                self.assertTrue(ok, f"Gold item #{idx} ({sid}, Track A) failed: {reasons} {notes}")
            else:
                res = vc.verify_track_b_item(it, source_texts=self.chunks[sid])
                self.assertTrue(res.ok, f"Gold item #{idx} ({sid}, Track B) failed: {res.reasons} {res.notes}")
                self.assertTrue(res.code_verified, f"Gold item #{idx} ({sid}, Track B) has no code_verified proof")


class TestPlantedMutants(unittest.TestCase):
    """Every mutant listed in PLAN.md must be caught 100% by deterministic code checks."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.chunks, cls.items = _load_gold()
        cls.mcq_a = next(i for i in cls.items if i["track"] == "A" and i["type"] == "mcq_single" and not i.get("tf"))
        cls.tf_a = next(i for i in cls.items if i["track"] == "A" and i.get("tf"))
        cls.num_a = next(i for i in cls.items if i["track"] == "A" and i["type"] == "numeric")
        cls.js_b = next(i for i in cls.items if i["track"] == "B" and i.get("code_lang") == "js")
        cls.dom_b = next(i for i in cls.items if i["track"] == "B" and i.get("code_lang") == "js_dom")
        cls.num_b = next(i for i in cls.items if i["track"] == "B" and i["type"] == "numeric" and not i.get("code"))

    def test_mutant_two_keys_mcq(self) -> None:
        m = copy.deepcopy(self.mcq_a)
        m["options"][1]["is_key"] = True
        ok, reasons, _ = cli.check_track_a_item(m, self.chunks[m["skill"]])
        self.assertFalse(ok)
        self.assertIn("two_keys", reasons)

    def test_mutant_wrong_tf_key_and_shape(self) -> None:
        # Both True and False marked as key
        m1 = copy.deepcopy(self.tf_a)
        for o in m1["options"]:
            o["is_key"] = True
        ok1, r1, _ = cli.check_track_a_item(m1, self.chunks[m1["skill"]])
        self.assertFalse(ok1)
        self.assertIn("two_keys", r1)

        # No key on T/F
        m2 = copy.deepcopy(self.tf_a)
        for o in m2["options"]:
            o["is_key"] = False
        ok2, r2, _ = cli.check_track_a_item(m2, self.chunks[m2["skill"]])
        self.assertFalse(ok2)
        self.assertIn("no_key", r2)

        # Wrong label on T/F
        m3 = copy.deepcopy(self.tf_a)
        m3["options"][0]["text"] = "Yes"
        ok3, r3, _ = cli.check_track_a_item(m3, self.chunks[m3["skill"]])
        self.assertFalse(ok3)
        self.assertIn("tf_option_labels", r3)

    def test_mutant_key_longest(self) -> None:
        m = copy.deepcopy(self.mcq_a)
        for o in m["options"]:
            if o["is_key"]:
                o["text"] = "Synchronous code runs completely, then the entire microtask queue drains including Promise callbacks, and finally the setTimeout macrotask callback runs"
            else:
                o["text"] = "Timer first"
        m["options"][2]["text"] = "Promise first"
        m["options"][3]["text"] = "Random order"
        ok, reasons, _ = cli.check_track_a_item(m, self.chunks[m["skill"]])
        self.assertFalse(ok)
        self.assertIn("longest_is_key", reasons)

    def test_mutant_answer_leak_in_stem(self) -> None:
        m = copy.deepcopy(self.mcq_a)
        m["stem"] = m["stem"] + " (Hint: the correct answer is option A.)"
        ok, reasons, _ = cli.check_track_a_item(m, self.chunks[m["skill"]])
        self.assertFalse(ok)
        self.assertIn("answer_in_stem", reasons)

    def test_mutant_missing_quote_and_fabricated_quote(self) -> None:
        m1 = copy.deepcopy(self.num_a)
        m1["source_spans"] = []
        ok1, r1, _ = cli.check_track_a_item(m1, self.chunks[m1["skill"]])
        self.assertFalse(ok1)
        self.assertIn("no_source", r1)

        m2 = copy.deepcopy(self.num_a)
        m2["source_spans"] = [{"chunk_id": "c1", "quote": "This completely fabricated quote does not exist anywhere in the card."}]
        ok2, r2, _ = cli.check_track_a_item(m2, self.chunks[m2["skill"]])
        self.assertFalse(ok2)
        self.assertIn("quote_not_in_source", r2)

    def test_mutant_check_expr_mismatch_and_missing(self) -> None:
        m1 = copy.deepcopy(self.num_a)
        m1["check_expr"] = "999 + 1"
        ok1, r1, _ = cli.check_track_a_item(m1, self.chunks[m1["skill"]])
        self.assertFalse(ok1)
        self.assertIn("wrong_key", r1)

        m2 = copy.deepcopy(self.num_a)
        m2["check_expr"] = None
        ok2, r2, _ = cli.check_track_a_item(m2, self.chunks[m2["skill"]])
        self.assertFalse(ok2)
        self.assertIn("missing_check_expr", r2)

    def test_mutant_units_dropped(self) -> None:
        m = copy.deepcopy(self.num_a)
        m["key"]["unit"] = ""
        ok, reasons, _ = cli.check_track_a_item(m, self.chunks[m["skill"]])
        self.assertFalse(ok)
        self.assertIn("units_dropped", reasons)

    def test_mutant_js_snippet_output_mismatch(self) -> None:
        m = copy.deepcopy(self.js_b)
        m["key"]["value"] = 999
        m["check_expr"] = "999"
        res = vc.verify_track_b_item(m)
        self.assertFalse(res.ok)
        self.assertIn("code_output_mismatch", res.reasons)

    def test_mutant_js_dom_snippet_output_mismatch(self) -> None:
        m = copy.deepcopy(self.dom_b)
        m["expected_output"] = "99"
        res = vc.verify_track_b_item(m)
        self.assertFalse(res.ok)
        self.assertIn("code_output_mismatch", res.reasons)

    def test_mutant_missing_licence_or_reference(self) -> None:
        m1 = copy.deepcopy(self.num_b)
        del m1["reference"]
        res1 = vc.verify_track_b_item(m1)
        self.assertFalse(res1.ok)
        self.assertIn("missing_reference", res1.reasons)

        m2 = copy.deepcopy(self.num_b)
        m2["reference"]["licence"] = ""
        res2 = vc.verify_track_b_item(m2)
        self.assertFalse(res2.ok)
        self.assertIn("missing_licence", res2.reasons)

    def test_mutant_licence_gate_open_only_blocks_pyq(self) -> None:
        pyq = next(i for i in self.items if i["track"] == "B" and i["reference"]["licence_class"] == "rewrite_of_public")
        res = vc.verify_track_b_item(pyq, gate_mode="open_only")
        self.assertFalse(res.ok)
        self.assertIn("licence_gate_blocked", res.reasons)

    def test_mutant_anonymity_violation(self) -> None:
        m = copy.deepcopy(self.num_a)
        m["stem"] += " See /Users/student/notes.pdf for details."
        ok, reasons, _ = cli.check_track_a_item(m, self.chunks[m["skill"]])
        self.assertFalse(ok)
        self.assertIn("anonymity", reasons)

    def test_mutant_hardcoded_option_letter_in_solution(self) -> None:
        m = copy.deepcopy(self.mcq_a)
        m["solution_steps"].append("Therefore Option A is correct and B is wrong.")
        ok, reasons, _ = cli.check_track_a_item(m, self.chunks[m["skill"]])
        self.assertFalse(ok)
        self.assertIn("hardcoded_option_letter", reasons)


class TestOrchestratorLogic(unittest.TestCase):
    def test_plan_counts_144_per_track(self) -> None:
        slots_a = cli.build_plan("A")
        slots_b = cli.build_plan("B")
        self.assertEqual(len(slots_a), 144)
        self.assertEqual(len(slots_b), 144)
        # MSQ only at levels 7 and 10
        msq_levels = {s["level"] for s in slots_a if s["type"] == "mcq_multi"}
        self.assertTrue(msq_levels.issubset({7, 10}))
        self.assertGreater(len([s for s in slots_a if s["type"] == "mcq_multi"]), 0)

    def test_solver_tally_rules(self) -> None:
        _, items = _load_gold()
        num = next(i for i in items if i["type"] == "numeric" and i["skill"] == "x_binary_search" and i["track"] == "A")
        v_pass = cli.tally_solves(num, [
            {"order": [], "reply": {"answerable": True, "value": 11}},
            {"order": [], "reply": {"answerable": True, "value": 11}},
        ])
        self.assertEqual(v_pass["status"], "pass")

        v_split = cli.tally_solves(num, [
            {"order": [], "reply": {"answerable": True, "value": 11}},
            {"order": [], "reply": {"answerable": True, "value": 10}},
        ])
        self.assertEqual(v_split["status"], "need_third")

        v_third = cli.tally_solves(num, [
            {"order": [], "reply": {"answerable": True, "value": 11}},
            {"order": [], "reply": {"answerable": True, "value": 10}},
            {"order": [], "reply": {"answerable": True, "value": 11}},
        ])
        self.assertEqual(v_third["status"], "pass")

    def test_judge_tally_and_skill_fit_never_repaired(self) -> None:
        def make_vote(overrides: dict[str, str] | None = None) -> dict:
            ov = overrides or {}
            return {"criteria": [{"id": c, "evidence": "ok", "verdict": ov.get(c, "yes")} for c in cli.CRITERIA]}

        # Unanimous pass
        self.assertEqual(cli.tally_judges([make_vote(), make_vote()])["status"], "pass")
        # 2-vote split needs 3rd vote
        self.assertEqual(cli.tally_judges([make_vote(), make_vote({"grounded": "no"})])["status"], "need_third")
        # 2-1 hard split needs escalation
        res_esc = cli.tally_judges([make_vote(), make_vote(), make_vote({"grounded": "no"})])
        self.assertEqual(res_esc["status"], "need_escalation")
        self.assertEqual(res_esc["escalate_criteria"], ["grounded"])
        # Escalation passes
        res_esc_ok = cli.tally_judges([make_vote(), make_vote(), make_vote({"grounded": "no"})], {"grounded": True})
        self.assertEqual(res_esc_ok["status"], "pass")
        # Soft clear_stem fail -> repair
        res_rep = cli.tally_judges([make_vote({"clear_stem": "no"}), make_vote({"clear_stem": "no"})])
        self.assertEqual(res_rep["status"], "repair")
        # Soft skill_fit fail -> reject (never repaired)
        res_sf = cli.tally_judges([make_vote({"skill_fit": "no"}), make_vote({"skill_fit": "no"})])
        self.assertEqual(res_sf["status"], "reject")

    def test_export_produces_valid_kg_rows(self) -> None:
        _, items = _load_gold()
        rows = [
            cli.make_candidate_row(
                it,
                track=it["track"],
                verdicts={"code_verified": ["safe_eval"]} if it["track"] == "B" else {"status": "pass"},
                provenance_extra={"reference": it["reference"]} if "reference" in it else {},
            )
            for it in items
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            cli.export_bank(rows, out_dir=out_dir)
            kg_rows = json.loads((out_dir / "kg_rows.json").read_text(encoding="utf-8"))
            self.assertEqual(len(kg_rows), 24)
            for kr in kg_rows:
                self.assertIn(kr["difficulty"], {3, 5, 7, 10})
                self.assertIn(kr["format"], {"mcq", "msq", "numeric"})
            self.assertTrue((out_dir / "questions.jsonl").exists())
            self.assertTrue((out_dir / "questions.csv").exists())
            self.assertTrue((out_dir / "report.md").exists())

    def test_all_12_skill_cards_valid_and_clean(self) -> None:
        skills_cfg = cli.load_skills()["skills"]
        expected_chunks = {f"c{i}" for i in range(1, 9)}
        for s in skills_cfg:
            card_path = EXP_DIR / s["card_path"]
            self.assertTrue(card_path.exists(), f"Missing card: {card_path}")
            chunks = cli.parse_card(card_path)
            self.assertEqual(set(chunks.keys()), expected_chunks, f"Card {s['id']} chunks mismatch: {sorted(chunks)}")
            text = card_path.read_text(encoding="utf-8")
            for pat in vc.PII_PATTERNS:
                self.assertIsNone(pat.search(text), f"Anonymity/PII pattern matched in {card_path}")


if __name__ == "__main__":
    unittest.main()
