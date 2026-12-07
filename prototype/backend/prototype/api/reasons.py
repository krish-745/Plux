"""S1: one plain sentence for every reason the plan changes (and every reason a topic is in the week), in one place.

The student sees these words, never an engine code. Copy for this surface lives only here, so the later
/humanizer pass touches one file. A test (tests/test_s1_reasons.py) enumerates the engine's triggers from
experiments/prototype_1_3/triggers.py and fails when one has no entry here.

Per trigger:
  slug      what the API returns in place of the engine code (no `T<n>_` and no `NO_TRIGGER` ever leaves the API)
  clause    "because ..." (short; used in a sentence of ours)
  sentence  the whole reason, said to the student
"""

from __future__ import annotations

import re

# code -> (slug, clause, sentence)
TRIGGERS: dict[str, tuple[str, str, str]] = {
    "INIT": ("first_plan", "this is your first plan",
             "This is your first plan, built from what you told us and what you showed."),
    "T1_FAST_FORWARD_SKIP": ("already_known", "you showed you already know it",
                             "You got these right fast, so we've stopped asking for more on this topic."),
    "T2_MICRO_STRUGGLE": ("hard_going", "these answers were hard going",
                          "A few answers on this topic didn't land, so the plan adds a step back to make it easier."),
    "T3_COMPLETED_UNVERIFIED": ("not_checked_yet", "a course is done but the skill isn't checked yet",
                                "You've finished a course on this, but we haven't checked the skill yet. "
                                "A short check will count it."),
    "T4_INTEREST_EVIDENCE_DIVERGENCE": ("goal_and_answers_differ", "your answers and your goal point different ways",
                                        "Your goal needs this topic, but your answers keep going the other way. "
                                        "You can choose how to handle it."),
    "T5_STUDENT_OVERRIDE": ("you_changed_it", "you changed something",
                            "You changed something, so the plan changed to match."),
    "T6_GOAL_SWITCH": ("goal_changed", "your goal changed",
                       "You changed your goal, so the plan was rebuilt around it."),
    "T7_ADMIN_EDIT": ("catalogue_changed", "an admin made an edit",
                      "An admin edit prompted a plan refresh."),
    # the seam's own labels (engine.py) and the engine's "found nothing" label: an honest sentence, not a code
    "NO_TRIGGER": ("new_answers", "of your latest answers",
                   "Your latest answers moved the plan a little. No single answer caused it."),
    "NO_EVIDENCE": ("no_answers", "nothing new was answered", "Nothing new was answered, so nothing changed."),
    "PLAN_INVALID": ("kept_plan", "the new plan didn't pass our checks",
                     "We couldn't build a better plan from this, so your plan stays as it was."),
}

# why a topic sits in this week (the "Why this?" on a plan item)
BLOCK_WHY: dict[str, tuple[str, str]] = {  # code -> (short words, sentence)
    "COURSE_PATH": ("next in your courses", "It comes next in the courses you're taking."),
    "GOAL_PATH": ("on the way to your goal", "Your goal needs it, and it builds on what you already know."),
    "GOAL_GAP": ("your goal needs it", "Your goal needs this and your answers don't show it yet."),
    "REMEDIATION": ("a step back to make this easier", "A step back: it's something an earlier answer needed."),
    "BRIDGE_VERIFY": ("a quick check on something you've done",
                      "You've done a course on this. A quick check will count it."),
    "REVIEW": ("a review, so it sticks", "A short review, so it stays with you."),
    "OPTION_A": ("closing a gap you chose to close", "You chose to close this gap, so it's in your week."),
}
_REMEDIATE = ("a step back to make this easier", "A step back to make a harder topic easier.")
_UNKNOWN_BLOCK = ("part of your week", "It's part of this week's plan.")

_CODE = re.compile(r"\bT\d+_[A-Z][A-Z_]*\b|\bNO_TRIGGER\b|\bNO_EVIDENCE\b|\bPLAN_INVALID\b")


def slug(code: str | None) -> str:
    """What the API says in place of an engine code."""
    if not code:
        return "new_answers"
    return TRIGGERS.get(code, ("new_answers",))[0]


def clause(code: str | None) -> str:
    return TRIGGERS.get(code or "NO_TRIGGER", TRIGGERS["NO_TRIGGER"])[1]


def sentence(code: str | None) -> str:
    return TRIGGERS.get(code or "NO_TRIGGER", TRIGGERS["NO_TRIGGER"])[2]


def block_words(reason: str) -> str:
    return _block(reason)[0]


def block_why(reason: str) -> str:
    return _block(reason)[1]


def _block(reason: str) -> tuple[str, str]:
    if reason.startswith("REMEDIATE"):
        return _REMEDIATE
    return BLOCK_WHY.get(reason, _UNKNOWN_BLOCK)


def scrub(obj):
    """Replace any engine trigger code inside a response with its words, so no raw code reaches a screen.
    Strings get the clause; a value that is only a code gets the slug."""
    if isinstance(obj, str):
        if obj in TRIGGERS:
            return slug(obj)
        return _CODE.sub(lambda m: clause(m.group(0)), obj)
    if isinstance(obj, dict):
        return {k: scrub(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [scrub(v) for v in obj]
    return obj


MOVED_MIN = 0.01  # a belief change smaller than this (on 0-1) is not worth naming
MOVED_NAMES = 3


def moved_sentence(kt_changes: dict | None, name) -> str | None:
    """After answers with no single trigger: name the topics whose belief moved and which way, biggest first.
    `name` turns a topic id into words. None when nothing moved enough to name."""
    up, down = [], []
    rows = sorted((kt_changes or {}).items(), key=lambda kv: (-abs(kv[1].get("new_p", 0) - kv[1].get("prev_p", 0)), kv[0]))
    for topic, c in rows:
        d = c.get("new_p", 0) - c.get("prev_p", 0)
        if abs(d) >= MOVED_MIN:
            (up if d > 0 else down).append(name(topic))

    def names(xs: list[str]) -> str:
        xs = xs[:MOVED_NAMES]
        return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]

    said = []
    if up:
        said.append(f"went up for {names(up)}")
    if down:
        said.append(f"went down for {names(down)}")
    if not said:
        return None
    return "Your latest answers changed what we think you know: it " + ", and ".join(said) + ". The plan moved a little."
