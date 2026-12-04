"""Synthetic prompts and responses for exercising the reports offline."""

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    user: str
    guided_prompt: str
    guided: str
    plain: str
    no_model: str


CASES = {
    "reply": Case(
        "What should I study next? The plan assigns practice on fractions.",
        "Use only the plan. Return JSON with text and cites. Keep the text under 60 words.",
        json.dumps({"text": "Start with the assigned fractions practice.", "cites": []}),
        "Try reviewing fractions next.",
        json.dumps({"text": "Next up: fractions practice.", "cites": []}),
    ),
    "explain": Case(
        "Why does one half plus one half equal one?",
        "Describe how the equal parts make a whole in 60 words or fewer.",
        "Two equal halves make one whole. Adding one half to another gives both halves.",
        "Two halves make one whole.",
        "Review the example in your notes.",
    ),
    "route": Case(
        "What is a common denominator?",
        "Return JSON with intent, topic and confidence. Use explain_topic for a definition request.",
        json.dumps({"intent": "explain_topic", "topic": "common denominator", "confidence": 0.9}),
        json.dumps({"intent": "what_next", "topic": "common denominator", "confidence": 0.6}),
        json.dumps({"intent": "explain_topic", "topic": "", "confidence": 0.5}),
    ),
    "hint": Case(
        "Which fraction equals one half: A) 1/3, B) 2/4, C) 3/4?",
        "Give one short first-step hint about simplifying. Leave out the answer and option letter.",
        "Try dividing the numerator and denominator by the same number.",
        "B is correct because 2/4 simplifies to one half.",
        "Simplify each fraction before comparing it.",
    ),
    "side_question": Case(
        "What is the denominator? Passage P1: The denominator is the bottom number in a fraction.",
        "Answer from the passage. Return JSON with answerable, text and cites using the passage IDs.",
        json.dumps({"answerable": True, "text": "It's the bottom number in a fraction.", "cites": ["P1"]}),
        json.dumps({"answerable": True, "text": "It's the bottom number in a fraction.", "cites": []}),
        json.dumps({"answerable": True, "text": "The denominator is the bottom number.", "cites": ["P1"]}),
    ),
    "admin_digest": Case(
        "Synthetic cohort: 3 open review flags. Allowed next step: review_flags.",
        "Use the given facts only. Return JSON with headline, points, next_step and why.",
        json.dumps({"headline": "Review flags are open", "points": ["3 flags are open."],
                    "next_step": "review_flags", "why": "Check the flagged items."}),
        "There are three flagged items to review.",
        json.dumps({"headline": "3 flags open", "points": [],
                    "next_step": "review_flags", "why": "Check the flagged items."}),
    ),
}
