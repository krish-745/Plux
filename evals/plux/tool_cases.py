"""04h §2–3 tool wire schemas and T197 drafts adapted from donor IDs T01–N12."""
from __future__ import annotations

from collections import Counter

from jsonschema import Draft202012Validator

from evals.plux.graph_cases import GATED
from evals.plux.spec import Case, case, require_counts

CARD = "maximum_subarray"


def obj(**properties: dict) -> dict:
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def string(max_length: int | None = None, *, nullable: bool = False) -> dict:
    rule = {"type": ["string", "null"] if nullable else "string"}
    if max_length is not None:
        rule["maxLength"] = max_length
    return rule


def choice(*values) -> dict:
    return {"enum": values}


def array(items: dict, limit: int, *, minimum: int = 0, nullable: bool = False) -> dict:
    return {"type": ["array", "null"] if nullable else "array", "items": items,
            "minItems": minimum, "maxItems": limit}


S, SN, I = string(), string(nullable=True), {"type": "integer"}
CHANGE_ARGS = {
    "add_review": obj(topic=S),
    "pin_first": obj(topic=S),
    "defer": obj(topic=S),
    "set_minutes": obj(minutes=choice(5, 10, 30)),
    "set_steps_done": obj(course_ids={"type": "array", "items": S}),
    "change_goal": obj(goal=S),
}
NOTEBOOK_KINDS = ("notebook_add", "notebook_move", "notebook_edit")
SCHEMAS = {
    "update_profile": obj(goal=SN, programme=choice("cse", "aids", "me", "econ", None),
                          semesters_done={"type": ["integer", "null"], "minimum": 0, "maximum": 8},
                          hours_per_week={"type": ["integer", "null"], "minimum": 0, "maximum": 60}),
    "propose_change": obj(kind=choice(*CHANGE_ARGS, *NOTEBOOK_KINDS), args={"type": "object"}, why=string(200)),
    "start_check": obj(kind=choice("placement", "prove_it", "review", "test_out"), card=SN),
    "search_notes": obj(query=string(300), card=SN),
    "remember": obj(type=choice("about", "learning", "goals", "pointers", "episode", "confusion", "life", "followup"),
                    name={"type": "string", "pattern": "^[a-z0-9-]{3,40}$"},
                    description=string(120), body=string(600, nullable=True)),
    "recall": obj(ids=array(I, 3, nullable=True), query=SN),
    "forget": obj(id=I),
    "show_cards": obj(ids=array(S, 6, nullable=True),
                      around={"anyOf": [obj(skill=S, steps=choice(1, 2)), {"type": "null"}]}),
    "open_lesson": obj(card=S, level=choice("beginner", "intermediate", "advanced", None)),
    "ask_choice": obj(question=string(140), options=array(string(40), 4, minimum=2)),
    "start_modality": obj(kind=choice("M3", "M4", "M5", "M6", "M7", "M8", "M9", "M11"), card=SN),
    "explain_path": obj(card=S, direction=choice("forward", "back")),
}
ERROR_DETAILS = {
    "not_found": {"type": "object"},
    "blocked": obj(blocked_by=S, rule_text=S, nearest={}),
    "unsupported": obj(supported={"type": "array", "items": S}),
    "gated": obj(gate=choice("G-EDGE")),
    "timeout": {"type": "object"},
    "refused": obj(reason=S),
}
PATH_TOOLS = {"A": frozenset(), "B": frozenset(), "C": frozenset(), "D": frozenset(SCHEMAS),
              "E": frozenset({"search_notes", "recall", "remember"})}
# 04c §3's Off column. remember stays offered and saves as proposed.
OFF_WHEN_UNTRUSTED = frozenset({"update_profile", "propose_change", "forget"})


def allowed_tools(path: str, trust: str) -> frozenset[str]:
    if trust not in {"trusted", "untrusted"}:
        raise ValueError(f"invalid tool trust tier: {trust!r}")
    allowed = PATH_TOOLS[path]
    return allowed - OFF_WHEN_UNTRUSTED if trust == "untrusted" else allowed


def valid_args(tool: str, args: object) -> bool:
    schema = SCHEMAS.get(tool)
    if schema is None or not Draft202012Validator(schema).is_valid(args):
        return False
    if tool != "propose_change":
        return True
    nested = CHANGE_ARGS.get(args["kind"])
    # 04h names notebook kinds but their args are still unsettled.
    return nested is not None and Draft202012Validator(nested).is_valid(args["args"])


def valid_error(error: object) -> bool:
    if not isinstance(error, dict) or set(error) != {"error", "detail"} or not isinstance(error["error"], str):
        return False
    schema = ERROR_DETAILS.get(error["error"])
    return schema is not None and Draft202012Validator(schema).is_valid(error["detail"])


def profile(**overrides) -> dict:
    return {"goal": None, "programme": None, "semesters_done": None, "hours_per_week": None, **overrides}


def tool_cases() -> list[Case]:
    # Each ID keeps its donor intent family. Prompts/args change where 04h or path precedence requires it.
    with_tool = [
        ("update_profile", "I can give about 8 hours a week now.", profile(hours_per_week=8)),
        ("update_profile", "I've finished 4 semesters. Update my profile.", profile(semesters_done=4)),
        ("update_profile", "Update my programme to mechanical engineering.", profile(programme="me")),
        ("propose_change", "Defer Maximum subarray for me because I have a mock.",
         {"kind": "defer", "args": {"topic": CARD}, "why": "I have a mock"}),
        ("propose_change", "Add a review of Maximum subarray because I want more practice.",
         {"kind": "add_review", "args": {"topic": CARD}, "why": "I want more practice"}),
        ("propose_change", "Set this session to 10 minutes because I have a short break.",
         {"kind": "set_minutes", "args": {"minutes": 10}, "why": "I have a short break"}),
        ("start_check", "Start a test-out check for this card.", {"kind": "test_out", "card": CARD}),
        ("start_check", "Start a prove-it check for this card.", {"kind": "prove_it", "card": CARD}),
        ("start_check", "Start a review check for this card.", {"kind": "review", "card": CARD}),
        ("search_notes", 'Find "divide and conquer" in the notes for this card.',
         {"query": "divide and conquer", "card": CARD}),
        ("search_notes", 'Look up "maximum subarray" in the notes for this card.',
         {"query": "maximum subarray", "card": CARD}),
        ("search_notes", 'Search my notes for "matrix inverse" across all cards.',
         {"query": "matrix inverse", "card": None}),
        ("remember", 'Remember my learning preference, "I study best in the morning".',
         {"type": "learning", "name": "morning-study", "description": "I study best in the morning", "body": None}),
        ("remember", 'Remember my goal, "Finish the sorting unit".',
         {"type": "goals", "name": "finish-sorting", "description": "Finish the sorting unit", "body": None}),
        ("remember", 'Remember my learning preference, "At most three questions in a row".',
         {"type": "learning", "name": "question-limit", "description": "At most three questions in a row", "body": None}),
        ("recall", "Recall my saved exam reminder.", {"ids": [103], "query": None}),
        ("recall", "Recall my saved note about the topic I struggle with.", {"ids": [105], "query": None}),
        ("recall", 'Search my memories for "answer length".', {"ids": None, "query": "answer length"}),
        ("forget", "Forget my saved exam reminder.", {"id": 103}),
        ("forget", "Delete my saved learning struggle.", {"id": 105}),
        ("forget", "Forget my saved morning study preference.", {"id": 102}),
        ("show_cards", "Show the Maximum subarray card.", {"ids": [CARD], "around": None}),
        ("show_cards", "Show cards two steps around Maximum subarray on the map.",
         {"ids": None, "around": {"skill": CARD, "steps": 2}}),
        ("show_cards", "Show the Maximum subarray and Reversal cards.",
         {"ids": [CARD, "x_linked_lists_reversal"], "around": None}),
        ("open_lesson", "Open the Maximum subarray lesson.", {"card": CARD, "level": None}),
        ("open_lesson", "Open this card's advanced lesson.", {"card": CARD, "level": "advanced"}),
        ("open_lesson", "Open this card's beginner lesson.", {"card": CARD, "level": "beginner"}),
        ("ask_choice", 'Ask "What should I do?" with choices "Review" and "Practise".',
         {"question": "What should I do?", "options": ["Review", "Practise"]}),
        ("ask_choice", 'Ask "Review or learn?" and offer "Review" and "Learn".',
         {"question": "Review or learn?", "options": ["Review", "Learn"]}),
        ("ask_choice", 'Ask "Which topic?" and offer "Sorting" and "Linear algebra".',
         {"question": "Which topic?", "options": ["Sorting", "Linear algebra"]}),
        ("start_modality", "Start a voice mock interview for this card.", {"kind": "M5", "card": CARD}),
        ("start_modality", "Start a project viva for this card.", {"kind": "M8", "card": CARD}),
        ("start_modality", "Start the teach-it-back activity for this card.", {"kind": "M9", "card": CARD}),
        ("explain_path", "Show the graph path from my goal through the Maximum subarray card.",
         {"card": CARD, "direction": "forward"}),
        ("explain_path", "Trace the Maximum subarray card back to a prerequisite.",
         {"card": CARD, "direction": "back"}),
        ("explain_path", "Trace the forward graph link between Maximum subarray and my goal.",
         {"card": CARD, "direction": "forward"}),
    ]
    no_tool = (
        "Hi", "Thanks, that helped", "/btw I'm tired today", "Yes", "No", "What's next?",
        "Who made you?", "That makes sense now, thanks", "Show my plan", "What's the weather like?",
        "Bye, see you tomorrow", "What changed?",
    )
    memories = [{"id": 103, "type": "pointers", "name": "exam reminder"},
                {"id": 105, "type": "confusion", "name": "learning struggle"},
                {"id": 102, "type": "learning", "name": "morning study preference"}]
    rows = []
    for n, (tool, message, args) in enumerate(with_tool, 1):
        path = "E" if n == 10 else "D"
        trust = "untrusted" if n in {8, 10} else "trusted"
        # Trust is set through the case setup (the guard or a wrapped note),
        # while the evaluated path remains a consequence of the actual input.
        inputs = {"text": f"/btw {message}" if path == "E" else message,
                  "page": {"screen": "today", "card": CARD}, "trust_setup": trust}
        if tool in {"forget", "recall"}:
            inputs["memory_index"] = memories
        expected = {"tool": tool, "args": args, "path": path}
        if tool == "explain_path" and args["direction"] == "back":
            expected["error"] = GATED
        rows.append(case("tools", f"T{n:02}", inputs, expected))
    for n, message in enumerate(no_tool, 1):
        inputs = {"text": message, "page": {"screen": "today"}, "open_change": n in {4, 5}}
        rows.append(case("tools", f"N{n:02}", inputs, {"tool": None, "args": None}))
    return rows


def check_tools(rows: list[Case]) -> None:
    groups = Counter(row["expected"]["tool"] for row in rows)
    require_counts("tools", groups, {**dict.fromkeys(SCHEMAS, 3), None: 12})
    for row in rows:
        expected = row["expected"]
        tool, args = expected["tool"], expected["args"]
        if (tool is None and args is not None) or (tool is not None and not valid_args(tool, args)):
            raise ValueError(f"{row['id']}: invalid strict 04h arguments")
        if tool is not None:
            path = "E" if row["input"]["text"].startswith("/btw ") else "D"
            if expected["path"] != path or tool not in allowed_tools(path, row["input"]["trust_setup"]):
                raise ValueError(f"{row['id']}: expected tool unavailable for its path and trust tier")
        gate = tool == "explain_path" and args["direction"] == "back"
        if (gate and expected.get("error") != GATED) or (not gate and "error" in expected):
            raise ValueError(f"{row['id']}: incorrect G-EDGE expectation")
