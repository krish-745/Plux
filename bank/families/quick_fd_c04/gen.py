"""Deterministic medium and hard founder/design checks for T193 missing bands."""

from collections import deque
from fractions import Fraction

from bank.common import PARTS, write_items

FAMILY = "quick_fd_c04"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, number, raw, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill} case {number}: independent check disagrees")
    parts = MEDIUM.copy() if raw == 8 else HARD.copy()
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(result),
        "answer_value": float(result),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts,
        "difficulty_raw": raw,
    }


def recruiting_interviewees():
    rows_by_case = (
        [("C01", 3, "onboarding", True, True), ("C02", 12, "onboarding", True, False),
         ("C03", 7, "pricing", True, True), ("C04", 31, "onboarding", True, True),
         ("C05", 2, "onboarding", False, True), ("C06", 22, "onboarding", True, True)],
        [("C11", 5, "handoff", True, True), ("C12", 18, "handoff", False, True),
         ("C13", 29, "handoff", True, True), ("C14", 9, "handoff", True, False),
         ("C15", 32, "handoff", True, True), ("C16", 14, "billing", True, True),
         ("C17", 1, "handoff", True, True)],
        [("C21", 25, "returns", True, True), ("C22", 26, "returns", True, True),
         ("C23", 4, "returns", False, True), ("C24", 8, "returns", True, True),
         ("C25", 19, "returns", True, False), ("C26", 2, "returns", True, True),
         ("C27", 10, "shipping", True, True)],
    )
    hard_rows = (
        [("C31", 4, "onboarding", True, True, True), ("C32", 8, "onboarding", True, True, True),
         ("C33", 9, "onboarding", True, True, False), ("C34", 18, "onboarding", True, False, True),
         ("C35", 25, "onboarding", True, True, True), ("C36", 31, "onboarding", True, True, True),
         ("C37", 3, "other", True, True, True)],
        [("C41", 2, "handoff", True, True, True), ("C42", 12, "handoff", True, True, True),
         ("C43", 17, "handoff", True, True, True), ("C44", 20, "handoff", False, True, True),
         ("C45", 7, "handoff", True, True, False), ("C46", 29, "handoff", True, True, True),
         ("C47", 33, "handoff", True, True, True)],
        [("C51", 5, "returns", True, True, True), ("C52", 13, "returns", True, True, True),
         ("C53", 22, "returns", True, True, True), ("C54", 24, "returns", True, False, True),
         ("C55", 30, "returns", True, True, True), ("C56", 6, "returns", True, True, False),
         ("C57", 15, "other", True, True, True), ("C58", 40, "returns", True, True, True)],
    )
    result = []
    skill = "fnd_recruiting_interviewees"
    for i, rows in enumerate(rows_by_case, 1):
        primary = sum(days <= 30 and topic == rows[0][2] and buyer and consent
                      for _, days, topic, buyer, consent in rows)
        recent = {cid for cid, days, *_ in rows if days <= 30}
        topic = {cid for cid, _, candidate_topic, *_ in rows if candidate_topic == rows[0][2]}
        buyers = {cid for cid, _, _, buyer, _ in rows if buyer}
        consenting = {cid for cid, _, _, _, consent in rows if consent}
        checked = len(recent & topic & buyers & consenting)
        prompt = (f"A founder is recruiting discovery interviews for the {rows[0][2]} problem. "
                  "A candidate qualifies only if they faced that problem within the last 30 days, "
                  f"are the decision maker, and consented to an interview. Candidate records "
                  f"(ID, days since experience, problem, decision maker, consent)={rows}. "
                  "How many candidates qualify?")
        result.append(_item(skill, i, 8, prompt, primary, checked, "eligibility-filter count",
                            f"Filter by recency, exact problem, decision role, and consent; the intersection contains {primary} candidates.",
                            "Apply every stated criterion to each candidate record.",
                            "A candidate must pass all four checks; do not count a partial match."))
    for i, rows in enumerate(hard_rows, 4):
        target = 5
        primary = sum(days <= 30 and topic == rows[0][2] and buyer and consent and invited
                      for _, days, topic, buyer, consent, invited in rows)
        remaining = max(0, target - primary)
        recent = {cid for cid, days, *_ in rows if days <= 30}
        matching_problem = {cid for cid, _, topic, *_ in rows if topic == rows[0][2]}
        decision_makers = {cid for cid, _, _, buyer, _, _ in rows if buyer}
        consented = {cid for cid, _, _, _, consent, _ in rows if consent}
        already_invited = {cid for cid, _, _, _, _, invited in rows if invited}
        qualified_ids = recent & matching_problem & decision_makers & consented & already_invited
        checked = max(target - len(qualified_ids), 0)
        prompt = (f"The team needs to invite {target} qualified candidates for interviews about {rows[0][2]}. "
                  "Count only already-invited candidates who faced this exact problem within 30 days, "
                  "make the decision, and consented. Records (ID, days, problem, decision maker, "
                  f"consent, invited)={rows}. How many more qualified candidates must be invited "
                  "to fill the target?")
        result.append(_item(skill, i, 12, prompt, remaining, checked, "screen-then-target-shortfall",
                            f"First retain only invited candidates passing all four screening criteria; {primary} qualify. "
                            f"Subtract that count from the target of {target} qualified invitations: {remaining}.",
                            "Screen the invited records before comparing them with the target.",
                            "Intersect all eligibility conditions, then compute max(target minus qualified, 0)."))
    return result


def shipping_fast():
    medium_rows = (
        [("U01", "T", True, True), ("U02", "T", True, False), ("U03", "T", False, True),
         ("U04", "C", True, True), ("U05", "T", True, True), ("U06", "T", True, True)],
        [("U11", "T", True, True), ("U12", "T", True, False), ("U13", "C", True, True),
         ("U14", "T", False, True), ("U15", "T", True, True), ("U16", "C", True, False),
         ("U17", "T", True, True)],
        [("U21", "T", True, False), ("U22", "C", True, True), ("U23", "T", True, True),
         ("U24", "T", False, True), ("U25", "T", True, True), ("U26", "T", True, False),
         ("U27", "C", True, False), ("U28", "T", True, True)],
    )
    hard_rows = (
        [("U31", "T", True, True), ("U32", "T", True, True), ("U33", "T", True, False),
         ("U34", "T", True, False), ("U35", "C", True, True), ("U36", "C", True, False),
         ("U37", "C", True, True), ("U38", "C", True, False)],
        [("U41", "T", True, True), ("U42", "T", True, False), ("U43", "T", True, True),
         ("U44", "T", False, True), ("U45", "C", True, True), ("U46", "C", True, True),
         ("U47", "C", True, False), ("U48", "C", False, True)],
        [("U51", "T", True, True), ("U52", "T", True, True), ("U53", "T", False, True),
         ("U54", "T", True, False), ("U55", "C", True, True), ("U56", "C", True, False),
         ("U57", "C", False, True), ("U58", "C", True, False)],
    )
    result = []
    skill = "fnd_shipping_fast"
    for i, rows in enumerate(medium_rows, 1):
        primary = sum(arm == "T" and eligible and activated for _, arm, eligible, activated in rows)
        test = {uid for uid, arm, *_ in rows if arm == "T"}
        eligible = {uid for uid, _, ok, _ in rows if ok}
        activated = {uid for uid, _, _, ok in rows if ok}
        checked = len(test & eligible & activated)
        prompt = ("A small release is randomly split into treatment (T) and control (C). "
                  "Eligibility is recorded before exposure; success means the user completes the "
                  "first-value event within 24 hours. Records (user, arm, eligible, success)="
                  f"{rows}. How many eligible treatment users produced the early signal?")
        result.append(_item(skill, i, 8, prompt, primary, checked, "release-cohort eligibility and event count",
                            f"Keep treatment users who are eligible and completed the 24-hour event; there are {primary}.",
                            "Separate the treatment arm from control before applying the cutoff.",
                            "Count only records satisfying arm T, eligibility, and the event deadline."))
    for i, rows in enumerate(hard_rows, 4):
        t_ids = {uid for uid, arm, eligible, _ in rows if arm == "T" and eligible}
        c_ids = {uid for uid, arm, eligible, _ in rows if arm == "C" and eligible}
        t_success = sum(uid in t_ids and activated for uid, _, _, activated in rows)
        c_success = sum(uid in c_ids and activated for uid, _, _, activated in rows)
        if len(t_ids) != len(c_ids):
            raise ValueError("hard shipping fixtures require equal eligible arms")
        # Equal eligible cohorts make the control-adjusted incremental count integral.
        primary = t_success - c_success * len(t_ids) // len(c_ids)
        t_success_ids = {uid for uid, arm, eligible, activated in rows
                         if arm == "T" and eligible and activated}
        c_success_ids = {uid for uid, arm, eligible, activated in rows
                         if arm == "C" and eligible and activated}
        expected_control_successes = Fraction(len(c_success_ids), len(c_ids)) * len(t_ids)
        if expected_control_successes.denominator != 1:
            raise ValueError("hard shipping fixture must have an integral expected count")
        checked = len(t_success_ids) - expected_control_successes.numerator
        prompt = ("A fast release uses equal-size treatment and control cohorts. Only eligible users "
                  "are in the comparison; success is the first-value event within 24 hours. "
                  "The early signal is treatment successes minus the number expected if treatment "
                  f"matched the observed control rate. Records (user, arm, eligible, success)={rows}. "
                  "What is the control-adjusted incremental count?")
        result.append(_item(skill, i, 12, prompt, primary, checked, "equal-cohort control-adjusted signal",
                            f"Among eligible users, treatment has {t_success} successes and control has {c_success}. "
                            f"Equal cohort sizes make the control-rate expectation {c_success}; subtract to obtain {primary}.",
                            "First restrict both arms to eligible users, then count their timely successes.",
                            "Compute the control success rate over its eligible cohort and apply it to the equally sized treatment cohort."))
    return result


def _reachable(start, edges):
    seen = {start}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for source, _, target, enabled in edges:
            if source == current and enabled and target not in seen:
                seen.add(target)
                queue.append(target)
    return seen


def _path_works(start, path, edges):
    current = start
    for action, destination in path:
        if not any(src == current and label == action and dst == destination and enabled
                   for src, label, dst, enabled in edges):
            return False
        current = destination
    return True


def clickable_mockups():
    medium = (
        ("S0", [("S0", "open", "S1", True), ("S1", "next", "S2", True),
                ("S0", "help", "S3", False)], {"S1", "S2", "S3"}),
        ("Home", [("Home", "catalog", "List", True), ("List", "item", "Detail", True),
                  ("Home", "profile", "Profile", True), ("Profile", "save", "Done", False)],
         {"List", "Detail", "Profile", "Done"}),
        ("Start", [("Start", "search", "Results", True), ("Results", "filter", "Filtered", True),
                   ("Filtered", "open", "Summary", True), ("Start", "account", "Account", True)],
         {"Results", "Filtered", "Summary", "Account"}),
    )
    hard = (
        ("S0", [("S0", "open", "S1", True), ("S1", "edit", "S2", True),
                ("S2", "save", "S3", True), ("S1", "cancel", "S0", True),
                ("S2", "preview", "S4", False)],
         [(("open", "S1"), ("edit", "S2"), ("save", "S3")),
          (("open", "S1"), ("cancel", "S0")),
          (("open", "S1"), ("edit", "S2"), ("preview", "S4"))]),
        ("Home", [("Home", "find", "Results", True), ("Results", "filter", "Filtered", True),
                  ("Filtered", "open", "Detail", True), ("Detail", "back", "Filtered", True),
                  ("Home", "account", "Account", True), ("Account", "save", "Saved", False)],
         [(("find", "Results"), ("filter", "Filtered"), ("open", "Detail")),
          (("account", "Account"), ("save", "Saved")),
          (("find", "Results"), ("filter", "Filtered"), ("open", "Detail"), ("back", "Filtered"))]),
        ("Landing", [("Landing", "choose", "Plan", True), ("Plan", "continue", "Form", True),
                     ("Form", "submit", "Receipt", True), ("Form", "cancel", "Landing", True),
                     ("Plan", "compare", "Compare", False), ("Compare", "choose", "Plan", True)],
         [(("choose", "Plan"), ("continue", "Form"), ("submit", "Receipt")),
          (("choose", "Plan"), ("compare", "Compare"), ("choose", "Plan")),
          (("choose", "Plan"), ("continue", "Form"), ("cancel", "Landing"))]),
    )
    result = []
    skill = "fnd_clickable_mockups_figma"
    for i, (start, edges, required) in enumerate(medium, 1):
        reachable = _reachable(start, edges)
        primary = len(reachable & required)
        # Independent path enumeration: each required screen is checked from the edge list.
        paths = {start}
        for _ in range(len(edges)):
            paths |= {dst for src, _, dst, enabled in edges if enabled and src in paths}
        checked = sum(screen in paths for screen in required)
        prompt = (f"A clickable mockup starts at screen {start}. Enabled hotspots are directed "
                  f"(source, label, destination, enabled) transitions {edges}. The task checklist "
                  f"requires reaching screens {sorted(required)}. How many checklist screens are "
                  "reachable by clicking from the start?")
        result.append(_item(skill, i, 8, prompt, primary, checked, "screen-state reachability trace",
                            f"Trace enabled hotspot transitions from {start}; {sorted(reachable & required)} "
                            f"are on reachable paths, giving {primary}.",
                            "Treat every screen as a state and follow only enabled directed hotspots.",
                            "Starting at the named screen, repeatedly add destinations of enabled outgoing hotspots."))
    for i, (start, edges, tasks) in enumerate(hard, 4):
        primary = sum(_path_works(start, task, edges) for task in tasks)
        routes = {(src, label): (dst, enabled) for src, label, dst, enabled in edges}
        checked = 0
        for task in tasks:
            current = start
            valid = True
            for action, destination in task:
                route = routes.get((current, action))
                valid = valid and route == (destination, True)
                current = destination
            checked += valid
        prompt = (f"A prototype starts at {start}; enabled and disabled hotspot transitions are "
                  f"(source, label, destination, enabled)={edges}. The acceptance tasks are ordered "
                  f"click sequences {tasks}. Count tasks whose every click follows an enabled hotspot "
                  "to the stated next screen.")
        result.append(_item(skill, i, 12, prompt, primary, checked, "ordered hotspot acceptance trace",
                            f"Trace each task from {start}, checking its action, destination, and enabled state at every step. "
                            f"{primary} of {len(tasks)} complete their full path.",
                            "A task succeeds only if every step follows the named enabled hotspot from the current screen.",
                            "Carry the current screen forward after each click; a disabled, missing, or misdirected edge fails that task."))
    return result


def paper_prototypes():
    medium = (
        ([("board", "pick"), ("board", "confirm"), ("confirm", "receipt"), ("board", "cancel")],
         [("board", "pick"), ("board", "confirm"), ("confirm", "receipt")]),
        ([("list", "open"), ("detail", "edit"), ("detail", "save"), ("detail", "back")],
         [("list", "open"), ("detail", "edit"), ("detail", "back")]),
        ([("start", "search"), ("results", "filter"), ("results", "open"), ("detail", "back")],
         [("start", "search"), ("results", "filter"), ("results", "open"), ("detail", "back")]),
    )
    hard = (
        ([("board", "pick"), ("board", "confirm"), ("confirm", "receipt"),
          ("board", "cancel"), ("confirm", "edit"), ("edit", "confirm")],
         [[("board", "pick"), ("board", "confirm"), ("confirm", "receipt")],
          [("board", "pick"), ("board", "cancel")],
          [("confirm", "edit"), ("edit", "confirm")]]),
        ([("home", "find"), ("results", "filter"), ("results", "open"), ("detail", "save"),
          ("detail", "back"), ("saved", "undo")],
         [[("home", "find"), ("results", "filter"), ("results", "open"), ("detail", "save")],
          [("results", "open"), ("detail", "back")],
          [("detail", "save"), ("saved", "undo")]]),
        ([("start", "choose"), ("plan", "continue"), ("form", "submit"), ("form", "cancel"),
          ("receipt", "share"), ("receipt", "done"), ("plan", "compare")],
         [[("start", "choose"), ("plan", "continue"), ("form", "submit"), ("receipt", "done")],
          [("plan", "compare")], [("form", "cancel")]]),
    )
    result = []
    skill = "fnd_paper_prototypes"
    for i, (required, cards) in enumerate(medium, 1):
        card_transitions = set(cards)
        missing = [transition for transition in required if transition not in card_transitions]
        primary = len(missing)
        checked = len(set(required)) - len(set(required) & set(cards))
        prompt = (f"A paper prototype must support these task transitions (screen, action): {required}. "
                  f"The available paper cards support these source/action pairs: {cards}. "
                  "A required pair is covered when a card offers that action from that source screen. "
                  "How many required source/action pairs are missing?")
        result.append(_item(skill, i, 8, prompt, primary, checked, "paper-card transition coverage",
                            f"Compare required transitions with those represented by cards; uncovered transitions are {missing}.",
                            "Match both the starting screen and action when checking for a card.",
                            "Count required screen/action transitions that do not appear in the prototype cards."))
    for i, (all_transitions, tasks) in enumerate(hard, 4):
        required = {transition for task in tasks for transition in task}
        cards = set(all_transitions)
        primary = len(required - cards)
        checked = len(required) - len(required.intersection(all_transitions))
        prompt = (f"Several tasks share a paper prototype. Their required ordered transitions "
                  f"(screen, action) are {tasks}. Cards implement these transitions: {all_transitions}. "
                  "Combine shared requirements, then count distinct required transitions missing from "
                  "the cards. How many transition gaps remain?")
        result.append(_item(skill, i, 12, prompt, primary, checked, "shared paper-state gap analysis",
                            f"Union the transitions across tasks to avoid counting a shared gap twice, then subtract card coverage. "
                            f"The missing set is {sorted(required - cards)}.",
                            "Merge task requirements before measuring prototype coverage.",
                            "Take the union of required transitions, compare it with the implemented cards, and count distinct omissions."))
    return result


BUILDERS = (
    recruiting_interviewees,
    shipping_fast,
    clickable_mockups,
    paper_prototypes,
)


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    return [item for builder in BUILDERS for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
