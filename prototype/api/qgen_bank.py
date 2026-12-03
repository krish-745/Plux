"""The GENERATE_QUESTION toggle: which question bank the app serves.

GENERATE_QUESTION=off (the default) is the old architecture: only the questions already in the KB (kg_questions and
kg_answers: past papers, tutorials, assignments and the earlier derived set). Nothing generated is loaded, and no
question-generation call is ever made.

GENERATE_QUESTION=on adds the generated items that passed the judge pipeline (docs/architecture/question-generation,
app/qgen) to that same bank: rows of `question_candidates` with status `verified` or `reviewed`. They join the
planner's graph as question nodes with a `tests` edge to their skill (pg_graph.load) and the item store that serves
text, keys and solutions (kg_read.preload), so practice, grading and evidence work on them unchanged. The KB's
questions stay; generated ones are added, never swapped in.

Generation itself stays an explicit, offline step (`python -m app.qgen bank ...`): turning this on never spends
tokens. The toggle is read when the bank loads, so a change needs an api restart (`docker compose up -d api`).
"""

from __future__ import annotations

import json
import os
from typing import Any

ON = ("1", "on", "true", "yes")
STATUSES = ("verified", "reviewed")
FORMAT = {"mcq_single": "mcq", "mcq_multi": "msq", "numeric": "numeric"}   # code_trace: below
LETTERS = "ABCDEFGH"


def enabled() -> bool:
    return (os.environ.get("GENERATE_QUESTION") or "off").strip().lower() in ON


def mode() -> str:
    return "on" if enabled() else "off"


def fetch(cur: Any) -> list[dict]:
    """Accepted generated items, or [] when the toggle is off or the pool table doesn't exist yet."""
    if not enabled():
        return []
    cur.execute("SELECT to_regclass('question_candidates') IS NOT NULL AS ok")
    r = cur.fetchone()
    if not (r["ok"] if isinstance(r, dict) else r[0]):
        return []
    cur.execute("""SELECT id, skill, band, type, item, difficulty, provenance FROM question_candidates
                   WHERE status = ANY(%s) AND item IS NOT NULL ORDER BY id""", (list(STATUSES),))
    out = []
    for row in cur.fetchall():
        row = dict(row)
        for k in ("item", "provenance"):
            if isinstance(row.get(k), str):
                row[k] = json.loads(row[k])
        out.append(row)
    return out


def fmt(row: dict) -> str:
    it = row["item"]
    if row["type"] == "code_trace":
        return "mcq" if it.get("options") else "code"   # a typed code output isn't gradable by code: solution only
    return FORMAT.get(row["type"], "short")


def kg_row(row: dict) -> dict:
    """The row shape kg_read serves (kg_questions joined with kg_answers)."""
    it = row["item"]
    opts = [o["text"] for o in it.get("options") or []]
    keys = [LETTERS[i] for i, o in enumerate(it.get("options") or []) if o.get("is_key")]
    key = it.get("key") or {}
    if opts:
        answer = ", ".join(keys)
    elif row["type"] == "numeric":
        answer = repr(float(key["value"])) if isinstance(key.get("value"), (int, float)) else ""
    else:
        answer = key.get("text") or ""
    d = float(row.get("difficulty") or 0.5)
    return {"id": row["id"], "format": fmt(row), "question_text": it["stem"],
            "difficulty": max(1, min(10, round(1 + 9 * d))),   # the pool's 0..1 on the KB's 1..10 rank
            "source": "derived", "stem_text": None, "options": opts or None, "answer": answer,
            "solution": " ".join(it.get("solution_steps") or []), "generated": True,
            "provenance": row.get("provenance") or {}}


def source(row: dict) -> dict:
    """Where a generated item came from, for the student's "From:" line (plan §6): the notes it is grounded in."""
    from prototype.api import sources

    s = sources.blank("note", None)
    used = (row.get("provenance") or {}).get("from_source") or []
    locs = [u.get("locator") for u in used if u.get("locator")]
    if locs:
        s.update(recorded=True, label=" · ".join(dict.fromkeys(locs)),
                 **{"from": sorted({u.get("source") for u in used if u.get("source")})})
    return s
