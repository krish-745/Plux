"""Deterministic, exact numeric checks for T192's first thin-unit chunk."""

from collections import OrderedDict, deque

from bank.common import PARTS, write_items

FAMILY = "quick_t192_c01"


def _item(skill, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill} variant {number}: {method} disagrees with independent check")
    parts = dict(zip(PARTS, (2, 1, 1, 2), strict=True))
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
        "key_receipt": {"method": method, "value": str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
    }


def lifecycle_discovery():
    cases = (
        (("first-year students", "weekly retrieval quiz", "quiz completion rate", "4 weeks"),
         (("first-year students", "weekly retrieval quiz", "quiz completion rate", "4 weeks"),
          ("first-year students", "weekly retrieval quiz", "quiz score", "4 weeks"),
          ("all students", "weekly retrieval quiz", "quiz completion rate", "4 weeks")), 1),
        (("new users", "onboarding checklist", "setup completion rate", "10 days"),
         (("new users", "onboarding checklist", "setup completion rate", "10 days"),
          ("new users", "onboarding checklist", "setup completion rate", "30 days"),
          ("new users", "reminder email", "setup completion rate", "10 days")), 1),
        (("students using flashcards", "daily review prompt", "7-day recall score", "2 weeks"),
         (("students using flashcards", "daily review prompt", "7-day recall score", "2 weeks"),
          ("students using flashcards", "daily review prompt", "confidence rating", "2 weeks"),
          ("students using flashcards", "daily review prompt", "7-day recall score", "2 weeks")), 2),
    )
    for i, (target, candidates, _) in enumerate(cases, 1):
        key = sum(all(candidate[j] == target[j] for j in range(4)) for candidate in candidates)
        checked = sum(1 for candidate in candidates if candidate[:4] == target)
        sentences = [f"{population} receive {intervention}; measure {outcome} after {timeframe}."
                     for population, intervention, outcome, timeframe in candidates]
        yield _item(
            "lifecycle_discovery", i,
            f"A hypothesis must test {target[1]} for {target[0]}, measure {target[2]}, and use the "
            f"{target[3]} timeframe. How many candidate hypotheses meet all four conditions? {sentences}",
            key, checked, "four-field hypothesis validation",
            "A hypothesis is eligible only when all four fields match the target: {target}.".format(target=target),
            "Check the population, intervention, outcome, and timeframe separately.",
            "Count a candidate only when none of its four fields differs.",
        )


def x_agents_mcp():
    scenarios = (
        (("lookup_course", {"query": "linear algebra"}), ("lookup_course", {"query": ""}),
         ("list_courses", {}), ("lookup_course", {"query": "probability"})),
        (("lookup_course", {"query": "databases"}), ("lookup_course", {}),
         ("list_courses", {"limit": 5}), ("lookup_course", {"query": "networks"})),
        (("list_courses", {}), ("lookup_course", {"query": ""}),
         ("lookup_course", {"query": "operating systems"}), ("lookup_course", {"query": "  "})),
    )
    for i, calls in enumerate(scenarios, 1):
        key = sum(name == "lookup_course" and isinstance(arguments.get("query"), str) and bool(arguments["query"].strip())
                  for name, arguments in calls)
        checked = sum(1 for name, arguments in calls
                      if name == "lookup_course" and "query" in arguments and arguments["query"].strip() != "")
        yield _item(
            "x_agents_mcp", i,
            f"An MCP server exposes `lookup_course` with required parameter `query` (a nonempty string) and "
            f"`list_courses` with no required parameters. Count valid `lookup_course` calls in this exchange: {calls}.",
            key, checked, "MCP tool-call schema count",
            "`lookup_course` requires a nonempty `query`; `list_courses` is a separate tool.",
            "Check the tool name and then confirm its query string is nonempty.",
            "Count calls to `lookup_course` that supply a nonempty query.",
        )


def x_behavioural_collaboration():
    records = (
        (("Mina", "attach failed-deploy test log", "Friday"), ("Ravi", "", "Thursday"),
         ("", "review rollback diff", "Monday")),
        (("Lee", "publish benchmark report", "June 4"), ("Noor", "compare v1 baseline", "June 5"),
         ("Ari", "", "June 6")),
        (("Sam", "send learner repro steps", "17:00"), ("", "check onboarding dashboard", "18:00"),
         ("Jo", "check onboarding dashboard", "")),
    )
    contexts = (
        "After a failed deployment, the release lead is assigning rollback evidence.",
        "Before publishing a model benchmark, the team is handing off reproducibility checks.",
        "During a student onboarding pilot, the team is assigning follow-up evidence.",
    )
    for i, rows in enumerate(records, 1):
        key = sum(bool(owner and evidence and deadline) for owner, evidence, deadline in rows)
        checked = sum(1 for row in rows if all(map(bool, row)))
        yield _item(
            "x_behavioural_collaboration", i,
            f"{contexts[i - 1]} A handoff is actionable only when it names an owner, evidence to deliver, "
            f"and deadline. How many records are actionable? {rows}",
            key, checked, "complete-handoff field count",
            "A complete record contains all three required fields.",
            "Mark each record that has an owner, a concrete evidence item, and a deadline.",
            "Count only records with no missing field.",
        )


def x_handling_ambiguity():
    scenarios = (
        (("CSV import", 1, 3), ("preview", 0, 2), ("undo", 2, 4), ("dark mode", 1, 5)),
        (("save draft", 1, 4), ("offline mode", 2, 3), ("export PDF", 0, 0), ("animations", 1, 4)),
        (("invite teammate", 3, 4), ("bulk edit", 0, 1), ("search", 0, 1), ("custom themes", 1, 5)),
    )
    for i, features in enumerate(scenarios, 1):
        # Each row is (feature, minimum units, maximum units); the committed scope is 1..4.
        key = sum(1 <= minimum and maximum <= 4 for _, minimum, maximum in features)
        checked = sum(1 for _, lower, upper in features if set(range(lower, upper + 1)) <= {1, 2, 3, 4})
        yield _item(
            "x_handling_ambiguity", i,
            f"A delivery plan has capacity for 1 to 4 engineer-days. Include a feature only if its entire "
            f"estimated effort interval is within that capacity. How many features can be committed? {features}",
            key, checked, "constraint-interval feasibility count",
            "An estimate that partly falls outside the 1-to-4-day scope is not safe to commit.",
            "For each feature, compare both endpoints with the allowed range [1, 4].",
            "Count intervals whose lower and upper bounds both lie in the range.",
        )


def x_leadership_principles():
    decisions = (
        (("Priya", "roll back release", "notify affected learners", "14:00"),
         ("Dev", "inspect deployment logs", "", "14:30"),
         ("", "patch token expiry", "notify affected learners", "15:00")),
        (("Lee", "add course-page cache", "tell instructors", "Monday"),
         ("Noor", "measure page latency", "tell instructors", "Tuesday"),
         ("Ari", "review image sizes", "", "Wednesday")),
        (("Sam", "repair grade export", "notify students", "June 3"),
         ("Jo", "audit affected submissions", "notify students", "June 4"),
         ("", "rerun export", "notify students", "June 5")),
    )
    for i, rows in enumerate(decisions, 1):
        key = sum(all(row) for row in rows)
        checked = sum(1 for row in rows if len([field for field in row if field.strip()]) == 4)
        yield _item(
            "x_leadership_principles", i,
            f"For this student-facing incident, an ownership decision must name an accountable owner, action, "
            f"learner communication, and checkpoint. How many decisions meet all four requirements? {rows}",
            key, checked, "ownership-rubric decision count",
            "A responsible incident decision has an owner, concrete action, learner update, and checkpoint.",
            "Check those four fields in each decision record.",
            "Count records with all four fields present.",
        )


def x_machine_coding():
    traces = (
        (("put", "a"), ("put", "b"), ("get", "a"), ("put", "c"), ("get", "b"), ("put", "a"), ("put", "b")),
        (("pop", 0), ("push", 4), ("pop", 0), ("pop", 0), ("push", 8), ("push", 9), ("pop", 0), ("pop", 0)),
        (("dequeue", 0), ("enqueue", 3), ("enqueue", 5), ("dequeue", 0), ("enqueue", 8),
         ("dequeue", 0), ("dequeue", 0), ("dequeue", 0)),
    )
    descriptions = (
        "a least-recently-used cache with capacity 2; count insertions of keys not already stored",
        "a stack; count successful pop operations (an empty-stack pop fails)",
        "a FIFO queue; count successful dequeue operations (an empty dequeue fails)",
    )
    work = (
        "The new-key insertions are a, b, c, and b; the get on a refreshes recency, and the misses and evictions leave four insertions.",
        "The first pop fails; pops after pushing 4, 8, and 9 succeed, for three successful pops.",
        "The initial dequeue fails; the next three dequeues remove 3, 5, and 8, for three successful dequeues.",
    )
    nudges = (
        "Track least-recently-used order after each hit and insertion.",
        "A pop on an empty stack fails; then follow each push and pop in order.",
        "A dequeue on an empty queue fails; then remove items in FIFO order.",
    )
    steps = (
        "Refresh a key after a hit, evict the least-recent key at capacity, and count only absent-key puts.",
        "Maintain the stack top and count only pops made while it is nonempty.",
        "Maintain the front and rear; count only dequeues made while the queue is nonempty.",
    )
    for i, ops in enumerate(traces, 1):
        if i == 1:
            cache = []
            key = 0
            for op, value in ops:
                if op == "get":
                    if value in cache:
                        cache = [v for v in cache if v != value] + [value]
                elif op == "put":
                    if value not in cache:
                        key += 1
                    cache = [v for v in cache if v != value] + [value]
                    if len(cache) > 2:
                        cache.pop(0)
            cache = OrderedDict()
            checked = 0
            for op, value in ops:
                if op == "get":
                    if value in cache:
                        cache.move_to_end(value)
                elif value not in cache:
                    checked += 1
                    cache[value] = True
                    if len(cache) > 2:
                        cache.popitem(last=False)
                else:
                    cache.move_to_end(value)
        elif i == 2:
            stack = []
            key = 0
            for op, value in ops:
                if op == "push":
                    stack.append(value)
                elif stack:
                    stack.pop()
                    key += 1
            reference = deque()
            checked = 0
            for op, value in ops:
                if op == "push":
                    reference.append(value)
                elif reference:
                    reference.pop()
                    checked += 1
        else:
            queue = []
            key = 0
            for op, value in ops:
                if op == "enqueue":
                    queue.append(value)
                elif queue:
                    queue.pop(0)
                    key += 1
            reference = deque()
            checked = 0
            for op, value in ops:
                if op == "enqueue":
                    reference.append(value)
                elif reference:
                    reference.popleft()
                    checked += 1
        yield _item(
            "x_machine_coding", i,
            f"Apply this operation trace to {descriptions[i - 1]}. Trace: {ops}. What is the requested count?",
            key, checked, "data-structure trace simulation",
            work[i - 1], nudges[i - 1], steps[i - 1],
        )


def x_owasp_top_10():
    fixtures = (
        (("viewer", "read", "own"), ("viewer", "delete", "own"), ("editor", "edit", "own"),
         ("editor", "delete", "own"), ("viewer", "read", "other")),
        (("admin", "delete", "other"), ("editor", "edit", "own"), ("editor", "read", "other"),
         ("viewer", "read", "own"), ("viewer", "edit", "own")),
        (("editor", "read", "own"), ("admin", "delete", "own"), ("viewer", "delete", "other"),
         ("editor", "edit", "other"), ("viewer", "read", "other")),
    )
    grants = {"viewer": {"read"}, "editor": {"read", "edit"}, "admin": {"read", "edit", "delete"}}
    for i, requests in enumerate(fixtures, 1):
        key = sum(action in grants[role] and (owner == "own" or role == "admin")
                  for role, action, owner in requests)
        checked = sum(1 for role, action, owner in requests
                      if role in grants and action in grants[role] and (owner == "own" or role == "admin"))
        yield _item(
            "x_owasp_top_10", i,
            f"A defensive authorization policy grants viewer=read, editor=read/edit, admin=read/edit/delete; "
            f"non-admin users may access only their own records. How many requests should be allowed? {requests}",
            key, checked, "role-and-object authorization evaluation",
            "A request needs both a granted action and an allowed object scope.",
            "Check the role's action grant, then check whether the record is own or the role is admin.",
            "Count requests passing both checks.",
        )


def x_past_ml_projects():
    proposals = (
        (("held-out quiz set", "majority-class baseline", "fixed learner split", "accuracy", "no overlap"),
         ("held-out quiz set", "", "fixed learner split", "accuracy", "no overlap"),
         ("held-out quiz set", "majority-class baseline", "", "accuracy", "no overlap")),
        (("held-out support tickets", "most-common-label baseline", "seed 17", "F1", "no overlap"),
         ("held-out support tickets", "most-common-label baseline", "seed 18", "F1", "no overlap"),
         ("held-out support tickets", "most-common-label baseline", "seed 19", "F1", "training records repeated")),
        (("untouched learner test set", "predict-the-mean baseline", "versioned split", "MAE", "no overlap"),
         ("untouched learner test set", "predict-the-mean baseline", "versioned split", "", "no overlap"),
         ("untouched learner test set", "predict-the-mean baseline", "versioned split", "MAE", "training records repeated")),
    )
    contexts = (
        "For a quiz-completion classifier,",
        "For a support-ticket classifier,",
        "For a learner-score regression project,",
    )
    for i, rows in enumerate(proposals, 1):
        key = sum(all(row) and row[4] == "no overlap" for row in rows)
        checked = sum(1 for row in rows if all(value.strip() for value in row) and
                      "repeated" not in row[4])
        yield _item(
            "x_past_ml_projects", i,
            f"{contexts[i - 1]} count reports that name an evaluation set, baseline, split/seed, metric, "
            f"and state that no test records overlap training. {rows}",
            key, checked, "ML project-evidence rubric count",
            "A credible project report must identify its evaluation setup and rule out train/test overlap.",
            "Check the test set, baseline, split or seed, metric, and overlap statement in each report.",
            "Count reports with all five items and no overlap.",
        )


def generate():
    builders = {
        "lifecycle_discovery": lifecycle_discovery,
        "x_agents_mcp": x_agents_mcp,
        "x_behavioural_collaboration": x_behavioural_collaboration,
        "x_handling_ambiguity": x_handling_ambiguity,
        "x_leadership_principles": x_leadership_principles,
        "x_machine_coding": x_machine_coding,
        "x_owasp_top_10": x_owasp_top_10,
        "x_past_ml_projects": x_past_ml_projects,
    }
    return [item for builder in builders.values() for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
