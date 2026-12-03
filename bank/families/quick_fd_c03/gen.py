"""Medium and hard checks for four T193 founder interview skills."""

from bank.common import PARTS, write_items

FAMILY = "quick_fd_c03"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, band, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill} {band} case {number}: independent check disagrees")
    parts = MEDIUM if band == "medium" else HARD
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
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
        "difficulty_parts": parts.copy(),
        "difficulty_raw": sum(parts.values()),
    }


def _feedback_cases():
    # Rows: (theme, cohort, participant, observed past action); opinions do not qualify.
    medium = (
        [("setup", "A", "p1", True), ("setup", "A", "p2", True), ("price", "A", "p3", False),
         ("setup", "B", "p4", True), ("price", "B", "p5", True)],
        [("export", "A", "p1", True), ("export", "A", "p2", False), ("search", "A", "p3", True),
         ("search", "B", "p4", True), ("search", "B", "p5", True)],
        [("invite", "A", "p1", True), ("invite", "A", "p1", True), ("invite", "B", "p2", False),
         ("billing", "B", "p3", True), ("billing", "B", "p4", True), ("billing", "A", "p5", False)],
    )
    for i, rows in enumerate(medium, 1):
        people_by_theme = {}
        for theme, _, person, observed in rows:
            if observed:
                people_by_theme.setdefault(theme, set()).add(person)
        qualifying = {theme for theme, people in people_by_theme.items() if len(people) >= 2}
        checked = len({first[0] for i, first in enumerate(rows) for second in rows[i+1:]
                       if first[0] == second[0] and first[2] != second[2] and first[3] and second[3]})
        yield _item("fnd_collecting_feedback", "medium", i,
                    f"A feedback synthesis counts a theme only when at least two different participants describe an observed past action; opinions alone do not count. Rows are (theme, cohort, participant, observed-action evidence): {rows}. How many themes qualify?",
                    len(qualifying), checked, "repeat-action feedback coding",
                    f"Filter out opinion-only rows, then count distinct participants per theme. Qualifying themes are {sorted(qualifying)}.",
                    "Keep only rows grounded in a participant's past action.",
                    "A theme needs evidence from two different participants.")

    hard = (
        [("onboarding", "A", "p1", True), ("onboarding", "A", "p2", True), ("onboarding", "B", "p3", True),
         ("billing", "A", "p4", True), ("billing", "B", "p5", False), ("billing", "A", "p6", True),
         ("handoff", "A", "p7", True), ("handoff", "B", "p8", True), ("handoff", "C", "p9", True)],
        [("search", "A", "p1", True), ("search", "B", "p2", True), ("search", "C", "p3", False),
         ("returns", "A", "p4", True), ("returns", "A", "p5", True), ("returns", "B", "p6", True),
         ("returns", "C", "p7", True), ("delivery", "A", "p8", True), ("delivery", "B", "p9", True)],
        [("alerts", "A", "p1", True), ("alerts", "B", "p2", True), ("alerts", "C", "p3", True),
         ("permissions", "A", "p4", True), ("permissions", "B", "p5", True), ("permissions", "C", "p6", True),
         ("reports", "A", "p7", True), ("reports", "B", "p8", False), ("reports", "C", "p9", True)],
    )
    for i, rows in enumerate(hard, 1):
        # Count themes supported by observed actions in at least two separate cohorts.
        by_theme_cohort = {}
        for theme, cohort, person, observed in rows:
            if observed:
                by_theme_cohort.setdefault(theme, {}).setdefault(cohort, set()).add(person)
        qualifying = {theme for theme, cohorts in by_theme_cohort.items()
                      if sum(len(people) >= 1 for people in cohorts.values()) >= 2}
        # Independent pass builds each theme's cohort set directly from row predicates.
        checked = sum(len({cohort for t, cohort, _, seen in rows if t == theme and seen}) >= 2
                      for theme in {row[0] for row in rows})
        yield _item("fnd_collecting_feedback", "hard", i,
                    f"For this cross-cohort synthesis, count a theme only if observed past-action evidence comes from at least one participant in at least two distinct cohorts. Opinion-only rows are excluded. Rows are (theme, cohort, participant, observed-action evidence): {rows}. How many themes meet the rule?",
                    len(qualifying), checked, "cross-cohort observed-feedback synthesis",
                    f"Remove opinion-only rows, group the remaining participants by theme and cohort, then retain themes present in two or more cohorts: {sorted(qualifying)}.",
                    "First discard rows without observed-action evidence.",
                    "For each theme, count distinct cohorts with at least one remaining participant.")


def _mcq_item(skill, band, number, stem, typed_options, marker, method, work, nudge, step):
    # Typed construction plants the target property once; an independent text check finds it again.
    planted = [i for i, (_, has_feature) in enumerate(typed_options) if has_feature]
    text_matches = [i for i, (text, _) in enumerate(typed_options) if marker.casefold() in text.casefold()]
    if len(planted) != 1 or len(text_matches) != 1 or planted != text_matches:
        raise ValueError(f"{skill} {band} case {number}: planted feature must occur once in option text")
    key = "ABCD"[planted[0]]
    distractors = ["" if i == planted[0] else "Misses the single feature named in the prompt."
                   for i in range(4)]
    parts = MEDIUM if band == "medium" else HARD
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "format": "mcq", "options": [text for text, _ in typed_options], "answer": key,
        "distractor_reasons": distractors, "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": key},
        "solution": f"{work} {typed_options[planted[0]][0]}",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts.copy(), "difficulty_raw": sum(parts.values()),
    }


def _follow_up_cases():
    cases = (
        ("The participant most recently abandoned checkout after seeing an unexpected shipping charge and said total cost was unclear. Which follow-up best investigates that observed behavior and gap?", "last observed checkout attempt", [
            ("What features would make online shopping more exciting for you?", False),
            ("How do you usually decide whether a product is worth its price?", False),
            ("Walk me through the last observed checkout attempt, from when you saw the shipping charge to when you decided whether to finish.", True),
            ("Would free shipping make you more likely to finish your next purchase?", False)]),
        ("A user tried importing contacts yesterday, stopped at a permission screen, and said the access request felt unclear. Which follow-up stays with that event and probes the confusion?", "yesterday's contact import", [
            ("What kinds of integrations should we add to the product roadmap?", False),
            ("Tell me about yesterday's contact import and what you expected at the permission screen.", True),
            ("Would a shorter permission notice make you more comfortable if it also explained how contacts would be stored and who could access them?", False),
            ("How important is contact importing compared with your other tools?", False)]),
        ("A customer could not find a saved draft during today's handoff and said ownership was uncertain. Which follow-up investigates the specific event and uncertainty?", "today's saved-draft handoff", [
            ("During today's handoff, what did you do when the tool displayed the latest version of the draft on the project board?", False),
            ("What ownership labels would you want if the team could change the draft handoff screen?", False),
            ("How do teams normally decide who owns work in progress when more than one person is editing a draft?", False),
            ("During today's saved-draft handoff, where did you look for the owner?", True)]),
        ("After a renewal reminder arrived late, the participant missed a deadline and said timing was hard to manage. Which follow-up examines that recent experience?", "late renewal reminder", [
            ("Can you describe the late renewal reminder and what you did after noticing it?", True),
            ("Which reminder channels do you prefer companies to offer?", False),
            ("Would a weekly digest prevent this kind of problem for you?", False),
            ("When you renewed before the deadline last month, what did you use to check whether the final payment had processed?", False)]),
        ("A participant searched for a receipt after a purchase, failed to find it, and said expense reporting was difficult. Which follow-up probes that concrete gap?", "receipt search after the purchase", [
            ("What should a perfect expense-management tool include?", False),
            ("Do you agree that receipts belong in one central place?", False),
            ("Walk me through the receipt search after the purchase, including which records you checked and what you did when you could not find it.", True),
            ("After making the purchase, how did you enter its amount, date and account details into your expense report?", False)]),
        ("A participant queued an export this morning but could not tell whether it had started. Which follow-up probes the uncertainty in that event?", "this morning’s export", [
            ("How do you usually decide which records to keep and which to remove from the project at the end of your workday?", False),
            ("During this morning’s export, what did you look at to check whether it started?", True),
            ("Do you want the team to add a taller and more colorful progress indicator?", False),
            ("Does the current export progress message give you confidence?", False)]),
    )
    for index, (stem, marker, options) in enumerate(cases, 1):
        band = "medium" if index in (1, 2, 6) else "hard"
        yield _mcq_item("fnd_follow_ups", band, index, stem, options, marker,
                        "specific latest-event and stated-gap follow-up", "Match the question to the just-observed event and stated uncertainty.",
                        "Stay with the participant's latest concrete action.", "Ask what happened in that event and probe the stated gap.")


def _open_ended_cases():
    cases = (
        ("Which interview prompt most clearly gives a customer room to describe an experience in their own words?", "tell me the story of your last", [
            ("Did you find the setup easy to complete?", False),
            ("Tell me the story of your last setup attempt, from the moment you opened the instructions to what you did afterward.", True),
            ("You found the setup confusing, didn't you?", False),
            ("Would a guided setup help if it could save your progress for another day?", False)]),
        ("Which prompt invites an open account of a real event instead of a short or steered answer?", "walk me through what happened when", [
            ("How satisfied were you with the support you received?", False),
            ("You contacted support because the answer was missing from the guide and the suggested link was broken, right?", False),
            ("Would faster support make you recommend us?", False),
            ("Walk me through what happened when you contacted support.", True)]),
        ("Which prompt is most likely to elicit a customer's own account of a specific past event?", "describe what happened during your last", [
            ("Describe what happened during your last return, in the order you experienced it.", True),
            ("Was the return process simple and clear?", False),
            ("As you describe the last return, focus on why the label was the main obstacle and why our in-store option solved that problem.", False),
            ("Would pickup improve future returns?", False)]),
        ("Which prompt leaves the customer to explain a concrete experience without suggesting an answer?", "what happened the last time you", [
            ("Would a reminder have prevented the missed deadline?", False),
            ("When you missed the renewal deadline, were the late reminders the main reason, as opposed to difficulty with your payment method?", False),
            ("What happened the last time you missed a renewal deadline, from when you first learned it was due to what you did about the missed renewal?", True),
            ("Do you usually renew subscriptions on time?", False)]),
        ("Which prompt encourages a detailed narrative about an event the participant actually experienced?", "take me through your most recent", [
            ("Did you use the report export to prepare your team's monthly update?", False),
            ("Would a more flexible export have helped your team prepare the update?", False),
            ("Can you confirm that you opened your most recent export, spotted the missing columns, and switched formats before sending it to finance?", False),
            ("Take me through your most recent report export.", True)]),
        ("Which prompt lets a participant recount a past task in their own words?", "describe how you resumed", [
            ("Would a better draft recovery feature help you get back to work more quickly after an interruption?", False),
            ("Describe how you resumed the interrupted task, starting with what you saw on the screen.", True),
            ("Did you see anything?", False),
            ("You checked your saved drafts first, correct?", False)]),
    )
    for index, (stem, marker, options) in enumerate(cases, 1):
        band = "medium" if index in (1, 2, 6) else "hard"
        yield _mcq_item("fnd_open_ended_questions", band, index, stem, options, marker,
                        "neutral open-ended invitation to describe a past event", "Only the selected prompt invites an unbounded account of an actual event.",
                        "Look for an invitation to explain, rather than a yes/no or suggested answer.", "Prefer a prompt about a concrete event that leaves the account open.")


def _mom_test_cases():
    cases = (
        ("Which question best follows the Mom Test by asking about real customer behavior instead of praise or a hypothetical?", "the last time you actually paid", [
            ("Tell me about the last time you actually paid to solve this problem, including how you picked the service and how you arranged payment.", True),
            ("Do you think our idea is useful for small teams?", False),
            ("Would you be willing to pay a monthly fee if a tool handled this problem automatically and notified your team once a week?", False),
            ("You would have paid more if the service were faster, right?", False)]),
        ("Which prompt is grounded in something the customer did, rather than a prediction or compliment?", "the last time a report blocked your work", [
            ("Would a shared dashboard save your team time next quarter?", False),
            ("What happened the last time a report blocked your work, including how you found out about the blockage and what you did to resume the task?", True),
            ("Isn't our reporting workflow much clearer than your old one?", False),
            ("Could you imagine switching to a new reporting tool this quarter if a single shared dashboard replaced your existing weekly workflow?", False)]),
        ("Choose the question that asks for evidence of actual past behavior without selling a solution.", "show me what happened when you last tried", [
            ("Would automatic matching make bookkeeping easier for you?", False),
            ("Do you like the way our matching feature works?", False),
            ("Show me what happened when you last tried to reconcile a transaction.", True),
            ("When you reconciled the last transaction, did the missing payment details cause the delay, as they did for the other teams?", False)]),
        ("Which prompt seeks evidence from an actual event instead of an opinion about a proposed feature?", "the last time you requested a refund", [
            ("Would instant refunds make you more loyal to a store?", False),
            ("Do you think our refund screen looks straightforward?", False),
            ("Can you confirm that the last refund was slow because the progress screen failed to provide you with a clear status update?", False),
            ("Tell me about the last time you requested a refund and what steps you took.", True)]),
        ("Which question asks for what someone really did, without pitching or asking them to predict future use?", "what happened the last time you shared", [
            ("What happened the last time you shared a draft with a colleague?", True),
            ("Would team sharing help you collaborate more often on drafts that are still in progress?", False),
            ("When you last shared a draft, didn't you find our collaboration tools made it easier to invite a colleague into your workspace?", False),
            ("Can you imagine inviting more teammates to the workspace if we introduced separate roles for readers and editors?", False)]),
        ("Which question collects past-behavior evidence about the participant’s workaround?", "your most recent manual reminder", [
            ("Would a specialized reminder service change how regularly your customers respond during the busy months?", False),
            ("Do you like reminders?", False),
            ("What did you do to send your most recent manual reminder before the deadline?", True),
            ("Automatic reminders ought to make your work easier, right?", False)]),
    )
    for index, (stem, marker, options) in enumerate(cases, 1):
        band = "medium" if index in (1, 2, 6) else "hard"
        yield _mcq_item("fnd_the_mom_test", band, index, stem, options, marker,
                        "specific evidence of actual past customer behavior", "The selected question asks what the customer actually did in a concrete past event.",
                        "Look for evidence of a real past action, not predicted or praised behavior.", "Choose the prompt tied to a specific event the customer already experienced.")


BUILDERS = (_feedback_cases, _follow_up_cases, _open_ended_cases, _mom_test_cases)


def generate(seed=0):
    return sorted((item for builder in BUILDERS for item in builder()), key=lambda item: item["id"])


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
