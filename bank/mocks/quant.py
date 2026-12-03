"""Assemble 3 Quant online test forms and generate 240 sprint MCQ items."""
import json
from pathlib import Path
from random import Random

from bank.common import OUT as BANK_OUT, band, write_items
from bank.families.mental_maths.gen import generate as gen_mental_maths

MOCKS_OUT = Path(__file__).resolve().parent / "out"
SPRINT_SEEDS = (101, 202, 303)
# References into the reviewed M20 scenario bank, resolved only on the server.
MARKET_SCENARIOS = ("Abrupt price changes 1", "Abrupt price changes 2", "Abrupt price changes 3")


def build_sprint_items() -> tuple[list[dict], list[list[str]]]:
    """Generate 3 x 80 unique MCQ arithmetic sprint items via mental_maths.gen.generate."""
    seen_texts = set()
    all_sprint = []
    per_form_ids = []
    counter = 1
    for fseed in SPRINT_SEEDS:
        mcqs = [it for it in gen_mental_maths(fseed) if it["format"] == "mcq"]
        form_ids = []
        for it in mcqs:
            if it["question_text"] in seen_texts:
                continue
            seen_texts.add(it["question_text"])
            new_id = f"g_mental_maths_sprint_{counter:04d}"
            counter += 1
            copied = dict(it)
            copied["id"] = new_id
            copied["family"] = "mental_maths_sprint"
            all_sprint.append(copied)
            form_ids.append(new_id)
            if len(form_ids) == 80:
                break
        assert len(form_ids) == 80, f"Only found {len(form_ids)} unique sprint MCQs for seed {fseed}"
        per_form_ids.append(form_ids)
    return all_sprint, per_form_ids


def _load_bank(family: str) -> list[dict]:
    return [json.loads(l) for l in (BANK_OUT / f"{family}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def build_forms(seed: int = 0) -> tuple[list[dict], list[dict]]:
    rng = Random(seed)
    sprint_items, sprint_ids_per_form = build_sprint_items()

    probs = sorted(_load_bank("probability"), key=lambda x: x["id"])
    prob_mh = [p for p in probs if band(p["difficulty_raw"]) in ("medium", "hard")]
    prob_easy = [p for p in probs if band(p["difficulty_raw"]) == "easy"]
    rng.shuffle(prob_mh)
    rng.shuffle(prob_easy)

    seqs = sorted(_load_bank("sequences"), key=lambda x: x["id"])
    rng.shuffle(seqs)

    forms = []
    for idx in range(3):
        sprint_section = [
            {"id": iid, "format": "mcq", "marks": 1, "negative": 1}
            for iid in sprint_ids_per_form[idx]
        ]
        # 15 probability items: 13 medium/hard + 2 easy per form (disjoint across 3 forms)
        p_slice = prob_mh[idx * 13 : (idx + 1) * 13] + prob_easy[idx * 2 : (idx + 1) * 2]
        prob_section = [
            {"id": p["id"], "format": p["format"], "marks": 1, "negative": 0}
            for p in p_slice
        ]
        # 10 sequences items per form (disjoint across 3 forms)
        s_slice = seqs[idx * 10 : (idx + 1) * 10]
        seq_section = [
            {"id": s["id"], "format": s["format"], "marks": 1, "negative": 0}
            for s in s_slice
        ]
        forms.append({
            "name": f"Quant Online Test Form {idx + 1}",
            "label": "reported format",
            "sections": [
                {
                    "name": "Mental Maths Sprint",
                    "modality": "M21",
                    "time_limit_s": 480,
                    "items": sprint_section,
                },
                {
                    "name": "Probability and Expected Value",
                    "items": prob_section,
                },
                {
                    "name": "Sequences",
                    "items": seq_section,
                },
                {
                    "name": "Market-Making Round",
                    "modality": "M20",
                    "scenario_ref": MARKET_SCENARIOS[idx],
                    "items": [],
                },
            ],
            "total_questions": len(sprint_section) + len(prob_section) + len(seq_section),
            "total_marks": sum(x["marks"] for x in sprint_section + prob_section + seq_section),
        })
    return forms, sprint_items


def write_all(seed: int = 0) -> tuple[list[Path], Path]:
    forms, sprint_items = build_forms(seed)
    sprint_path = write_items("mental_maths_sprint", sprint_items)
    MOCKS_OUT.mkdir(parents=True, exist_ok=True)
    form_paths = []
    for idx, form in enumerate(forms, 1):
        p = MOCKS_OUT / f"quant_form_{idx}.json"
        p.write_bytes((json.dumps(form, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        form_paths.append(p)
    return form_paths, sprint_path


if __name__ == "__main__":
    write_all()
