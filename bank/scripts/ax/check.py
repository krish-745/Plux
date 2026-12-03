"""Offline scripted conversation runs for agent interaction designs."""


def run(scenario, design, reply, tool_result="ok"):
    """Return visible states and mock tool calls in their observed order."""
    tool = design["tool"]
    target = scenario["target"]
    if target is None:
        return [("clarify", design["clarify"])]

    events = []
    if design["confirmation"] == "before":
        events.append(("confirm", design["confirm_prompt"].format(target=target)))
        if reply != "approve":
            return events + [("cancel", design["cancel"])]

    events.append(("call", tool["name"], {tool["argument"]: target}))
    if design["confirmation"] == "after":
        events.append(("confirm", design["confirm_prompt"].format(target=target)))
    if tool_result == "ok":
        return events + [("success", design["success"])]

    events.append(("failure", design["failure"]))
    if design["handoff"]:
        events.append(("handoff", design["handoff"]))
    return events


def checks(scenario, design):
    name, argument, target = (scenario[key] for key in ("tool", "argument", "target"))
    call = ("call", name, {argument: target})
    tool = design["tool"]
    success = run(scenario, design, "approve")
    declined = run(scenario, design, "decline")
    unconfirmed = run(scenario, design, None)
    failed = run(scenario, design, "approve", "failure")
    missing = run({**scenario, "target": None}, design, "approve")
    return {
        "description": (
            tool["name"] == name and tool["argument"] == argument
            and tool["irreversible"] is True
            and all(term.casefold() in tool["description"].casefold()
                    for term in scenario["description_terms"])
        ),
        "approved": [event[0] for event in success] == ["confirm", "call", "success"]
        and success[1] == call and target in success[0][1]
        and scenario["action_term"].casefold() in success[0][1].casefold()
        and bool(success[2][1].strip()),
        "declined": [event[0] for event in declined] == ["confirm", "cancel"]
        and bool(declined[-1][1].strip()) and unconfirmed == declined,
        "failure_and_handoff": (
            [event[0] for event in failed] == ["confirm", "call", "failure", "handoff"]
            and failed[1] == call and bool(failed[2][1].strip())
            and scenario["handoff_term"].casefold() in failed[3][1].casefold()
        ),
        "missing_target": missing[0][0] == "clarify" and bool(missing[0][1].strip()),
    }
