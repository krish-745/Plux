"""The ten PRD stock lesson topics, keyed by IDs from the base skill release."""

from functools import lru_cache

from .runtime import validate_scene


def _slides(slides):
    """Teaching slides before the first question: each is a list of commands drawn on a cleared board."""
    out = []
    for cmds in slides:
        out.append({"command": "board_clear", "region": "all"})
        out.extend(cmds)
    return out


def _say(text):
    return {"command": "board_say", "text": text}


def _write(ident, content, style="plain"):
    return {"command": "board_write", "id": ident, "slot": "main", "style": style, "content": content}


def lesson(skill, title, data, variant, rule, ask="fill", slides=None, intro=None):
    question = {"command": "board_ask", "component_id": "example", "ask": ask}
    teach = _slides(slides) + [{"command": "board_clear", "region": "all"}] if slides else []
    return {
        "v": 1, "skill_id": skill, "title": title,
        "beats": [
            {"name": "placement", "commands": [
                {"command": "board_layout", "template": "single"},
                *(intro or []),
                *teach,
                {"command": "board_draw", "id": "example", "slot": "main", "data": data},
                *([_say("Your turn. Same idea, new jobs.")] if slides else []),
                question.copy(),
            ]},
            {"name": "build", "commands": [
                {"command": "board_point", "target": "example"},
                {"command": "board_write", "id": "rule", "near": "example", "style": "rule", "content": rule},
            ]},
            {"name": "transfer", "commands": [
                {"command": "board_clear", "region": "all", "keep": ["example"]},
                {"command": "board_variant", "component_id": "example", "data": variant},
                question.copy(),
            ]},
        ],
    }


def stock_scripts():
    scenes = [
        lesson("bst_search_insert", "Where does a new key go?",
               {"component": "tree", "keys": [8, 3, 10, 1, 6], "insert": 7},
               {"component": "tree", "keys": [20, 12, 30, 25, 40], "insert": 27},
               "Smaller goes *left*. Bigger goes *right*.", "choose"),
        lesson("fnd_aarrr_funnel", "Where is the leak?",
               funnel(("Visited", 2000), ("Signed up", 800), ("Tried it", 520), ("Came back", 130)),
               funnel(("Saw the ad", 5000), ("Opened", 900), ("Paid", 600)),
               "Compare the *share* each step keeps.", "choose"),
        lesson("recursion_call_stack", "What does the top call return?",
               {"component": "stack", "function": "factorial", "n": 4},
               {"component": "stack", "function": "sum", "n": 5},
               "Down to the *base case*, then back *up*."),
        lesson("fcfs_sjf_srtf", "Shortest job first",
               schedule(("P1", 0, 7), ("P2", 1, 3), ("P3", 2, 1), ("P4", 3, 4)),
               schedule(("A", 0, 5), ("B", 1, 2), ("C", 2, 6)),
               "Run the *shortest* job that has *arrived*.",
               intro=[{"command": "board_draw", "id": "worked", "slot": "main",
                       "data": schedule(("A", 0, 4), ("B", 1, 3), ("C", 2, 1))},
                      _say("Three jobs arrive at different times. Each needs some time on the CPU.")],
               slides=[
                   [_write("order", "Run order: A (0 to 4), then C (4 to 5), then B (5 to 8). "
                                    "At 4, C is the shortest job waiting, so it jumps ahead of B."),
                    _say("Whenever the CPU frees up, it picks the shortest job that is waiting.")],
                   [_write("waits", "Wait = start - arrival. A waits 0, C waits 2, B waits 4. Average = 6 / 3 = 2."),
                    _write("rule1", "Run the *shortest* job that has *arrived*.", "rule"),
                    _say("Waiting time is when a job starts, minus when it arrived.")],
               ]),
        lesson("sql_select_where", "What comes back?",
               table(["credits", "term"], [("A", [4, 2]), ("B", [3, 2]), ("C", [2, 3]), ("D", [4, 3])],
                     "at_least", 3),
               table(["credits", "term"], [("E", [2, 3]), ("F", [4, 3]), ("G", [3, 2])],
                     "greater_than", 3),
               "WHERE tests *each row* alone."),
        lesson("fnd_prioritising_rice", "What do you build first? Assume equal confidence.",
               table(["reach", "impact", "effort"], [("Dark mode", [900, 1, 2]), ("Exam planner", [400, 3, 3]),
                     ("Group study", [250, 2, 4]), ("Search", [600, 2, 2])], "reach_impact_effort"),
               table(["reach", "impact", "effort"], [("Reminders", [700, 1, 1]), ("Mock tests", [300, 3, 2]),
                     ("Leaderboard", [800, 1, 3])], "reach_impact_effort"),
               "*Reach × impact ÷ effort*. Highest goes first.", "choose"),
        lesson("fnd_ltv_cac_ratio", "Is a customer worth it?",
               {"component": "equation", "formula": "ltv_cac", "values": [300, 60, 10, 600]},
               {"component": "equation", "formula": "ltv_cac", "values": [200, 50, 12, 300]},
               "Compare *lifetime margin* to the *acquisition cost*."),
        lesson("classification_metrics", "How precise is the model?",
               {"component": "equation", "formula": "precision", "values": [40, 10]},
               {"component": "equation", "formula": "precision", "values": [18, 2]},
               "Of the *flagged*, how many were *right*?"),
        lesson("x_matrix_multiplication", "One cell of a product",
               {"component": "matrix", "a": [[2, 1], [0, 3]], "b": [[1, 4], [5, 2]], "row": 0, "column": 1},
               {"component": "matrix", "a": [[1, 2], [3, 1]], "b": [[2, 1], [0, 1]], "row": 1, "column": 0},
               "Pair a *row* with a *column*. Multiply. Add."),
        lesson("des_wcag_contrast_ratios", "Can everyone read this?",
               {"component": "contrast", "foreground": "#8a8a8a", "background": "#ffffff", "size": "body"},
               {"component": "contrast", "foreground": "#ffffff", "background": "#2f6fd6", "size": "large"},
               "Measure *contrast* against the text size.", "choose"),
    ]
    return {scene["skill_id"]: scene for scene in scenes}


def funnel(*stages):
    return {"component": "funnel", "stages": [{"label": label, "count": count} for label, count in stages]}


def schedule(*jobs):
    return {"component": "schedule", "processes": [
        {"label": label, "arrive": arrive, "burst": burst} for label, arrive, burst in jobs
    ]}


def table(columns, rows, op, threshold=0):
    return {"component": "table", "columns": columns, "rows": [
        {"label": label, "values": values} for label, values in rows
    ], "op": op, "threshold": threshold}


@lru_cache(maxsize=1)
def stock_scenes():
    return {skill: validate_scene(draft, expected_skill=skill) for skill, draft in stock_scripts().items()}
