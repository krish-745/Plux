"""Deterministic design quick checks for missing T193 bands."""

from bank.common import PARTS, write_items

FAMILY = "quick_fd_c08"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))

# Each planted interview prompt is checked from its visible text with a separate
# predicate, rather than trusting a pre-labelled answer flag.
def _prompt_is_open(text):
    descriptive = text.startswith(("What changed ", "How did you ", "Describe "))
    leading = any(phrase in text.lower() for phrase in ("confusing about", "failed to find", "like more"))
    return descriptive and not leading


def _prompt_is_past(text):
    recall = any(phrase in text for phrase in ("Tell me about the last time", "Walk me through the last time"))
    loaded = any(word in text.lower() for word in ("frustrated", "hated", "wasted your time", "loved"))
    return recall and not loaded


def _mcq(skill, band, number, ask, snippets, key, predicate, method, work, nudge, step):
    marked = [predicate(text) for text in snippets]
    if sum(marked) != 1 or not marked[key]:
        raise ValueError(f"{skill}/{band}/{number}: expected exactly one visible feature")
    options = list(snippets)
    answer = "ABCD"[key]
    parts = (MEDIUM if band == "medium" else HARD).copy()
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
        "family": FAMILY, "format": "mcq", "question_text": ask,
        "options": options, "answer": answer,
        "distractor_reasons": ["" if i == key else "This option does not meet the stated interview-question criterion." for i in range(4)],
        "source_kind": "generated", "needs_figure": False,
        "checked_by": method,
        "key_receipt": {"method": f"independent text predicate: {method}", "value": "ABCD"[marked.index(True)]},
        "solution": f"{work} The qualifying prompt is: ‘{snippets[key]}’.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts, "difficulty_raw": sum(parts.values()),
    }


def _mcq_options(skill, band, number, ask, target, predicate, method, work, nudge, step):
    topic = (
        ("calendar", "appointment", "calendar", "reminders"),
        ("checkout", "payment", "order", "checkout"),
        ("dashboard", "weekly metrics", "team", "dashboard"),
    )[number - 1]
    if skill == "des_open_ended_questions":
        targets = (
            f"What changed in your routine after you began using the {topic[0]}?",
            f"How did you decide what to do when the {topic[0]} showed two conflicting entries, from when you noticed them to what you did next?",
            f"Describe the last situation in which you used the {topic[0]} to review {topic[1]}.",
        )
        if band == "medium":
            distractors = (
                f"Did you test the {topic[0]} during the session yesterday, and did you finish without contacting anyone?",
                f"Would you prefer a larger control on the next {topic[0]} screen?",
                f"Was the updated {topic[0]} clearer and more attractive to you?",
            )
        else:
            targets = (
                "Describe how you worked through a recent change to your calendar, from when you heard about the change to how your plans ended up.",
                "What changed during your most recent attempt to review the checkout details?",
                "How did you use the dashboard in the last meeting?",
            )
            distractors = (
                f"What was confusing about the new {topic[0]} after you failed to find the right control?",
                f"Would a redesigned {topic[0]} help you next month, or do you expect no change?",
                f"Which {topic[0]} do you like more, the old one or the new one?",
            )
        planted = targets[number - 1]
    else:
        targets = (
            f"Tell me about the last time you planned appointments with the {topic[0]}, including how you checked everyone's availability and the steps you took to confirm a time.",
            f"Walk me through the last time you completed a {topic[0]} purchase.",
            f"Tell me about the last time you shared {topic[1]} from the {topic[0]}.",
        )
        if band == "medium":
            distractors = (
                f"Do you think the {topic[0]} is clear and easy to use?",
                f"Would you use this {topic[0]} more often if the team added a filter that remembered the settings you chose last week?",
                f"Should the next {topic[0]} include more helpful reminders?",
            )
        else:
            targets = (
                "Walk me through the last time you moved an appointment after receiving a change request.",
                "Tell me about the last time you checked the order total before paying, including where you looked for the item cost and any delivery fees.",
                "Walk me through the last time you found a report.",
            )
            distractors = (
                f"Tell me about the last time the {topic[0]} frustrated you and wasted your time before you could complete the task.",
                f"What would you do if the {topic[0]} added an automatic summary next week?",
                f"Was the {topic[0]} useful when you tried the new version earlier in the session?",
            )
        planted = targets[number - 1]
    if not target or not predicate(planted) or any(predicate(text) for text in distractors):
        raise ValueError(f"{skill}/{band}/{number}: visible-text classification is not unique")
    key_position = (number - 1 + (3 if band == "hard" else 0) + (2 if skill == "des_the_mom_test" else 0)) % 4
    snippets = list(distractors)
    snippets.insert(key_position, planted)
    return _mcq(skill, band, number, ask, snippets, key_position, predicate, method, work, nudge, step)


def _leaf_mcqs(skill, unit, band, method, nudge, step):
    rows = []
    for i in range(1, 4):
        if unit == "open":
            ask = ("Which moderator prompt is genuinely open-ended, inviting an unbounded account rather than yes/no, preference, or agreement?"
                   if band == "medium" else
                   "A researcher wants a neutral prompt that lets a participant choose what aspect of an experience to describe. Which prompt best meets that constraint?")
            predicate = _prompt_is_open
            method = "classify neutral descriptive prompt text"
            work = "A genuinely open prompt invites a descriptive account without supplying the participant's judgment; yes/no and preference prompts constrain the answer."
            target = True
        else:
            ask = ("Which question asks for a concrete past behavior rather than a forecast or opinion?"
                   if band == "medium" else
                   "Which moderator prompt neutrally asks about a specific past action without assuming how the participant felt?")
            predicate = _prompt_is_past
            method = "match explicit past-episode phrase"
            work = "The target asks about a concrete recalled episode without presupposing its meaning; one past-sounding distractor leads the participant, while the others ask opinions or forecasts."
            target = True
        context = ("The session concerns calendar planning.", "The session concerns a checkout flow.", "The session concerns a team dashboard.")[i - 1]
        rows.append(_mcq_options(skill, band, i, f"{ask} {context}", target, predicate, method, work,
                                 nudge, step))
    return rows


def _numeric(skill, band, number, prompt, answer, check, method, work, nudge, step):
    if answer != check:
        raise ValueError(f"{skill}/{band}/{number}: independent check disagrees")
    parts = (MEDIUM if band == "medium" else HARD).copy()
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}", "family": FAMILY,
        "format": "numeric", "question_text": prompt,
        "answer": str(answer), "answer_value": float(answer), "tolerance": 0.05 if isinstance(answer, float) else 0,
        "source_kind": "generated", "needs_figure": False, "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(check)},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts, "difficulty_raw": sum(parts.values()),
    }


def _prototype(band):
    cases = [
        ("A prototype task counts as success only if the participant reaches the saved-draft screen without moderator help. P1 reached it unaided; P2 reached it after a hint; P3 stopped at search; P4 reached it unaided. How many successes?", 2,
         "Count only completed tasks reached without assistance.", "Exclude the hinted completion, then count unaided arrivals."),
        ("Four participants try a checkout prototype. Success means placing the order without a retry or moderator hint. Traces: A submits once unaided; B retries then submits; C submits after a hint; D exits before submit. How many meet the criterion?", 1,
         "Separate the success outcome from the path used to reach it.", "A retry or hint disqualifies a completion under this rule."),
        ("A task succeeds only on the first attempt and without assistance. In six sessions the traces are: completed unaided first try; completed after retry; incomplete; completed after hint; completed unaided first try; completed unaided after two retries. How many successes?", 2,
         "Apply both conditions to each trace, not just final completion.", "Keep only first-try completions with no moderator help."),
    ]
    hard = [
        ("A/B prototype test has 12 participants in each arm. Success requires completion without help; retry is allowed. A has 9 completed unaided, 2 completed after help, 1 incomplete. B has 8 completed unaided, 1 completed after help, 3 incomplete. What is the difference in success rate, A minus B, in percentage points rounded to 1 decimal place?", 8.3,
         "Use all 12 assigned participants in each denominator.", "Compute 9/12 and 8/12, subtract, then round to one decimal."),
        ("Two flows are tested with equal cohorts of 20. Success is completion without moderator intervention; retries are allowed. Flow A: 15 unaided completions. Flow B: 11 unaided completions. What is the relative increase in success rate for A over B, as a percent rounded to 1 decimal place?", 36.4,
         "First compare rates using the common cohort size.", "Relative increase divides the rate difference by Flow B's rate."),
        ("A prototype test enrolls 30 people; 4 sessions are invalidated before analysis. Among the remaining sessions, 18 finish unaided, 3 finish after a hint, and 5 do not finish. Success means unaided completion. What is the success rate rounded to 1 decimal place?", 69.2,
         "Remove invalid sessions from the denominator.", "Divide the unaided completions by 26 valid sessions and convert to percent."),
    ]
    rows = []
    medium_checks = [sum((True, False, False, True)), sum((True, False, False, False)), sum((True, False, False, False, True, False))]
    hard_checks = [round((9 / 12 - 8 / 12) * 100, 1), round(((15 / 20 - 11 / 20) / (11 / 20)) * 100, 1), round(18 / (30 - 4) * 100, 1)]
    for i, (stem, ans, nudge, step) in enumerate(cases, 1):
        if band == "medium":
            rows.append(_numeric("des_testing_with_prototypes", band, i, stem, ans, medium_checks[i - 1],
                "explicit success rule applied to individual traces", ("P1 and P4 qualify: 2 unaided completions.", "Only A places the order once unaided; B retries, C needs a hint, and D exits, so 1 qualifies.", "Sessions 1 and 5 satisfy both first-try and unaided conditions, so 2 qualify.")[i-1], nudge, step))
    for i, (stem, ans, nudge, step) in enumerate(hard, 1):
        if band == "hard":
            rows.append(_numeric("des_testing_with_prototypes", band, i, stem, ans, hard_checks[i - 1],
                "independent denominator and rate recomputation", ("A: 9/12=75.0%; B: 8/12=66.7%; difference=8.3 percentage points.", "A=15/20=75%; B=11/20=55%; (75−55)/55×100=36.4%.", "Valid sessions=30−4=26; 18/26×100=69.2%." )[i-1], nudge, step))
    return rows


def _case_outcome(band):
    medium = [
        ("A case study tracks 40 users before and after a redesign. Weekly task success rises from 22 users to 30 users, with the same cohort size both times. By how many percentage points did the success rate rise?", 20,
         "Convert both counts to rates over the same 40 users.", "Subtract the baseline rate from the follow-up rate."),
        ("In a case study, 18 of 30 users completed onboarding before a redesign and 24 of 30 after. What is the increase in successful users?", 6,
         "Keep the same cohort denominator in both observations.", "Subtract the baseline count from the follow-up count."),
        ("A portfolio case study reports 16 retained users out of 40 at baseline and 28 out of 40 after the intervention. By how many percentage points did retention change?", 30,
         "Compare rates, not raw counts.", "Find each percentage using 40, then take the difference."),
    ]
    hard = [
        ("A case study uses matched cohorts of 80. Task completion rises from 44/80 to 60/80. What is the relative increase in completion rate, percent rounded to 1 decimal place?", 36.4,
         "Compute the rate change relative to the baseline rate.", "Use (60−44)/44 × 100; the shared denominator cancels."),
        ("A redesign case study follows 120 people. Retention at 30 days is 72/120 before and 90/120 after. What is the absolute change in percentage points?", 15,
         "Use the same denominator for both retention rates.", "Subtract the two percentages."),
        ("A case study compares 50 matched users: baseline completion is 28/50; follow-up is 39/50. What is the relative lift over baseline, percent rounded to 1 decimal place?", 39.3,
         "Relative lift uses the baseline rate as its denominator.", "Compute the 11-user gain relative to 28 baseline completions."),
    ]
    data = medium if band == "medium" else hard
    checks = ([round((30 / 40 - 22 / 40) * 100), 24 - 18, round((28 / 40 - 16 / 40) * 100)] if band == "medium" else [round((60 - 44) / 44 * 100, 1), round((90 / 120 - 72 / 120) * 100), round((39 - 28) / 28 * 100, 1)])
    out = []
    for i, (stem, ans, nudge, step) in enumerate(data, 1):
        rounded = "rounded to 1 decimal place" in stem
        key = round(ans, 1) if rounded else ans
        out.append(_numeric("des_a_case_study_outcome", band, i, stem, key, checks[i - 1],
              "independent matched-denominator rate arithmetic",
              (("(30/40−22/40)×100=20 percentage points.", "24−18=6 additional successful users.", "(28/40−16/40)×100=30 percentage points.") if band == "medium" else ("(60−44)/44×100=36.4% relative increase.", "(90/120−72/120)×100=15 percentage points.", "(39−28)/28×100=39.3% relative lift."))[i-1],
              nudge, step))
    return out


def _moderation():
    cases = [
        ("An unmoderated prototype task uses a fixed script and no facilitator contact. In 8 sessions, logs show 2 moderator hints, 1 facilitator-directed restart, and 5 sessions with no contact. Count sessions whose outcome may be affected by facilitator intervention.", 3,
         "Count sessions with either a hint or directed restart once.", "Add the two intervention types; each listed session has one."),
        ("A study labels sessions unmoderated unless the researcher speaks or changes the task. Across 10 sessions, 1 researcher hint and 2 task changes occur in three different sessions. How many sessions remain unaffected by researcher intervention?", 7,
         "Find affected sessions first.", "Subtract the three distinct affected sessions from ten."),
        ("A team wants to compare unaided completion across moderated and unmoderated runs. Of 9 sessions, 2 contain a think-aloud prompt from a facilitator and 1 gets a navigation hint; these are separate sessions. How many sessions have no listed facilitator intervention?", 6,
         "Treat either spoken prompt or hint as intervention.", "Subtract the three affected sessions from the total."),
    ]
    checks = [2 + 1, 10 - (1 + 2), 9 - (2 + 1)]
    return [_numeric("des_moderated_vs_unmoderated", "medium", i, stem, ans, checks[i - 1],
        "count distinct runs with specified facilitator intervention",
        f"The listed interventions affect {ans if i == 1 else (10-ans if i == 2 else 3)} sessions; the requested count is {ans}.",
        nudge, step) for i, (stem, ans, nudge, step) in enumerate(cases, 1)]


def generate(seed=0):
    items = []
    for band in ("medium", "hard"):
        items += _leaf_mcqs("des_open_ended_questions", "open", band,
            "open-ended prompt text check", "Read the complete moderator prompt.", "Classify by whether it invites a descriptive response.")
        items += _leaf_mcqs("des_the_mom_test", "mom", band,
            "past-behavior prompt text check", "Look for evidence of an actual previous episode.", "Distinguish recalled behavior from opinions or forecasts.")
        items += _prototype(band)
        items += _case_outcome(band)
        if band == "medium":
            items += _moderation()
    return sorted(items, key=lambda item: item["id"])


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
