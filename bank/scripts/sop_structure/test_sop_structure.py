import json
from pathlib import Path

import pytest

from bank.scripts.sop_structure.check import grade, reference

PROMPTS = json.loads(Path(__file__).with_name("prompts.json").read_text())


@pytest.mark.parametrize("prompt", PROMPTS, ids=lambda prompt: prompt["id"])
def test_reference_blank_and_missing_section(prompt):
    answer = reference(prompt)
    assert grade(prompt, answer)["score"] == 1
    assert grade(prompt, {})["score"] == 0
    missing = next(reversed(answer))
    del answer[missing]
    incomplete = grade(prompt, answer)
    assert not incomplete["checks"][missing]
    assert not incomplete["checks"]["structure"]


def test_sentence_fragments_cannot_pass_mechanical_grade():
    sop = PROMPTS[0]
    answer = {name: " ".join(group[0] for group in cues) for name, cues in sop["sections"].items()}
    checks = grade(sop, answer)["checks"]
    assert not checks["structure"]
    assert not checks["word_limit"]
