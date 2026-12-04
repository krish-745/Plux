import json
from pathlib import Path

import pytest

from bank.scripts.mains_writing.check import grade, reference

PROMPTS = json.loads(Path(__file__).with_name("prompts.json").read_text())


@pytest.mark.parametrize("prompt", PROMPTS, ids=lambda prompt: prompt["id"])
def test_mechanics_and_prompt_coverage(prompt):
    answer = reference(prompt)
    assert grade(prompt, answer)["score"] == 1
    for blank in ({}, None, ""):
        assert grade(prompt, blank)["score"] == 0
    assert not grade(prompt, dict(reversed(tuple(answer.items()))))["checks"]["structure"]
    assert not grade(prompt, {name: answer["body"] for name in answer})["checks"]["structure"]
    intro = answer["introduction"]
    assert not grade(prompt, {**answer, "introduction": intro + " spare" * 251})["checks"]["word_limit"]
    swapped = {**answer, "body": answer["conclusion"], "conclusion": answer["body"]}
    assert not grade(prompt, swapped)["checks"]["body"]
