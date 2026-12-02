"""Path precedence and side/resume draft gold on the base contracts."""
from __future__ import annotations

from collections import Counter
import re

from evals.plux.graph import Graph, load, words
from evals.plux.side_notes import ANSWER_SPANS
from evals.plux.spec import Case, case, require_counts
from evals.plux.tool_cases import CARD
from evals.side_questions.questions import QUESTIONS

PATH_NAMES = frozenset("ABCDE")
FIXED_QUESTIONS = {"what's next", "why is this here", "show my plan", "what changed"}
TEACH = re.compile(r"\b(?:explain|teach|help me learn)\s+(?:me\s+)?(.+)", re.I)


def known_topic(text: str, graph: Graph) -> bool:
    request = TEACH.search(text)
    if request is None:
        return False
    candidates = {node for node in graph.search_terms.get(words(request[1]), ())
                  if graph.nodes[node]["graph"] in {"cs", "common"}
                  and graph.nodes[node]["kind"] in {"skill", "topic"}}
    return len(candidates) == 1


def expected_path(inputs: dict, graph: Graph) -> str:
    text = (inputs["text"] or "").strip().casefold().rstrip(".?!")
    if inputs.get("tap") or (inputs.get("open_change") and text in {"yes", "no"}):
        return "A"
    if text in FIXED_QUESTIONS:
        return "B"
    if (text.startswith("/btw ") or inputs.get("entry") == "aside_button"
            or inputs.get("practice_on_screen") or text in {"hi", "thanks"}):
        return "E"
    return "C" if known_topic(text, graph) else "D"


def paths() -> list[Case]:
    # ARCHITECTURE §4.1 lists first-match rules. Each overlap changes an observable input.
    drafts = [
        ("A", {"text": None, "tap": "show_plan"}),
        ("A", {"text": None, "tap": "grade_answer"}),
        ("A", {"text": "yes", "open_change": True}),
        ("A", {"text": " No ", "open_change": True, "practice_on_screen": True}),
        ("B", {"text": "What's next?", "practice_on_screen": True}),
        ("B", {"text": "Why is this here?"}),
        ("B", {"text": "Show my plan.", "open_change": True}),
        ("B", {"text": "What changed?"}),
        ("C", {"text": "Explain max subarray."}),
        ("C", {"text": "Teach me maximum contiguous subarray.", "open_change": True}),
        ("C", {"text": "Can you teach divide and conquer?"}),
        ("C", {"text": "Help me learn backpropagation."}),
        ("D", {"text": "yes", "open_change": False}),
        ("D", {"text": "Teach me glorb theory."}),
        ("D", {"text": "Can I move max subarray to Friday?"}),
        ("D", {"text": "Can I reach my goal while keeping my current course load?"}),
        ("E", {"text": "/btw explain max subarray"}),
        ("E", {"text": "How do I start?", "practice_on_screen": True}),
        ("E", {"text": "Hi!"}),
        ("E", {"text": "Thanks."}),
    ]
    drafts += [
        ("E", {"text": None, "entry": "aside_button"}),
        ("E", {"text": "Explain max subarray.", "practice_on_screen": True}),
    ]
    return [case("paths", f"PTH{n:02}", inp,
                 {"path": path, "route_model_calls": 0, "d_tool_loop": path == "D"})
            for n, (path, inp) in enumerate(drafts, 1)]


def side() -> list[Case]:
    # Donor S01–S20. The harness captures the board beat before the aside.
    rows = []
    for n, (q, span) in enumerate(zip(QUESTIONS, ANSWER_SPANS, strict=True), 1):
        rows.append(case("side", f"S{n:02}", {"text": f"/btw {q['q']}", "profile": q["student"],
                                                "page": {"screen": "board", "card": CARD}},
                         {"resume_policy": "same_paused_beat", "answer_span": span,
                          "source_policy": "visible_recorded_notes_only"}))
    return rows


def check_paths(rows: list[Case]) -> None:
    require_counts("paths", Counter(row["expected"]["path"] for row in rows), {**dict.fromkeys(PATH_NAMES, 4), "E": 6})
    graph = load()
    for row in rows:
        path = row["expected"]["path"]
        expected = row["expected"]
        if "known_topic" in row["input"] or path != expected_path(row["input"], graph):
            raise ValueError(f"{row['id']}: path disagrees with graph-backed precedence")
        if type(expected["route_model_calls"]) is not int or expected["route_model_calls"] != 0:
            raise ValueError(f"{row['id']}: route must use no model calls")
        if expected["d_tool_loop"] is not (path == "D"):
            raise ValueError(f"{row['id']}: D tool loop disagrees with the path")


def check_side(rows: list[Case]) -> None:
    if rows != side():
        raise ValueError("side: fixture disagrees with the synthetic notes or continuation gold")
