"""Score evidence-grounded choices in a bounded design framing exercise."""

from collections.abc import Mapping


def grade(case, answers):
    if not isinstance(answers, Mapping):
        return 0.0
    score = 0
    for item in case["items"]:
        choice = answers.get(item["task"])
        score += type(choice) is int and choice == item["key"]
    return score / len(case["items"])


def reference(case):
    return {item["task"]: item["key"] for item in case["items"]}
