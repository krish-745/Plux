import json
from pathlib import Path

from bank.common import OUT as BANK_OUT, band, check_item
from bank.mocks.gate import FORM_QUOTAS, TECH_SECTIONS, build_forms as build_gate_forms
from bank.mocks.quant import build_forms as build_quant_forms

MOCKS_OUT = Path(__file__).resolve().parent / "out"
SEED_CS = Path(__file__).resolve().parents[2] / "seed_data" / "kg" / "cs"


def _load_all_bank_items():
    by_id = {}
    for p in BANK_OUT.glob("*.jsonl"):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                it = json.loads(line)
                by_id[it["id"]] = it
    return by_id


def test_gate_mocks():
    forms = build_gate_forms(0)
    assert forms == build_gate_forms(0)
    assert len(forms) == 3

    seed_qs = {q["id"]: q for q in json.loads((SEED_CS / "kg_questions.json").read_text(encoding="utf-8"))}
    bank_items = _load_all_bank_items()
    valid_ids = set(seed_qs) | set(bank_items)

    seen_across_forms = set()
    for idx, form in enumerate(forms, 1):
        assert form["label"] == "reported format"
        assert form["total_marks"] == 100
        assert form["gaps"]
        secs = {s["name"]: s["items"] for s in form["sections"]}
        assert set(secs) == {"General Aptitude", "Technical"}

        ga = secs["General Aptitude"]
        tech = secs["Technical"]
        assert len(ga) == 10
        assert sum(1 for x in ga if x["marks"] == 1) == 5
        assert sum(1 for x in ga if x["marks"] == 2) == 5
        assert len(tech) == 55
        assert sum(1 for x in tech if x["marks"] == 1) == 25
        assert sum(1 for x in tech if x["marks"] == 2) == 30

        all_items = ga + tech
        assert len(all_items) == 65
        assert sum(x["marks"] for x in all_items) == 100
        ids = [x["id"] for x in all_items]
        assert len(ids) == len(set(ids))
        for x in all_items:
            assert x["id"] in valid_ids
            if x["format"] == "mcq":
                assert abs(x["negative"] - round(x["marks"] / 3, 4)) < 1e-6
            else:
                assert x["format"] in ("msq", "numeric")
                assert x["negative"] == 0

        for sec in TECH_SECTIONS:
            expected_n = sum(FORM_QUOTAS[idx - 1][sec])
            assert form["section_counts"][sec] == expected_n
        seen_across_forms.update(ids)

        written = (MOCKS_OUT / f"gate_form_{idx}.json").read_bytes()
        expected = (json.dumps(form, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        assert written == expected

    # Zero overlap across the 3 forms (195 unique items)
    assert len(seen_across_forms) == 195


def test_quant_mocks_and_sprint():
    forms, sprint_items = build_quant_forms(0)
    assert (forms, sprint_items) == build_quant_forms(0)
    assert len(forms) == 3
    assert len(sprint_items) == 240
    assert len({it["id"] for it in sprint_items}) == 240
    assert len({it["question_text"] for it in sprint_items}) == 240

    for it in sprint_items:
        assert it["family"] == "mental_maths_sprint"
        assert it["format"] == "mcq"
        assert check_item(it) == []

    probs = {json.loads(l)["id"]: json.loads(l) for l in (BANK_OUT / "probability.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    seqs = {json.loads(l)["id"]: json.loads(l) for l in (BANK_OUT / "sequences.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    sprint_by_id = {it["id"]: it for it in sprint_items}
    scenario_path = MOCKS_OUT.parents[1] / "games" / "market_making" / "scenarios.json"
    scenarios = {s["description"]: s for s in json.loads(scenario_path.read_text(encoding="utf-8"))}
    scenario_refs = set()

    seen_across_forms = set()
    for idx, form in enumerate(forms, 1):
        secs = {s["name"]: s for s in form["sections"]}
        assert set(secs) == {"Mental Maths Sprint", "Probability and Expected Value", "Sequences", "Market-Making Round"}
        sp = secs["Mental Maths Sprint"]["items"]
        pr = secs["Probability and Expected Value"]["items"]
        sq = secs["Sequences"]["items"]
        mm = secs["Market-Making Round"]

        assert len(sp) == 80 and all(x["id"] in sprint_by_id and x["marks"] == 1 and x["negative"] == 1 for x in sp)
        assert len(pr) == 15 and all(x["id"] in probs for x in pr)
        assert sum(1 for x in pr if band(probs[x["id"]]["difficulty_raw"]) in ("medium", "hard")) >= 12
        assert len(sq) == 10 and all(x["id"] in seqs for x in sq)
        assert mm["modality"] == "M20" and mm["items"] == [] and "placeholder" not in mm
        scenario_ref = mm["scenario_ref"]
        assert scenarios[scenario_ref]["turns"] > 0
        scenario_refs.add(scenario_ref)

        ids = [x["id"] for x in sp + pr + sq]
        assert len(ids) == 105 and len(set(ids)) == 105
        seen_across_forms.update(ids)

        written = (MOCKS_OUT / f"quant_form_{idx}.json").read_bytes()
        expected = (json.dumps(form, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        assert written == expected

    # Zero overlap across the 3 forms (315 unique items)
    assert len(seen_across_forms) == 315
    assert len(scenario_refs) == len(forms)

    # Verify mental_maths_sprint.jsonl matches written bytes
    written_sprint = (BANK_OUT / "mental_maths_sprint.jsonl").read_bytes()
    expected_sprint = "".join(json.dumps(it, ensure_ascii=False, sort_keys=True) + "\n" for it in sorted(sprint_items, key=lambda x: x["id"])).encode("utf-8")
    assert written_sprint == expected_sprint
