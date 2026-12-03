"""GENERATE_QUESTION: off is the old bank (nothing generated is read); on adds judge-verified items that grade as before."""

from __future__ import annotations

import pytest

from prototype.api import qgen_bank
from prototype.api.grading import grade, parse_key


class Cur:
    """Records every query; answers the table check and the select."""

    def __init__(self, rows, table=True):
        self.rows, self.table, self.sql = rows, table, []

    def execute(self, sql, args=()):
        self.sql.append(sql)

    def fetchone(self):
        return {"ok": self.table}

    def fetchall(self):
        return self.rows


def _opt(text, key=False):
    return {"text": text, "is_key": key, "misconception": "" if key else "m"}


MCQ = {"id": "qg_1", "skill": "binary_arithmetic", "band": "medium", "type": "mcq_single", "difficulty": 0.5,
       "item": {"stem": "Add -53 and +28 in signed magnitude.", "options": [_opt("-81"), _opt("-25", True), _opt("+81")],
                "key": {"value": None, "tolerance": None, "unit": None, "text": None},
                "solution_steps": ["Subtract magnitudes.", "Keep the larger sign."]},
       "provenance": {"from_source": [{"locator": "CSX07 notes · page 141", "source": "n_1"}]}}
MSQ = {**MCQ, "id": "qg_2", "type": "mcq_multi",
       "item": {**MCQ["item"], "options": [_opt("a", True), _opt("b"), _opt("c", True)]}}
NUM = {**MCQ, "id": "qg_3", "type": "numeric",
       "item": {**MCQ["item"], "options": [], "key": {"value": 24, "tolerance": 0.01, "unit": "m/s^2", "text": None}}}
CODE = {**MCQ, "id": "qg_4", "type": "code_trace",
        "item": {**MCQ["item"], "options": [], "key": {"value": None, "tolerance": None, "unit": None, "text": "9"}}}


def test_off_is_the_default_and_reads_nothing(monkeypatch):
    monkeypatch.delenv("GENERATE_QUESTION", raising=False)
    cur = Cur([MCQ])
    assert qgen_bank.mode() == "off" and qgen_bank.fetch(cur) == [] and cur.sql == []


@pytest.mark.parametrize("value,on", [("on", True), ("ON", True), ("1", True), ("true", True), ("off", False),
                                      ("OFF", False), ("0", False), ("", False)])
def test_toggle_values(monkeypatch, value, on):
    monkeypatch.setenv("GENERATE_QUESTION", value)
    assert qgen_bank.enabled() is on


def test_on_reads_verified_items_and_survives_a_missing_table(monkeypatch):
    monkeypatch.setenv("GENERATE_QUESTION", "on")
    assert qgen_bank.fetch(Cur([MCQ], table=False)) == []
    cur = Cur([MCQ])
    assert [r["id"] for r in qgen_bank.fetch(cur)] == ["qg_1"]
    assert "status = ANY" in cur.sql[-1]


def test_generated_items_grade_with_the_existing_grader():
    r = qgen_bank.kg_row(MCQ)
    k = parse_key(r["format"], r["answer"], r["options"])
    assert r["format"] == "mcq" and k.gradable and grade(k, 1) is True and grade(k, 0) is False
    r = qgen_bank.kg_row(MSQ)
    k = parse_key(r["format"], r["answer"], r["options"])
    assert r["format"] == "msq" and grade(k, [0, 2]) is True and grade(k, [0]) is False
    r = qgen_bank.kg_row(NUM)    # the unit's "2" must not make the key look multi-part
    k = parse_key(r["format"], r["answer"], r["options"])
    assert k.gradable and grade(k, "24") is True and grade(k, "30") is False
    r = qgen_bank.kg_row(CODE)
    assert r["format"] == "code" and not parse_key(r["format"], r["answer"], r["options"]).gradable


def test_row_shape_matches_kg_read():
    r = qgen_bank.kg_row(MCQ)
    assert {"id", "format", "question_text", "difficulty", "source", "stem_text", "options", "answer",
            "solution"} <= set(r)
    assert r["difficulty"] == 6 and r["source"] == "derived" and r["solution"].startswith("Subtract")


def test_source_names_the_notes():
    s = qgen_bank.source(qgen_bank.kg_row(MCQ))
    assert s["recorded"] and s["label"] == "CSX07 notes · page 141" and s["from"] == ["n_1"]


def test_kg_read_serves_generated_items_only_when_on(monkeypatch):
    from prototype.api import kg_read

    rows = [{"id": "q_kb", "format": "mcq", "question_text": "kb", "difficulty": 3, "source": "pyq",
             "stem_text": None, "options": ["x", "y"], "answer": "A", "solution": None}]

    class DbCur(Cur):
        def fetchall(self):
            return rows if "FROM kg_questions" in self.sql[-1] else [MCQ]

    class Ctx:
        def __enter__(self):
            return DbCur([])

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(kg_read.db, "cursor", lambda: Ctx())
    monkeypatch.setenv("GENERATE_QUESTION", "off")
    kg_read.preload()
    assert kg_read.item_public("qg_1") is None and kg_read.item_public("q_kb")
    monkeypatch.setenv("GENERATE_QUESTION", "on")
    kg_read.preload()
    kg_read._sources.cache_clear()
    pub = kg_read.item_public("quiz_qg_1__binary_arithmetic")
    assert pub["text"].startswith("Add -53") and pub["gradable"] and "answer" not in pub
    assert pub["sources"][0]["label"] == "CSX07 notes · page 141"
    assert kg_read.item_reveal("qg_1")["answer"] == "B. -25"
    kg_read._ROWS = None
