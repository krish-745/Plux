import json
from pathlib import Path

from bank.common import OUT as BANK_OUT, band, check_item
from bank.mocks.gate import FORM_QUOTAS, GA_QUOTAS, TECH_SECTIONS, build_forms as build_gate_forms
from bank.mocks.quant import build_forms as build_quant_forms
from kg.release import judge

MOCKS_OUT = Path(__file__).resolve().parent / "out"
SEED_CS = Path(__file__).resolve().parents[2] / "seed_data" / "kg" / "cs"
ROOT = Path(__file__).resolve().parents[2]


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
    held_path = ROOT / "kg" / "gates" / "held_generated_items.json"
    held_ids = set(json.loads(held_path.read_text(encoding="utf-8")).get("ids", []))
    machine_checked_ids = set()
    for graph_dir in sorted((ROOT / "seed_data" / "kg").iterdir()):
        if graph_dir.is_dir():
            machine_checked_ids.update(
                q["id"] for q, _fails, _code_key, _agreed, tier in judge(graph_dir.name)
                if tier == "machine-checked"
            )

    seen_across_forms = set()
    for idx, form in enumerate(forms, 1):
        assert form["label"] == "reported format"
        assert form["duration_minutes"] is None
        assert form["duration_note"] == "set by the product lead (T193 blueprint)"
        assert form["gaps"]
        short_slots = {(s["section"], s["marks"]): s["count"] for s in form["short_slots"]}
        assert len(short_slots) == len(form["short_slots"])
        assert all(count > 0 for count in short_slots.values())
        secs = {s["name"]: s["items"] for s in form["sections"]}
        assert set(secs) == {"General Aptitude", "Technical"}

        ga = secs["General Aptitude"]
        tech = secs["Technical"]
        for marks in (1, 2):
            ga_quota = sum(quota[marks - 1] for quota in GA_QUOTAS.values())
            ga_filled = sum(1 for x in ga if x["marks"] == marks)
            assert ga_filled + short_slots.get(("General Aptitude", marks), 0) == ga_quota

        all_items = ga + tech
        short_marks = sum(s["marks"] * s["count"] for s in form["short_slots"])
        assert form["total_marks"] == sum(x["marks"] for x in all_items)
        assert form["total_marks"] + short_marks == 100
        ids = [x["id"] for x in all_items]
        assert len(ids) == len(set(ids))
        for x in all_items:
            assert x["id"] in valid_ids
            assert x["tier"] == "machine-checked"
            assert x["id"] in machine_checked_ids
            assert x["id"] not in held_ids
            if x["format"] == "mcq":
                assert abs(x["negative"] - round(x["marks"] / 3, 4)) < 1e-6
            else:
                assert x["format"] in ("msq", "numeric")
                assert x["negative"] == 0

        for sec in TECH_SECTIONS:
            section_items = [x for x in tech if x["section"] == sec]
            assert form["section_counts"][sec] == len(section_items)
            for mark_index, marks in enumerate((1, 2)):
                expected_n = FORM_QUOTAS[idx - 1][sec][mark_index]
                filled_n = sum(1 for x in section_items if x["marks"] == marks)
                assert filled_n + short_slots.get((sec, marks), 0) == expected_n
        assert not seen_across_forms.intersection(ids)
        seen_across_forms.update(ids)

        written = (MOCKS_OUT / f"gate_form_{idx}.json").read_bytes()
        expected = (json.dumps(form, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        assert written == expected

    # The filtered pools never repeat an item across forms, even when slots are short.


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
