import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c12.gen import FAMILY, generate


EXPECTED = {
    ("mips_instruction_formats", "medium"),
    ("modular_inverse_crt", "medium"),
    ("monitors_condition_variables", "medium"),
    ("monitors_condition_variables", "hard"),
    ("multilevel_queue_scheduling", "medium"),
    ("multilevel_queue_scheduling", "hard"),
    ("multiplexing_ports", "medium"),
    ("multiplexing_ports", "hard"),
}


def test_requested_unit_band_coverage_and_numeric_receipts():
    items = generate(seed=0)
    coverage = Counter((item["tests"][0]["skill"], item["difficulty_raw"]) for item in items)
    assert coverage == Counter({(skill, 8 if band == "medium" else 12): 3 for skill, band in EXPECTED})
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert item["tolerance"] == 0
        assert set(item["hint"]) == {"nudge", "step"}
        expected_parts = {"concepts": 2, "length": 2, "insight": 2, "calculation": 2} if item["difficulty_raw"] == 8 else {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        assert item["difficulty_parts"] == expected_parts
        answer = int(item["answer"])
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)


def test_generated_rows_match_stored_rows_and_seed_is_deterministic():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    assert generate(seed=0) == items


def test_hand_checkable_mips_and_crt_answers():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    # PC+4=4004; target delta -32 bytes is -8 branch words.
    assert answers["g_quick_band3_c12_mips_instruction_formats_medium_01"] == "-8"
    # x=2+5t and 2+5t≡3 (mod 7), so t≡3 and x=17.
    assert answers["g_quick_band3_c12_modular_inverse_crt_medium_01"] == "17"


def test_monitor_race_mlfq_preemption_and_port_precedence_receipts():
    items = {item["id"]: item for item in generate(seed=0)}
    # B consumes P1's sole token after C1 is signalled; C1 rechecks empty and waits.
    monitor = items["g_quick_band3_c12_monitors_condition_variables_hard_01"]
    assert monitor["answer"] == "2"
    assert "C1:recheck-empty,wait" in monitor["solution"]
    assert "B:take,slots=0" in monitor["solution"]
    # A is preempted at t=3 with 3 units left in its level-1 quantum, resumes at t=5,
    # expires at t=10, then completes at t=27 after a bottom-level re-expiry.
    mlfq = items["g_quick_band3_c12_multilevel_queue_scheduling_hard_01"]
    assert mlfq["answer"] == "55"
    assert "'preempt', 1, 3" in mlfq["solution"]
    assert "'expire', 2, 2" in mlfq["solution"]
    # Exact TCP four-tuple lookup plus pure-SYN listener fallback routes four segments.
    assert items["g_quick_band3_c12_multiplexing_ports_hard_01"]["answer"] == "4"
    # Exact connected UDP tuple takes precedence; two other matching local endpoints reach bind.
    assert items["g_quick_band3_c12_multiplexing_ports_hard_02"]["answer"] == "2"
