"""G1: the blind solver on PYQs with a known key (plan §1, bar ≥ 95% on 40).

  python -m evals.qgen.build_g1 [--dsn postgresql://funda:funda@localhost:5433/funda] [--n 100]

Pulls keyed PYQs from the KB (single-letter MCQ keys, and numeric keys that parse as one number) into
evals/qgen/gold/g1.local.jsonl, which is gitignored: it holds institute exam text. Each row carries the primary skill
so the solver gets that skill's context pack. "Answer: X" lines inside the stem are cut before the solver sees it.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from app.qgen import prompts
from app.qgen.checks import close
from app.qgen.generate import user_prompt
from app.qgen.model import Ledger
from app.qgen.schema import SOLVE

FILE = Path(__file__).resolve().parent / "gold" / "g1.local.jsonl"
DSN = "postgresql://funda:funda@localhost:5433/funda"
ROMAN = {"i": "A", "ii": "B", "iii": "C", "iv": "D", "v": "E"}
LEAK = re.compile(r"\*{0,2}\s*(answer|ans|key)\s*[:\-]\s*\(?[a-e]\)?\s*\*{0,2}", re.I)
NUM = re.compile(r"^\s*(?:about|approx\.?|≈|~)?\s*(-?\d+(?:\.\d+)?)(?:\s*[a-zA-Z%/°Ωμ^0-9]*)?\s*$")


def letter(ans: str) -> str | None:
    a = ans.strip().strip("*").strip()
    m = re.fullmatch(r"\(?([a-eA-E])\)?\.?", a)
    if m:
        return m.group(1).upper()
    m = re.fullmatch(r"\(?(i{1,3}|iv|v)\)?\.?", a, re.I)
    return ROMAN.get(m.group(1).lower()) if m else None


def build(dsn: str, n: int) -> int:
    import psycopg
    from psycopg.rows import dict_row

    rows = []
    with psycopg.connect(dsn, row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT q.id, q.format, q.question_text AS text, a.answer,
                      (SELECT m.skill FROM kg_skill_material m WHERE m.item = q.id AND m.type = 'tests'
                       ORDER BY m.w DESC, m.skill LIMIT 1) AS skill
               FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id
               WHERE q.source = 'pyq' AND q.format IN ('mcq', 'numeric') AND coalesce(q.question_text, '') <> ''
               ORDER BY md5(q.id)""")
        for r in cur.fetchall():
            if not r["skill"]:
                continue
            text = LEAK.sub("", r["text"])
            if r["format"] == "mcq":
                k = letter(r["answer"])
                if k:
                    rows.append({"id": r["id"], "kind": "mcq", "skill": r["skill"], "stem": text, "key": k})
            else:
                m = NUM.match(r["answer"])
                if m:
                    rows.append({"id": r["id"], "kind": "numeric", "skill": r["skill"], "stem": text,
                                 "key": float(m.group(1))})
            if len(rows) >= n:
                break
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return len(rows)


def load() -> list[dict]:
    if not FILE.exists():
        return []
    return [json.loads(x) for x in FILE.read_text(encoding="utf-8").splitlines() if x.strip()]


G1_TASK = """<task role="solver">
Solve this exam question yourself. Use the chunks where they help; this question may need general knowledge of the
subject too. Work it out briefly in `work`, then answer.
- If it has lettered or numbered options, put the option's letter in `choice` (map (i), (ii), (iii), (iv) to A, B, C, D).
- If it asks for a number, put it in `value` and the unit in `unit`.

<item>
{item}
</item>
</task>"""


def solve(model, row: dict, dsn: str | None = None) -> bool | None:
    """One blind solve, compared with the key in code. Context: the skill's pack when the KB is reachable.
    None when the provider gave no answer: an outage or a spent key is not a wrong answer."""
    from app.qgen.context import make_pack

    pack = make_pack(row["skill"], row["skill"], [])
    try:
        import psycopg
        from psycopg.rows import dict_row

        from app.qgen import context

        with psycopg.connect(dsn or DSN, row_factory=dict_row) as conn, \
                conn.cursor() as cur:
            pack = context.from_kb(cur, row["skill"])
    except Exception:  # noqa: BLE001  the solve still runs without chunks
        pass
    r = Ledger().add(model.ask("solve", system=prompts.STATIC, user=user_prompt(pack, G1_TASK.format(item=row["stem"])),
                               schema=SOLVE, name="qgen_solve", effort="medium"))
    if not r.ok or not r.parsed:
        return None
    if row["kind"] == "mcq":
        got = [str(c).strip().strip("()").upper()[:3] for c in r.parsed.get("choice") or []]
        got = [ROMAN.get(c.lower(), c[:1]) for c in got]
        return got[:1] == [row["key"]]
    v = r.parsed.get("value")
    return isinstance(v, (int, float)) and close(float(v), row["key"], abs(row["key"]) * 0.02 or 0.01)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", default=DSN)
    ap.add_argument("--n", type=int, default=100)
    a = ap.parse_args()
    print(f"wrote {build(a.dsn, a.n)} rows to {FILE}")
