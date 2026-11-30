"""Report which stated answer cues appear, without grading quality."""
import re


def covered(question, answer):
    # shortcut: exact phrases miss paraphrases; upgrade when semantic review is available.
    text = " ".join(answer.casefold().split())
    return {point: bool(re.search(r"(?<!\w)" + re.escape(point.casefold()) + r"(?!\w)", text)) for point in question["good_answer"]}
