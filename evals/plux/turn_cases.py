"""Path precedence and side/resume draft gold on the base contracts."""
from __future__ import annotations

from collections import Counter

from evals.plux.spec import Case, case, require_counts
from evals.plux.tool_cases import CARD
from evals.side_questions.questions import QUESTIONS

PATH_NAMES = frozenset("ABCDE")


def paths() -> list[Case]:
    # ARCHITECTURE §4.1 lists first-match rules. Each overlap changes an observable input.
    drafts = [
        ("A", {"text": None, "tap": "show_plan"}),
        ("A", {"text": None, "tap": "open_aside"}),
        ("A", {"text": "yes", "open_change": True}),
        ("A", {"text": " No ", "open_change": True, "practice_on_screen": True}),
        ("B", {"text": "What's next?", "practice_on_screen": True}),
        ("B", {"text": "Why is this here?", "known_topic": CARD}),
        ("B", {"text": "Show my plan.", "open_change": True}),
        ("B", {"text": "What changed?"}),
        ("C", {"text": "Explain maximum subarray.", "known_topic": CARD}),
        ("C", {"text": "Teach me maximum subarray.", "known_topic": CARD, "open_change": True}),
        ("C", {"text": "Can you teach divide and conquer?", "known_topic": "divide_and_conquer"}),
        ("C", {"text": "Help me learn backpropagation.", "known_topic": "backpropagation"}),
        ("D", {"text": "yes", "open_change": False}),
        ("D", {"text": "Teach me glorb theory.", "known_topic": None}),
        ("D", {"text": "Can I move maximum subarray to Friday?", "known_topic": CARD}),
        ("D", {"text": "Can I reach my goal while keeping my current course load?"}),
        ("E", {"text": "/btw explain maximum subarray", "known_topic": CARD}),
        ("E", {"text": "How do I start?", "practice_on_screen": True}),
        ("E", {"text": "Hi!"}),
        ("E", {"text": "Thanks."}),
    ]
    return [case("paths", f"PTH{n:02}", inp, {"path": path, "route_model_calls": 0, "d_tool_loop": path == "D"})
            for n, (path, inp) in enumerate(drafts, 1)]


def side() -> list[Case]:
    # Donor S01–S20 and its deterministic cyclic beat assignment. Profiles are synthetic fixture handles.
    rows = []
    for n, q in enumerate(QUESTIONS, 1):
        beat = f"b{n % 5 + 1}"
        rows.append(case("side", f"S{n:02}", {"text": f"/btw {q['q']}", "profile": q["student"],
                                                "page": {"screen": "board", "card": CARD, "beat": beat},
                                                "note_terms": q["terms"]},
                         {"resume_beat": beat, "source_policy": "visible_recorded_notes_only"}))
    return rows


def check_paths(rows: list[Case]) -> None:
    require_counts("paths", Counter(row["expected"]["path"] for row in rows), dict.fromkeys(PATH_NAMES, 4))
    for row in rows:
        path = row["expected"]["path"]
        expected = row["expected"]
        if type(expected["route_model_calls"]) is not int or expected["route_model_calls"] != 0:
            raise ValueError(f"{row['id']}: route must use no model calls")
        if expected["d_tool_loop"] is not (path == "D"):
            raise ValueError(f"{row['id']}: D tool loop disagrees with the path")


def check_side(rows: list[Case]) -> None:
    for row in rows:
        if row["expected"] != {"resume_beat": row["input"]["page"]["beat"],
                               "source_policy": "visible_recorded_notes_only"}:
            raise ValueError(f"{row['id']}: side fixture does not resume the exact incoming beat")
