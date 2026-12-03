"""Build objective checks for T192 chunk 06."""

from collections import Counter

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_rest_c06"


def moderated_cases():
    fixtures = (
        (("moderator asks each participant follow-up questions", True),
         ("participant completes tasks alone from a link", False),
         ("facilitator reads prompts and probes answers", True),
         ("participants receive a form and submit it later", False)),
        (("researcher observes in the room and asks why", True),
         ("unattended prototype tasks with written instructions", False),
         ("host guides a live video call and asks probes", True),
         ("self-guided recording with no live researcher", False),
         ("moderator gives tasks and asks clarifying questions", True)),
        (("a researcher leads tasks and asks follow-ups", True),
         ("people use a link independently on their own time", False),
         ("facilitator prompts participants during a live session", True),
         ("automated instructions with responses sent later", False),
         ("participant and researcher discuss each task live", True),
         ("unattended survey with no researcher present", False)),
    )
    for protocol in fixtures:
        prompts = tuple(text for text, _ in protocol)
        expected = sum(flag for _, flag in protocol)
        live_indicators = (
            "moderator asks", "facilitator reads", "researcher observes",
            "host guides", "facilitator prompts", "moderator gives", "researcher leads",
            "participant and researcher discuss",
        )
        computed = sum(any(indicator in text for indicator in live_indicators) for text in prompts)
        yield Case(
            f"A usability study uses these explicit interview protocols: {prompts}. Count sessions where a live moderator or facilitator is present to guide tasks or ask follow-ups.",
            f"The qualifying live protocols are the ones led by a moderator, facilitator, host, or researcher; there are {expected}.",
            expected, computed, "explicit live-moderator protocol classification",
            "Look for a person guiding the session in real time.",
            "Exclude self-guided, unattended, and later-submitted protocols.",
        )


def how_might_we_cases():
    fixtures = (
        (
            ("How might we help first-time riders find the correct platform?", True, True, False),
            ("How might we redesign the station with a phone app?", True, True, True),
            ("How might we reduce missed connections for older riders?", True, True, False),
            ("How might we make the signs clearer?", False, True, False),
        ),
        (
            ("How might we help clinic visitors check in within two minutes?", True, True, False),
            ("How might we build a kiosk for faster check-in?", True, True, True),
            ("How might we help parents find the right school office?", True, True, False),
            ("How might we reduce waiting?", False, True, False),
            ("How might we help clinic patients remember their upcoming visits?", True, True, False),
        ),
        (
            ("How might we help new volunteers sort donations accurately?", True, True, False),
            ("How might we create a color-coded sorting app?", True, True, True),
            ("How might we help donors learn whether an item can be reused?", True, True, False),
            ("How might we improve the donation experience?", False, False, False),
            ("How might we help staff record each intake in under one minute?", True, True, False),
        ),
    )
    references = ((1, 3), (1, 3, 5), (1, 3, 5))
    for prompts, expected_positions in zip(fixtures, references, strict=True):
        expected = len(expected_positions)
        computed = sum(audience and outcome and not solution for _, audience, outcome, solution in prompts)
        yield Case(
            f"A design team drafts these synthetic How Might We questions: {tuple(row[0] for row in prompts)}. Count questions that state a target audience and desired outcome without prescribing an implementation.",
            f"Questions at positions {expected_positions} name an audience and outcome without specifying a solution; there are {expected}.",
            computed, expected, "How Might We audience-outcome frame check",
            "Look for both a specified audience and an intended outcome.",
            "Exclude prompts that prescribe a particular implementation.",
        )


def low_fidelity_cases():
    fixtures = (
        (
            ("boxes show screen hierarchy; arrows annotate the next screen; plain grayscale", True, True, False),
            ("polished color palette and final icons; no navigation notes", True, False, True),
            ("rough screen blocks with labels and arrows between screens", True, True, False),
            ("single polished hero illustration without screen sequence", False, False, True),
        ),
        (
            ("labeled wireframe blocks show hierarchy and back/next arrows", True, True, False),
            ("production typography and shadows; interaction path omitted", True, False, True),
            ("rough two-screen layout with numbered navigation annotations", True, True, False),
            ("unstyled list of features without screens or flow", False, False, False),
            ("final branded screens with annotated navigation arrows", True, True, True),
        ),
        (
            ("sketch shows heading, actions, and hierarchy; arrows mark navigation", True, True, False),
            ("finished visual treatment with gradients and custom icons", True, False, True),
            ("plain screen boxes with labels and a route to the confirmation screen", True, True, False),
            ("rough decorative logo concept with no interface hierarchy", False, False, False),
            ("screen hierarchy and navigation arrows beneath a production-style mock", True, True, True),
        ),
    )
    references = ((1, 3), (1, 3), (1, 3))
    for artifacts, expected_positions in zip(fixtures, references, strict=True):
        expected = len(expected_positions)
        computed = sum(hierarchy and navigation and not styled
                       for _, hierarchy, navigation, styled in artifacts)
        yield Case(
            f"A team reviews these prototype artifacts: {tuple(row[0] for row in artifacts)}. Count artifacts in low-fidelity scope: screen hierarchy is visible, navigation is annotated, and production styling is absent.",
            f"Artifacts at positions {expected_positions} meet all three stated scope conditions; there are {expected}.",
            computed, expected, "low-fidelity hierarchy-and-flow scope classification",
            "Check for screen hierarchy and navigation annotations.",
            "Exclude artifacts with production styling or either required structure missing.",
        )


def problem_statement_cases():
    fixtures = (
        (
            ("New visitors abandon the permit form at address entry: 18 of 60 stop there.", True, True, True),
            ("The portal feels confusing and should be redesigned.", False, False, False),
            ("Staff cannot locate a submitted request; median lookup takes 7 minutes.", True, True, True),
            ("Add a search box to the portal.", False, False, False),
        ),
        (
            ("First-time patients miss the check-in desk; 12 of 40 ask reception for directions.", True, True, True),
            ("The waiting room needs a friendlier design.", False, False, False),
            ("Volunteers mis-sort labeled donations in 9 of 30 observed attempts.", True, True, True),
            ("Install larger signs near the entrance.", False, False, False),
            ("Visitors have trouble finding the office.", True, True, False),
        ),
        (
            ("New members fail to finish profile setup: 6 of 25 sessions stop at the required-field step.", True, True, True),
            ("The application should use a simpler layout.", False, False, False),
            ("Library patrons return books to the wrong bin in 4 of 20 observed returns.", True, True, True),
            ("Make the return process more intuitive.", False, False, False),
            ("Customers cannot compare plans; median comparison takes 11 minutes.", True, True, True),
        ),
    )
    references = ((1, 3), (1, 3), (1, 3, 5))
    for snippets, expected_positions in zip(fixtures, references, strict=True):
        expected = len(expected_positions)
        computed = sum(user and task and measurable for _, user, task, measurable in snippets)
        yield Case(
            f"Review these synthetic problem statements: {tuple(row[0] for row in snippets)}. Count statements that identify a user, a task, and a measurable barrier.",
            f"Statements at positions {expected_positions} include all three elements; there are {expected}.",
            computed, expected, "user-task-measurable-barrier component check",
            "Look for an identifiable user, task, and measured obstacle or failure.",
            "Do not count solution proposals or vague dissatisfaction without a measured barrier.",
        )


def open_ended_cases():
    fixtures = (
        (("What was hardest about that task?", True), ("Did you finish the task?", False),
         ("Which of these two screens do you prefer?", False), ("Tell me what you expected to happen.", True)),
        (("How did you decide where to begin?", True), ("Was the label clear?", False),
         ("Choose one: A or B.", False), ("What would you change, and why?", True)),
        (("Describe what you noticed first.", True), ("Did the page load?", False),
         ("Rate the page from 1 to 5.", False), ("What did you expect after selecting Save?", True),
         ("Was that easy?", False)),
    )
    for questions in fixtures:
        expected = sum(flag for _, flag in questions)
        computed = sum(text.startswith(("What ", "How ", "Tell me", "Describe "))
                       for text, _ in questions)
        yield Case(
            f"In an interview, classify these verbatim synthetic questions as open-ended when they invite an answer beyond yes/no, a fixed choice, or a rating: {tuple(text for text, _ in questions)}. How many are open-ended?",
            f"The open-ended prompts invite a description or explanation rather than a fixed response; there are {expected}.",
            expected, computed, "verbatim open-ended prompt classification",
            "An open-ended prompt leaves room for the participant to explain in their own words.",
            "Exclude yes/no, forced-choice, and rating prompts.",
        )


def screen_reader_cases():
    fixtures = (
        (("<button>Save</button>", True), ("<button></button>", False),
         ("<label for='q'>Search</label><input id='q'>", True),
         ("<input type='text'>", False)),
        (("<button aria-label='Close'></button>", True), ("<button><svg></svg></button>", False),
         ("<label for='email'>Email</label><input id='email'>", True),
         ("<input aria-label='Filter'>", True), ("<input>", False)),
        (("<button>Continue</button>", True), ("<button aria-label=''></button>", False),
         ("<label for='name'>Name</label><input id='name'>", True),
         ("<input aria-label='Sort order'>", True), ("<button></button>", False),
         ("<label for='code'>Code</label><input id='code'>", True)),
    )
    for markup in fixtures:
        expected = sum(flag for _, flag in markup)
        computed = sum(bool(("<label" in snippet and "<input" in snippet)
                            or "aria-label='" in snippet and "aria-label=''" not in snippet
                            or "<button>" in snippet and "</button>" in snippet and "<svg>" not in snippet
                            and snippet.split("<button>", 1)[1].split("</button>", 1)[0].strip())
                       for snippet, _ in markup)
        yield Case(
            f"Under native HTML naming semantics, count controls in these snippets with a nonempty accessible name from button text, an associated label, or a nonempty aria-label: {tuple(snippet for snippet, _ in markup)}.",
            f"Count controls with one of the stated name sources; {expected} have an accessible name.",
            expected, computed, "native HTML accessible-name source classification",
            "A control needs a text label, associated label element, or nonempty aria-label.",
            "Do not count empty controls or decorative SVG contents as a name source here.",
        )


def platform_target_cases():
    # The Android 48 dp and iOS 44 pt targets are the selected guidance
    # baselines for these fixtures, with no exceptions or alternate touch area.
    minimum = {"Android": 48, "iOS": 44}
    fixtures = (
        ((("Android", 48, 40), ("iOS", 44, 44), ("Android", 52, 48), ("iOS", 42, 60)), (2, 3)),
        ((("iOS", 48, 40), ("Android", 50, 49), ("iOS", 44, 45), ("Android", 44, 44), ("iOS", 56, 45)), (2, 3, 5)),
        ((("Android", 47, 60), ("iOS", 46, 44), ("Android", 48, 45)), (2,)),
    )
    for bounds, reference in fixtures:
        passing = [i for i, (platform, width, height) in enumerate(bounds, 1)
                   if min(width, height) >= minimum[platform]]
        yield Case(
            "A mobile design review uses a 48 × 48 dp minimum touch target on Android and a 44 × 44 pt target on iOS. "
            f"The measured tap bounds are (platform, width, height), in that platform's units: {bounds}. "
            "How many controls meet the touch-target guidance for their platform?",
            f"Both dimensions must reach that platform's target. Controls at positions {passing} do so.",
            len(passing), len(reference), "apply platform-specific touch-target dimensions",
            "Select the minimum dimensions for the control's own platform.",
            "Both width and height must meet the minimum, even if the other dimension is bigger.",
        )


BUILDERS = {
    "des_how_might_we_questions": how_might_we_cases,
    "des_low_fidelity_sketches": low_fidelity_cases,
    "des_material_design_and_apple_hig": platform_target_cases,
    "des_problem_statements": problem_statement_cases,
    "des_moderated_vs_unmoderated": moderated_cases,
    "des_open_ended_questions": open_ended_cases,
    "des_screen_readers": screen_reader_cases,
}


def generate():
    items = []
    for skill, build in BUILDERS.items():
        for index, case in enumerate(build(), 1):
            if case.result != case.checked:
                raise ValueError(f"{skill} variant {index}: {case.method} disagrees with key")
            answer = numeric_key(case.result)
            parts = dict(zip(PARTS, (2, 1, 1, 2), strict=True))
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
                "question_text": case.prompt, "source_kind": "generated", "needs_figure": False,
                "format": "numeric", "answer": answer, "answer_value": float(answer), "tolerance": 0,
                "checked_by": case.method, "key_receipt": {"method": case.method, "value": numeric_key(case.checked)},
                "solution": f"{case.work} The result is {answer}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
            })
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
