"""T245: G3 receipts for the hand-written UPSC MCQs (families upsc_gs_mcq, csat_verbal) -> kg/upsc/keys.json.

Input: kg/upsc/data/blind_solves.jsonl, one row per item: {"id", "solvers": [label_a, label_b], "blind_answers": [a, b]},
from two independent models that saw only the stem and options. An item gets a receipt only when both blind answers equal
the stored key (kg/gates/keygates.py g3_verdict "pass"); the rest stay "proposed" and never reach a mock.
Run after the seed export, since the fingerprint covers the stored prompt: uv run --project kb python kg/upsc/make_keys.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "kg" / "gates"))
from keygates import g3_verdict, prompt_fingerprint  # noqa: E402

SEED = ROOT / "seed_data" / "kg" / "upsc"
AGREED = "2026-12-04"


def main():
    qs = {q["id"]: q for q in json.loads((SEED / "kg_questions.json").read_text(encoding="utf-8"))}
    ans = {a["question_id"]: a for a in json.loads((SEED / "kg_answers.json").read_text(encoding="utf-8"))}
    keys, counts = {}, {"pass": 0, "against key": 0, "no verdict": 0, "missing": 0}
    for line in (HERE / "data" / "blind_solves.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        q, a = qs.get(row["id"]), ans.get(row["id"])
        if not q or not a:
            counts["missing"] += 1
            continue
        verdict = g3_verdict(q["format"], a["answer"], *row["blind_answers"])
        counts[verdict] += 1
        if verdict == "pass":
            keys[row["id"]] = {"answer": a["answer"], "gate": "G3", "format": q["format"], "solvers": row["solvers"],
                               "agreed": AGREED, "matches": "stored key", "prompt_sha256": prompt_fingerprint(q, a, None),
                               "blind_answers": row["blind_answers"]}
    (HERE / "keys.json").write_text(json.dumps(keys, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(counts)


if __name__ == "__main__":
    main()
