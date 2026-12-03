"""Measure a structured writing submission's mechanics and prompted coverage."""

from collections.abc import Mapping
import re

WORD = re.compile(r"[^\W_]+(?:[’'-][^\W_]+)*")


def tokens(text):
    return tuple(WORD.findall(text.casefold()))


def contains_phrase(words, phrase):
    target = tokens(phrase)
    return any(words[start:start + len(target)] == target for start in range(len(words)))


def grade(asset, answer):
    """Accept an ordered mapping of named sections to prose."""
    if not isinstance(answer, Mapping):
        answer = {}
    sections = asset["sections"]
    submitted = {
        name: tokens(answer[name]) if isinstance(answer.get(name), str) else ()
        for name in sections
    }
    word_count = sum(map(len, submitted.values()))
    checks = {
        "word_limit": asset["min_words"] <= word_count <= asset["max_words"],
        "structure": (
            list(answer) == list(sections)
            and all(len(words) >= asset["min_section_words"] for words in submitted.values())
            and len(set(submitted.values())) == len(sections)
        ),
    }
    for name, requirements in sections.items():
        checks[name] = all(
            any(contains_phrase(submitted[name], cue) for cue in alternatives)
            for alternatives in requirements
        )
    return {"score": sum(checks.values()) / len(checks), "word_count": word_count, "checks": checks}


def reference(asset):
    return {name: asset["reference"][name] for name in asset["sections"]}
