"""Design cases: research plan and screen critique items.

Difficulty rule:
  Research plan items — concepts: number of distinct flaw types (capped at 4);
  length: 1 for <3 tasks, 2 for 3, 3 for 4, 4 for 5; insight: 1 obvious, 2 less
  obvious, 3 trade-off; calculation: always 1.
  Screen items — concepts: distinct issues checked; length: 1 for ≤3 elements,
  2 for 4–5, 3 for 6–7, 4 for 8+; insight: 1 direct, 2 needs threshold knowledge,
  3 requires computation; calculation: 1 none, 2 one-step, 3 contrast ratio, 4 multi-step.
"""
from random import Random
from bank.common import write_items


# ---------------------------------------------------------------------------
# WCAG relative luminance helpers (used by screen items)
# ---------------------------------------------------------------------------

def _srgb(c: int) -> float:
    v = c / 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return 0.2126 * _srgb(r) + 0.7152 * _srgb(g) + 0.0722 * _srgb(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = luminance(fg), luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def on_8px_grid(px: int) -> bool:
    return px % 8 == 0


def type_scale_ratio(larger_px: int, smaller_px: int) -> float:
    return larger_px / smaller_px


# ---------------------------------------------------------------------------
# ITEMS — correct option FIRST, then 3 distractors
# distractor_reasons[0] == '' (correct); [1-3] explain why each wrong option
# is wrong.
# ---------------------------------------------------------------------------

ITEMS = [

    # -----------------------------------------------------------------------
    # RESEARCH PLAN ITEMS 1-20
    # -----------------------------------------------------------------------

    # 1 — easy (raw 5): no success measure
    {
        'question_text': (
            "A team at Velari is planning usability tests for their onboarding flow. "
            "Their plan reads: **Goal:** understand how new users set up their first project. "
            "**Participants:** 5 new users recruited via the product's sign-up waitlist. "
            "**Tasks:** (1) Create a workspace, (2) invite a colleague, (3) publish the first project. "
            "The session ends when all three tasks are complete. "
            "\n\nWhich single change most improves the rigour of this research plan?"
        ),
        'options': [
            "Add a clear success criterion for each task (e.g., completion rate ≥ 80%).",
            "Increase the number of participants to at least 10.",
            "Replace the think-aloud protocol with a post-session survey.",
            "Reorder the tasks so that publishing comes before workspace creation.",
        ],
        'distractor_reasons': [
            '',
            "More participants help precision but do not fix the core flaw; the plan lacks any success measure, so more sessions still produce uninterpretable results.",
            "Switching to a survey removes behavioural observation and does not address the missing success metric.",
            "Task order may matter for ecological validity but is not the primary flaw identified in the plan.",
        ],
        'solution': (
            "The plan has no stated success criterion, so there is no way to judge whether the goal was met. "
            "Adding a task-level success metric (e.g., completion rate) is the highest-priority fix. "
            "More participants, survey changes, or reordering tasks do not resolve this fundamental gap."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Usability Testing: What It Is, How to Do It, and Why (NN/g)',
            'url': 'https://www.nngroup.com/articles/usability-testing-101/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Without a predefined success criterion, researchers cannot determine whether the goal of a usability test has been achieved.',
            'attribution': '',
        },
    },

    # 2 — easy (raw 5): leading task
    {
        'question_text': (
            "The Nuvio team is testing their new checkout redesign. Their test script includes the task: "
            "*\"Please show us how easy it is to complete a purchase using the new checkout.\"* "
            "Participants: 5 customers who have bought on the platform before. "
            "Tasks: (1) add an item to cart, (2) show how easy checkout is. "
            "Success measure: task completion time. "
            "\n\nWhich flaw most undermines the validity of findings from this plan?"
        ),
        'options': [
            "The task wording is leading — it pre-supposes that checkout is easy and primes participants to confirm that belief.",
            "The plan has too few tasks to generate meaningful data.",
            "Using returning customers instead of first-time buyers introduces a sample bias.",
            "Measuring time is an inappropriate success metric for checkout tasks.",
        ],
        'distractor_reasons': [
            '',
            "Having two tasks is sparse but the critical validity threat is the leading language in task 2, not the count.",
            "Participant type may be a secondary concern but the leading task wording is the most direct threat to validity.",
            "Time-on-task is a legitimate metric for checkout flows; the leading wording is the stronger flaw.",
        ],
        'solution': (
            "The phrase 'show us how easy it is to…' is a leading task prompt. "
            "It telegraphs the expected outcome (ease) and suppresses critical behaviour. "
            "A neutral prompt such as 'Please complete a purchase' removes the prime. "
            "The other options are real design choices but none creates as direct a validity threat as a leading task."
        ),
        'tests': [{'skill': 'des_avoiding_leading_questions', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Writing Usability Tasks (NN/g)',
            'url': 'https://www.nngroup.com/articles/task-scenarios-usability-testing/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Leading task scenarios bias participants toward confirming the expected behaviour rather than revealing genuine usability problems.',
            'attribution': '',
        },
    },

    # 3 — easy (raw 5): only staff (wrong participants)
    {
        'question_text': (
            "Keptar's internal tools team plans to test a new expense-submission form. "
            "**Plan:** Goal: find pain points in the expense submission flow. "
            "Participants: 5 finance-team staff who process expenses daily. "
            "Tasks: (1) submit a hotel receipt, (2) add a mileage claim, (3) check approval status. "
            "Success measure: error count per task. "
            "\n\nWhich flaw in this plan most undermines the findings?"
        ),
        'options': [
            "Participants are power users of the finance system, not the typical expense submitters the form is designed for.",
            "The plan tests too many tasks — three tasks is excessive for a single session.",
            "Error count is a poor metric; completion rate would be more informative.",
            "The team should run the test remotely to reach a wider participant pool.",
        ],
        'distractor_reasons': [
            '',
            "Three tasks is a reasonable session scope; the wrong participant type is a more fundamental flaw.",
            "Error count is a legitimate metric aligned to the goal; participant mismatch is the dominant flaw.",
            "Remote vs. moderated is a secondary concern; the participant group mismatch is the core problem.",
        ],
        'solution': (
            "Finance staff who process expenses every day are domain experts with learned workarounds. "
            "The form is meant for all employees submitting occasional claims. "
            "Expert participants mask usability problems that novices would surface. "
            "Recruiting typical submitters (non-finance employees) is the most critical fix."
        ),
        'tests': [{'skill': 'des_recruiting_and_sampling', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Recruiting Usability-Study Participants (NN/g)',
            'url': 'https://www.nngroup.com/articles/recruiting-usability-study-participants/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Participants should represent the actual target audience, not internal staff who have learned the system.',
            'attribution': '',
        },
    },

    # 4 — easy (raw 5): too few sessions then claims universal pattern
    {
        'question_text': (
            "A designer at Flova ran 3 unmoderated sessions on their search feature and concluded: "
            "*'Users universally prefer the new autocomplete over the old search bar.'* "
            "**Plan details:** Goal: compare autocomplete vs. old search. "
            "Participants: 3 volunteers from a Slack community. Tasks: (1) find a product by name, "
            "(2) find a product by category. Success measure: preference rating (1–5). "
            "\n\nWhich flaw most undermines the universal-pattern claim?"
        ),
        'options': [
            "Three sessions is far too small a sample to support a claim of universal preference.",
            "The tasks are too narrow — only search tasks were included.",
            "Using a Slack community for recruitment introduces convenience bias.",
            "Preference ratings are a subjective measure and should be replaced with task completion.",
        ],
        'distractor_reasons': [
            '',
            "Task scope is reasonable for a focused comparison; the sample size is the fatal flaw in a universality claim.",
            "Convenience sampling is a real concern but cannot explain or fix the universality claim from 3 people.",
            "Preference ratings are appropriate for a preference comparison study; sample size is the primary issue.",
        ],
        'solution': (
            "Claiming a universal pattern from 3 participants is statistically indefensible. "
            "Research guidance recommends at least 5 participants for qualitative insight, "
            "and quantitative preference claims require substantially more. "
            "The word 'universally' cannot be supported by 3 data points regardless of other plan choices."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Why You Only Need to Test with 5 Users (NN/g)',
            'url': 'https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Five participants reveal the majority of usability problems; claims of universal patterns require substantially larger samples.',
            'attribution': '',
        },
    },

    # 5 — easy (raw 6): leading task ("show how easy it is to")
    {
        'question_text': (
            "Zexo's research team is testing a new onboarding wizard. Their script reads: "
            "**Goal:** assess whether the new wizard helps users set up faster. "
            "**Participants:** 5 people who have never used Zexo. "
            "**Tasks:** (1) *'Please show us how quickly you can set up your first dashboard — we have made it really fast!'* "
            "(2) connect a data source, (3) name and save the dashboard, (4) share with a colleague. "
            "**Success measure:** time-on-task for task 1. "
            "\n\nWhich change most improves the validity of this plan?"
        ),
        'options': [
            "Rewrite task 1 as a neutral scenario: 'You have just joined Zexo — please set up your first dashboard.'",
            "Replace time-on-task with a satisfaction rating for task 1.",
            "Move task 1 to the end so participants are warmed up before timing starts.",
            "Increase the number of participants from 5 to 8 to improve reliability.",
        ],
        'distractor_reasons': [
            '',
            "Satisfaction ratings do not fix the leading language that biases the participant's approach to the task.",
            "Reordering tasks does not remove the priming effect of 'we have made it really fast'.",
            "More participants do not neutralise the leading task wording that distorts all responses.",
        ],
        'solution': (
            "Task 1 is leading in two ways: 'show us how quickly' frames the goal as speed, "
            "and 'we have made it really fast' primes participants to expect ease. "
            "A neutral scenario removes both primes. "
            "Changing the metric, reordering tasks, or adding participants do not fix the leading language."
        ),
        'tests': [{'skill': 'des_avoiding_leading_questions', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 3, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Writing Usability Tasks (NN/g)',
            'url': 'https://www.nngroup.com/articles/task-scenarios-usability-testing/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Leading task scenarios bias participants toward confirming the expected behaviour rather than revealing genuine usability problems.',
            'attribution': '',
        },
    },

    # 6 — easy (raw 6): only power users
    {
        'question_text': (
            "Truve's product team plans to research whether their advanced filter panel is discoverable. "
            "**Plan:** Goal: test whether users can find and use the filter panel. "
            "**Participants:** 6 Truve power users selected from the top-10%-by-usage cohort. "
            "**Tasks:** (1) filter results by date range, (2) combine two filters, "
            "(3) save a filter preset, (4) clear all filters. "
            "**Success measure:** task completion rate. "
            "\n\nWhich flaw most undermines this plan's ability to meet its stated goal?"
        ),
        'options': [
            "Participants are power users — they have already discovered the filter panel, so the study cannot measure discoverability for new users.",
            "Four tasks is too many; sessions should be limited to two tasks.",
            "Completion rate alone does not capture how difficult the tasks felt.",
            "The goal says 'discoverability' but no task asks participants to find the panel from scratch.",
        ],
        'distractor_reasons': [
            '',
            "Session length is a practical concern, not the core validity threat from recruiting the wrong participants.",
            "Adding a satisfaction measure is worthwhile but does not fix the sample mismatch.",
            "This is a secondary flaw — it compounds the participant issue but the sample type is the primary threat.",
        ],
        'solution': (
            "Discoverability research requires participants who have not yet seen the feature. "
            "Top-10%-by-usage power users have already found the filter panel; "
            "their performance tells you nothing about how a new user discovers it. "
            "Recruiting new or infrequent users is the most critical fix."
        ),
        'tests': [{'skill': 'des_recruiting_and_sampling', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 3, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Recruiting Usability-Study Participants (NN/g)',
            'url': 'https://www.nngroup.com/articles/recruiting-usability-study-participants/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Participants should represent the actual target audience, not internal staff who have learned the system.',
            'attribution': '',
        },
    },

    # 7 — easy (raw 7): closed/leading question in script
    {
        'question_text': (
            "Mindo's research team is running discovery interviews about their notification settings. "
            "Their guide includes: **Q1:** 'Do you feel overwhelmed by too many notifications?' "
            "**Q2:** 'What do you do when you get a notification?' "
            "**Q3:** 'Would a weekly digest email solve your notification problem?' "
            "**Q4:** 'Tell me about the last time a notification helped you.' "
            "\n\nWhich question most undermines the quality of the discovery data?"
        ),
        'options': [
            "Q3 — it names a specific solution and asks participants to validate it rather than surfacing their actual needs.",
            "Q1 — it is a closed yes/no question and may introduce negative framing.",
            "Q2 — it is too broad and may produce unfocused answers.",
            "Q4 — asking about a single incident may not reflect typical behaviour.",
        ],
        'distractor_reasons': [
            '',
            "Q1 is closed and slightly leading, but solution-suggestion (Q3) is a more serious bias because it primes a specific fix.",
            "Q2 is appropriately open-ended and behavioural; it is not the primary flaw.",
            "Critical-incident questions like Q4 are a valid discovery technique; Q3 is the more serious issue.",
        ],
        'solution': (
            "Q3 names a specific solution (weekly digest email) and asks whether it would 'solve' a 'problem', "
            "simultaneously presupposing a problem exists and anchoring participants to a proposed fix. "
            "This suppresses alternative solutions and validates the team's assumption rather than the user's experience. "
            "Q1 is also imperfect (closed, negative-framed) but Q3 is the stronger validity threat."
        ),
        'tests': [{'skill': 'des_avoiding_leading_questions', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 3, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'The Mom Test by Rob Fitzpatrick',
            'url': 'https://www.momtestbook.com/',
            'licence': 'momtestbook.com',
            'quote': False,
            'anchor': 'Asking whether a specific solution would work plants the solution in the participant\'s mind and primes validation rather than discovery.',
            'attribution': '',
        },
    },

    # 8 — medium (raw 8): asking about future behaviour + mom test
    {
        'question_text': (
            "Polra's team is evaluating demand for a new team-reporting feature before building it. "
            "Their interview guide: **Goal:** understand how managers would use team reports. "
            "**Participants:** 6 current Polra team managers. "
            "**Questions:** (1) 'Tell me about the last time you had to report on team progress.' "
            "(2) 'How often do you think you would use a weekly automated report?' "
            "(3) 'What information would you want in that report?' "
            "(4) 'Walk me through how your team currently shares updates.' "
            "\n\nWhich flaw most undermines the reliability of the data collected?"
        ),
        'options': [
            "Q2 asks participants to predict future usage frequency — people are poor at forecasting their own behaviour.",
            "Q1 is retrospective and may not reflect current practice accurately.",
            "Q3 invites participants to design the feature, which may exceed their knowledge.",
            "Six participants is too few to reach saturation for managerial insights.",
        ],
        'distractor_reasons': [
            '',
            "Retrospective questions about concrete past events are a recommended technique; asking about the future is a stronger threat.",
            "Asking what information users want is a valid feature-scoping question, less problematic than future prediction.",
            "Six managers is a reasonable qualitative sample; predicting future behaviour is the primary reliability threat.",
        ],
        'solution': (
            "Q2 asks participants to estimate how often they 'would use' a feature that does not yet exist. "
            "Research consistently shows that stated future intentions overestimate actual future usage. "
            "The Mom Test principle is to focus on past behaviour: 'Tell me about the last time you had to compile a report manually.' "
            "Q1 and Q4 do this correctly; Q2 does not."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 0.5}, {'skill': 'des_avoiding_leading_questions', 'w': 0.5}],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'The Mom Test by Rob Fitzpatrick',
            'url': 'https://www.momtestbook.com/',
            'licence': 'momtestbook.com',
            'quote': False,
            'anchor': 'People are optimistic about their future behaviour; ask about the past to get reliable data.',
            'attribution': '',
        },
    },

    # 9 — medium (raw 8): wrong method for the goal (moderated vs unmoderated)
    {
        'question_text': (
            "Sentu's team wants to understand *why* users abandon their account-creation form midway. "
            "**Plan:** Goal: identify reasons for abandonment. "
            "**Method:** unmoderated remote usability test on a panel platform. "
            "**Participants:** 10 people who match Sentu's target demographics. "
            "**Tasks:** (1) create an account, (2) rate difficulty (1–5). "
            "**Success measure:** completion rate and difficulty rating. "
            "\n\nWhich flaw most limits the team's ability to reach their stated goal?"
        ),
        'options': [
            "An unmoderated test cannot capture the reasons behind abandonment — only a moderated session with think-aloud can probe why users stop.",
            "The sample size of 10 is too large for an exploratory study; 5 would surface more issues per cost.",
            "Rating difficulty immediately after each task inflates self-reported scores due to completion bias.",
            "The goal requires a longitudinal study; a single session cannot reveal abandonment patterns.",
        ],
        'distractor_reasons': [
            '',
            "Ten participants is not excessive; the method mismatch with the goal is the primary problem.",
            "Post-task ratings have limitations, but they are not why the team cannot understand reasons for abandonment.",
            "Abandonment in a single-session task is observable; a longitudinal study is not required to meet the stated goal.",
        ],
        'solution': (
            "The goal is to understand *why* users abandon — a qualitative, motivational question. "
            "Unmoderated tests record actions but cannot prompt participants to explain their decisions. "
            "A moderated session with think-aloud protocol allows the researcher to ask follow-up questions "
            "at the moment of abandonment. The method is the core mismatch."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 0.5}, {'skill': 'des_avoiding_leading_questions', 'w': 0.5}],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Moderated vs. Unmoderated Usability Studies (NN/g)',
            'url': 'https://www.nngroup.com/articles/moderated-remote-usability-test/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Unmoderated tests capture what users do but cannot reveal why they do it without follow-up probing.',
            'attribution': '',
        },
    },

    # 10 — medium (raw 8): consent not mentioned
    {
        'question_text': (
            "Cadex is planning a 60-minute in-person usability study on their mobile banking prototype. "
            "**Plan:** Goal: measure task completion on 5 key banking flows. "
            "**Participants:** 8 adults recruited via a research panel. "
            "**Tasks:** (1) check balance, (2) transfer funds, (3) pay a bill, (4) freeze a card. "
            "**Success measure:** task completion rate and time-on-task. "
            "Sessions will be recorded (screen + audio). "
            "\n\nWhich critical element is missing from this plan?"
        ),
        'options': [
            "The plan does not mention obtaining informed consent or explaining to participants that sessions will be recorded.",
            "The plan does not include a post-task questionnaire to capture satisfaction scores.",
            "Four tasks is insufficient; at least six tasks are needed for 60-minute sessions.",
            "The plan should specify whether a facilitator script will be used.",
        ],
        'distractor_reasons': [
            '',
            "Post-task questionnaires are optional; consent for recording is an ethical and legal requirement.",
            "Four well-designed tasks can fill 60 minutes; consent is a non-negotiable omission.",
            "A facilitator script is best practice but not ethically mandated; informed consent is.",
        ],
        'solution': (
            "Recording participants without their knowledge or consent is unethical and in many jurisdictions illegal. "
            "Any plan involving session recording must include explicit informed consent before recording begins. "
            "This is an ethical requirement, not a methodological preference. "
            "Post-task questionnaires, task count, and facilitator scripts are quality improvements, not requirements."
        ),
        'tests': [{'skill': 'des_recruiting_and_sampling', 'w': 0.5}, {'skill': 'des_research_planning', 'w': 0.5}],        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'User Research Ethics (GOV.UK Service Manual)',
            'url': 'https://www.gov.uk/service-manual/user-research/getting-users-consent-for-research',
            'licence': 'OGL v3.0',
            'quote': False,
            'anchor': 'You must get informed consent from research participants before recording them.',
            'attribution': 'Contains public sector information licensed under the Open Government Licence v3.0.',
        },
    },

    # 11 — medium (raw 9): think-aloud + test script mismatch
    {
        'question_text': (
            "Velari's team is using a think-aloud protocol to explore how new users form a mental model of their app. "
            "Their test script includes: (1) 'Rate how intuitive you found the navigation (1–5).' "
            "(2) 'Did you find what you were looking for?' (3) 'How would you describe the purpose of this app?' "
            "(4) 'Score your overall satisfaction with the experience.' "
            "\n\nWhich aspect of this script most conflicts with the stated exploratory goal?"
        ),
        'options': [
            "The tasks are all closed evaluative questions — they measure opinion but do not elicit the think-aloud narration needed to build a mental model.",
            "The script has too many questions; think-aloud sessions should include only one open prompt.",
            "The satisfaction score (Q4) should come before the navigation rating to avoid anchoring.",
            "Mental model research requires card-sorting, not think-aloud.",
        ],
        'distractor_reasons': [
            '',
            "Session length and question count are not the core problem; the question type (closed rating vs. open exploration) is.",
            "Order effects are a minor concern compared to the type mismatch between closed ratings and think-aloud exploration.",
            "Think-aloud is an appropriate method for mental model research; the script content is the problem, not the method.",
        ],
        'solution': (
            "Think-aloud protocol requires open tasks that prompt narration during active use, "
            "e.g., 'Find a way to share your first project and tell me what you are thinking as you go.' "
            "Closed rating scales (Q1, Q2, Q4) produce evaluative scores, not exploratory narration. "
            "The script should be rewritten with scenario-based tasks that invite commentary."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 1.0}],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 3, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Thinking Aloud: The #1 Usability Tool (NN/g)',
            'url': 'https://www.nngroup.com/articles/thinking-aloud-the-1-usability-tool/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Think-aloud requires open tasks that encourage participants to narrate their experience, not closed rating scales.',
            'attribution': '',
        },
    },

    # 12 — medium (raw 9): SUS administered before task completion
    {
        'question_text': (
            "Nuvio's team ran a usability test of their settings panel. After the welcome and briefing, "
            "they asked participants to complete the System Usability Scale (SUS) questionnaire, "
            "then gave three tasks: (1) change notification preferences, (2) link a third-party account, "
            "(3) export account data. After tasks, participants rated overall experience (1–5). "
            "\n\nWhich flaw most undermines the SUS data?"
        ),
        'options': [
            "SUS was administered before participants attempted any tasks — their ratings reflect expectations, not experience.",
            "The SUS has 10 items and is too long to place at any point in a 3-task session.",
            "SUS and the post-task satisfaction rating measure the same construct, making one redundant.",
            "Settings-panel tasks are too domain-specific for the generic SUS instrument.",
        ],
        'distractor_reasons': [
            '',
            "SUS length is not the issue; timing is — SUS must be completed after tasks to reflect actual use experience.",
            "SUS and satisfaction ratings can coexist; both are invalidated by placement before tasks.",
            "SUS is validated for a wide range of system types including settings panels; timing is the flaw.",
        ],
        'solution': (
            "SUS measures *perceived* usability and must be completed immediately after participants finish all tasks, "
            "while the experience is fresh. Administering SUS before tasks means participants are rating an imagined "
            "or expected experience, not an observed one. The resulting scores are invalid as a usability measure."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 0.6}, {'skill': 'des_avoiding_leading_questions', 'w': 0.4}],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 3, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'System Usability Scale (SUS) (NN/g)',
            'url': 'https://www.nngroup.com/articles/measuring-perceived-usability-sus/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'SUS should be administered immediately after participants have completed the tasks, before any debriefing.',
            'attribution': '',
        },
    },

    # 13 — medium (raw 9): analysis grouped by researcher bias
    {
        'question_text': (
            "Keptar's research team completed 8 interviews about how junior designers share work-in-progress. "
            "During affinity mapping, the lead researcher sorted notes into groups: "
            "'Sharing for feedback', 'Sharing to show progress', 'Sharing to get sign-off'. "
            "These groups were defined before the team reviewed the notes, based on the researcher's hypothesis. "
            "Tasks covered: (1) describe last sharing scenario, (2) who they share with, (3) what happens after sharing, "
            "(4) biggest frustrations with sharing. "
            "\n\nWhich flaw most undermines the credibility of the analysis?"
        ),
        'options': [
            "Affinity groups were defined by the researcher's hypothesis before reviewing the data, introducing confirmation bias into the synthesis.",
            "Eight interviews is too small a sample to perform affinity mapping reliably.",
            "The interview covered four topics — this is too broad for a single study and dilutes the findings.",
            "The researcher should have used a closed card-sort instead of affinity mapping.",
        ],
        'distractor_reasons': [
            '',
            "Eight interviews is a reasonable qualitative sample; the pre-defined grouping is the methodological flaw.",
            "Four topic areas in a single interview is a common and valid structure; the analysis bias is the main problem.",
            "Card-sorting is a different method used to test information architecture, not to synthesise interview data.",
        ],
        'solution': (
            "Affinity mapping should be a bottom-up process: individual data points are grouped by emergent themes. "
            "When a researcher pre-defines groups and then sorts data into them, the process confirms the starting hypothesis "
            "rather than discovering what the data actually shows. "
            "The fix is to build groups inductively from raw notes."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 1.0}],
        'difficulty_parts': {'concepts': 2, 'length': 4, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Affinity Diagramming for UX Research (NN/g)',
            'url': 'https://www.nngroup.com/articles/affinity-diagram/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Affinity mapping works best as a bottom-up process where themes emerge from the data rather than being imposed by researcher hypotheses.',
            'attribution': '',
        },
    },

    # 14 — medium (raw 10): success metric defined post hoc
    {
        'question_text': (
            "Flova ran a usability test of their order-tracking page. After observing sessions, "
            "the team reviewed recordings and decided: "
            "*'We will count a task as successful if the user finds the delivery date within 45 seconds.'* "
            "This threshold was chosen because most participants took about 40–50 seconds. "
            "**Study details:** Goal: measure how quickly users locate the delivery date. "
            "Participants: 6 recent Flova customers. "
            "Tasks: (1) find today's estimated delivery date, (2) find the tracking number, "
            "(3) check whether the parcel has left the warehouse, (4) contact support about the order. "
            "Success measure: defined after data collection. "
            "\n\nWhich flaw most undermines the validity of the success rate metric?"
        ),
        'options': [
            "The success threshold (45 s) was defined after observing the data, making it circular — the metric was fitted to the results rather than predicting them.",
            "45 seconds is too generous a threshold; industry benchmarks suggest 30 seconds for a simple lookup.",
            "Four tasks is too many for a timing study; each additional task reduces focus on task 1.",
            "Six participants is insufficient to calculate a reliable task success rate.",
        ],
        'distractor_reasons': [
            '',
            "There is no universal 30-second benchmark; the post-hoc definition is the core validity threat regardless of the threshold value.",
            "Task count affects fatigue but does not explain why a post-hoc threshold is methodologically invalid.",
            "Six participants can yield a task success rate; the post-hoc metric definition is the dominant flaw.",
        ],
        'solution': (
            "Defining success criteria after observing data is circular: the threshold is chosen to match the results, "
            "not to predict meaningful success. The metric then cannot distinguish good performance from poor performance "
            "relative to a user need. Success criteria must be set before data collection, ideally grounded in a user goal "
            "(e.g., 'users need to find their delivery date before deciding whether to contact support')."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 1.0}],
        'difficulty_parts': {'concepts': 2, 'length': 4, 'insight': 3, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Measuring Usability: Task Success Rate (NN/g)',
            'url': 'https://www.nngroup.com/articles/task-completion-rate-definition/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Success criteria should be defined before data collection to avoid retrofitting thresholds to observed results.',
            'attribution': '',
        },
    },

    # 15 — hard (raw 12): two flaws — leading task + no success measure
    {
        'question_text': (
            "Zexo's team is evaluating a redesigned dashboard. Their plan has two embedded flaws. "
            "**Goal:** determine whether the new layout helps users complete their daily workflow faster. "
            "**Participants:** 7 existing Zexo users (all account types). "
            "**Tasks:** (1) *'Please show us how the new layout makes your morning check faster — just dive in!'* "
            "(2) review pending alerts, (3) run a weekly summary report, "
            "(4) archive completed items, (5) adjust personal preferences. "
            "**Success measure:** not defined. "
            "\n\nWhich of the two flaws most directly undermines the stated goal of *determining whether* the layout helps?"
        ),
        'options': [
            "The absence of a success measure means there is no criterion to judge whether 'faster' has been achieved — the goal cannot be answered regardless of how the sessions go.",
            "The leading task (task 1) primes participants to narrate speed benefits rather than reveal genuine friction.",
            "Both flaws equally prevent the team from meeting the goal.",
            "Using existing users instead of new users makes the speed comparison invalid.",
        ],
        'distractor_reasons': [
            '',
            "The leading task is a real flaw that distorts task 1 data, but even with neutral task wording the absence of a success metric means no conclusion can be drawn.",
            "Both flaws are present but they affect different things: the leading task distorts task 1 specifically; the missing metric makes the entire goal unanswerable.",
            "Existing users are appropriate for a workflow comparison; both identified flaws are more critical than participant type.",
        ],
        'solution': (
            "The goal is to *determine whether* the new layout is faster. Without a predefined success measure "
            "(e.g., task completion time compared to a baseline), no conclusion is possible. "
            "Even perfectly neutral task wording produces uninterpretable data if there is no criterion for 'faster'. "
            "The leading task distorts task 1 specifically, but the missing metric invalidates the entire study goal. "
            "Fix the success measure first, then neutralise the leading wording."
        ),
        'tests': [
            {'skill': 'des_research_planning', 'w': 0.5},
            {'skill': 'des_avoiding_leading_questions', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 4, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Usability Testing: What It Is, How to Do It, and Why (NN/g)',
            'url': 'https://www.nngroup.com/articles/usability-testing-101/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Without a predefined success criterion, researchers cannot determine whether the goal of a usability test has been achieved.',
            'attribution': '',
        },
    },

    # 16 — hard (raw 12): power users + future behaviour question
    {
        'question_text': (
            "Truve is evaluating demand for an AI-powered reporting assistant before committing to build it. "
            "**Goal:** understand whether target users want an AI assistant for reporting. "
            "**Participants:** 8 Truve super-users (top 5% by feature usage). "
            "**Questions:** (1) 'Tell me about the last time you built a report manually.' "
            "(2) 'How many hours a week do you think you would save with an AI assistant?' "
            "(3) 'Walk me through your current reporting workflow.' "
            "(4) 'What is the biggest frustration in your reporting process today?' "
            "(5) 'Would you pay $20 extra per month for this feature?' "
            "\n\nThis plan has two planted flaws. Which matters most for the goal of assessing genuine user demand?"
        ),
        'options': [
            "Q2 and Q5 both ask participants to predict hypothetical future behaviour — answers will overestimate demand regardless of who is asked.",
            "The participant sample (super-users) is not representative of average users, so demand signals will be inflated.",
            "Q2 is the more serious flaw because hours-saved predictions are notoriously optimistic and unverifiable.",
            "Q5 is the more serious flaw because willingness-to-pay questions are known to overstate purchase intent.",
        ],
        'distractor_reasons': [
            '',
            "Super-user sampling is a real concern, but even with representative participants, future-behaviour questions still produce unreliable demand signals.",
            "Q2 is problematic, but isolating it understates the combined effect of two future-behaviour questions (Q2 and Q5) together.",
            "Q5 is problematic, but isolating it understates the combined effect; both questions share the same root flaw.",
        ],
        'solution': (
            "Both Q2 (hours saved) and Q5 (willingness to pay) ask participants to predict their future behaviour. "
            "The Mom Test shows that such predictions consistently overestimate real usage and purchase intent. "
            "Even well-recruited participants cannot accurately forecast what they would do in a future scenario. "
            "Questions 1, 3, and 4 follow best practice by anchoring to past, observed behaviour. "
            "The participant sample compounds this flaw but is secondary: even a perfect sample cannot rescue "
            "data from future-behaviour questions."
        ),
        'tests': [
            {'skill': 'des_recruiting_and_sampling', 'w': 0.5},
            {'skill': 'des_research_planning', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 4, 'length': 4, 'insight': 3, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'The Mom Test by Rob Fitzpatrick',
            'url': 'https://www.momtestbook.com/',
            'licence': 'momtestbook.com',
            'quote': False,
            'anchor': 'People are optimistic about their future behaviour; ask about the past to get reliable data.',
            'attribution': '',
        },
    },

    # 17 — hard (raw 12): 4 sessions + grouped by researcher assumption
    {
        'question_text': (
            "Mindo ran 4 interviews about how small-business owners track invoices. "
            "After the sessions the researcher sorted every note into three pre-defined columns: "
            "'Manual trackers', 'App users', 'Mixed approach'. These columns were drawn from the team's hypothesis. "
            "The report states: *'We identified three distinct user segments with clearly different needs.'* "
            "**Study details:** Questions covered: (1) current invoicing tools, (2) last invoice chase, "
            "(3) biggest pain point, (4) ideal solution, (5) budget for tools. "
            "\n\nThis plan has two flaws. Which most seriously undermines the segmentation claim?"
        ),
        'options': [
            "The affinity groups were pre-defined by team hypothesis before data review — the segments were imposed, not discovered.",
            "Four sessions is too few to reliably identify three distinct segments.",
            "Both flaws are equally damaging: low sample size and biased analysis together make the claim untenable.",
            "Asking about an ideal solution (Q4) anchors participants to solutions and distorts segmentation data.",
        ],
        'distractor_reasons': [
            '',
            "Four sessions is a limitation for segment claims, but hypothesis-driven grouping is more directly responsible for the false certainty of 'clearly different needs'.",
            "The two flaws are not equally damaging — the analysis method is the more direct cause of an invalid segment claim because it would produce the same three segments regardless of what the data said.",
            "Q4 is a secondary concern; the analysis method is the dominant cause of the invalid segmentation claim.",
        ],
        'solution': (
            "Pre-defining affinity columns from team hypotheses means the researcher is confirming assumptions, "
            "not discovering patterns. The same three columns would result regardless of what participants said. "
            "Four sessions is also too few to establish segments, but the analysis method is the more direct "
            "cause of the false certainty expressed in 'clearly different needs'."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 1.0}],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 3, 'calculation': 2},
        'checked_by': 'anchor',
        'source': {
            'title': 'Affinity Diagramming for UX Research (NN/g)',
            'url': 'https://www.nngroup.com/articles/affinity-diagram/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Affinity mapping works best as a bottom-up process where themes emerge from the data rather than being imposed by researcher hypotheses.',
            'attribution': '',
        },
    },

    # 18 — hard (raw 12): moderated vs unmoderated + think-aloud mismatch
    {
        'question_text': (
            "Polra wants to understand *why* users abandon their three-step onboarding wizard. "
            "They choose unmoderated remote testing with the following script: "
            "(1) 'Complete the onboarding wizard at your own pace.' "
            "(2) 'Rate each step out of 5 for ease.' "
            "(3) 'Write a comment about anything confusing.' "
            "(4) 'Did you complete all three steps?' (yes/no) "
            "(5) 'What would you change about the experience?' "
            "The plan has two flaws related to method choice and script design. "
            "\n\nWhich of the two flaws most directly prevents reaching the stated goal?"
        ),
        'options': [
            "Using an unmoderated format means researchers cannot observe or probe the moment of abandonment — there is no way to capture *why* users stop.",
            "The script lacks open think-aloud prompts; closed ratings and yes/no questions cannot reveal reasons.",
            "Both flaws are equally responsible: without think-aloud, the method cannot capture reasons even if moderated.",
            "Written comments (Q3) are unreliable because participants self-censor in text.",
        ],
        'distractor_reasons': [
            '',
            "Closed-format questions are a real flaw, but even open questions in an unmoderated session still cannot capture the moment of abandonment with follow-up probing.",
            "If the session were moderated, a skilled facilitator could probe abandonment in real time even without a formal think-aloud prompt; unmoderated format is the deeper block.",
            "Written comments can surface useful information; the method format is the more fundamental barrier to the goal.",
        ],
        'solution': (
            "Understanding *why* users abandon requires observing the moment of abandonment and asking probing questions "
            "in real time — the hallmark of a moderated session. Unmoderated tests capture completion rates and ratings, "
            "but when a participant stops, the researcher cannot ask 'What stopped you here?' "
            "The script's closed format compounds this, but it is the method choice that is the primary block: "
            "even open-ended questions in an unmoderated session cannot substitute for real-time probing."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 0.5}, {'skill': 'des_avoiding_leading_questions', 'w': 0.5}],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 3, 'calculation': 2},
        'checked_by': 'anchor',
        'source': {
            'title': 'Moderated vs. Unmoderated Usability Studies (NN/g)',
            'url': 'https://www.nngroup.com/articles/moderated-remote-usability-test/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Unmoderated tests capture what users do but cannot reveal why they do it without follow-up probing.',
            'attribution': '',
        },
    },

    # 19 — hard (raw 13): SUS + task success rate + research planning
    {
        'question_text': (
            "Sentu ran a study on their payment flow. Plan: 8 participants, 5 tasks. "
            "SUS was administered at the start. Task success was coded as 'pass' if the participant "
            "completed the task without asking for help — this threshold was decided after reviewing recordings. "
            "The final report states: *'SUS score of 72 (Good) and 85% task success rate confirm the payment flow is ready to launch.'* "
            "**Tasks:** (1) add a payment method, (2) make a payment, (3) set a payment limit, "
            "(4) view payment history, (5) dispute a charge. "
            "\n\nThis plan has three flaws. Which two most directly invalidate the launch-readiness claim?"
        ),
        'options': [
            "SUS before tasks (not a measure of experience) and post-hoc success threshold (circular metric) — both scores are methodologically invalid.",
            "Post-hoc success threshold and 8 participants (too few for a 5-task quantitative claim).",
            "SUS before tasks and 8 participants — the sample is too small for a SUS benchmark comparison.",
            "All three flaws equally invalidate the claim; no single pair is more damaging.",
        ],
        'distractor_reasons': [
            '',
            "Sample size is a concern for quantitative claims, but a post-hoc threshold and pre-task SUS are more directly responsible for the two scores being meaningless as measurements.",
            "Sample size affects precision; the pre-task SUS is the more direct invalidation of the SUS score claim.",
            "The two method flaws (SUS timing, post-hoc threshold) produce scores that are invalid by definition, regardless of sample size.",
        ],
        'solution': (
            "SUS administered before tasks measures expectation, not experience — the 72 score reflects what participants "
            "thought before using the system. The post-hoc success threshold (defined after watching recordings) is circular: "
            "the bar was set where the data already sat. Both metric values are therefore meaningless as evidence of "
            "launch readiness. The sample size is a secondary concern; it affects confidence intervals, not the validity "
            "of the measurement method itself."
        ),
        'tests': [{'skill': 'des_research_planning', 'w': 1.0}],
        'difficulty_parts': {'concepts': 4, 'length': 4, 'insight': 3, 'calculation': 2},
        'checked_by': 'anchor',
        'source': {
            'title': 'System Usability Scale (SUS) (NN/g)',
            'url': 'https://www.nngroup.com/articles/measuring-perceived-usability-sus/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'SUS should be administered immediately after participants have completed the tasks, before any debriefing.',
            'attribution': '',
        },
    },

    # 20 — hard (raw 14): leading + recruiting + synthesising
    {
        'question_text': (
            "Cadex's team completed a study to validate a new dashboard for financial advisers. "
            "**Participants:** 10 Cadex sales staff (not financial advisers). "
            "**Task 1:** *'Show us how the dashboard makes your reporting effortless.'* "
            "**Tasks 2–5:** export a client report, filter by date, compare two portfolios, share with a client. "
            "**Analysis:** The researcher grouped themes by feature area (reports, filters, sharing, comparison) "
            "— groups defined before reviewing notes. "
            "**Finding:** *'All participants found the dashboard intuitive and reporting is effortless.'* "
            "\n\nThis plan has three flaws. Which flaw most directly inflates the 'intuitive and effortless' finding?"
        ),
        'options': [
            "Task 1 is leading — 'effortless' is in the task prompt itself, priming participants to narrate ease rather than surface friction.",
            "Participants are sales staff, not financial advisers, so they lack domain context that would reveal real workflow problems.",
            "Pre-defined affinity groups suppress emergent friction themes that do not fit the feature-area categories.",
            "All three flaws contribute equally to the inflated finding.",
        ],
        'distractor_reasons': [
            '',
            "Wrong participants is a real flaw that may hide domain-specific friction, but it doesn't directly cause 'effortless' to appear in task narrations.",
            "Pre-defined groups can hide friction themes, but the leading task prompt directly inserts the word 'effortless' into participants' minds.",
            "The leading task prompt is the most direct cause of 'effortless' appearing in findings because it plants the word before participants begin.",
        ],
        'solution': (
            "The word 'effortless' in task 1 is a leading prompt that primes participants to describe ease. "
            "It is the most direct cause of the finding, because participants are literally given the conclusion "
            "before they start. Wrong participants would hide adviser-specific problems but would not necessarily "
            "produce the word 'effortless'. Pre-defined groups may suppress emergent themes but do not insert "
            "evaluative language. The leading task is the highest-priority fix."
        ),
        'tests': [
            {'skill': 'des_avoiding_leading_questions', 'w': 0.5},
            {'skill': 'des_recruiting_and_sampling', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 4, 'length': 4, 'insight': 4, 'calculation': 2},
        'checked_by': 'anchor',
        'source': {
            'title': 'Writing Usability Tasks (NN/g)',
            'url': 'https://www.nngroup.com/articles/task-scenarios-usability-testing/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Leading task scenarios bias participants toward confirming the expected behaviour rather than revealing genuine usability problems.',
            'attribution': '',
        },
    },

    # 21 — medium (raw 9): wrong participant cohort (active subscribers for churn study)
    {
        'question_text': (
            "Briva's product team wants to learn why paying subscribers cancel after their second month. "
            "**Plan:** Goal: uncover the main reasons for second-month cancellation. "
            "**Participants:** 8 current Briva subscribers who have been active for 6+ months, recruited via an in-app banner. "
            "**Questions:** (1) 'Walk me through how you used Briva last week.' "
            "(2) 'What keeps you subscribed each month?' "
            "(3) 'What almost made you cancel in your first two months?' "
            "(4) 'How long have you used tools like Briva?' "
            "**Success measure:** ranked list of cancellation triggers backed by at least 3 participant mentions. "
            "\n\nWhich flaw most undermines this study's ability to answer its goal?"
        ),
        'options': [
            "Only interviewing retained 6-month subscribers introduces survivorship bias — users who actually cancelled are excluded from the sample.",
            "Using 4 questions is too short for a qualitative interview; at least 8 questions are needed.",
            "Recruiting via an in-app banner requires unmoderated testing rather than interviews.",
            "Requiring 3 mentions for a cancellation trigger sets an overly strict quantitative threshold.",
        ],
        'distractor_reasons': [
            '',
            "Four focused open-ended questions with follow-up probes can fill a productive interview; the missing churned cohort is the core validity flaw.",
            "In-app banners are a valid recruitment channel for current users, not the method issue; the problem is that churned users cannot see an in-app banner.",
            "Setting a synthesis threshold in advance is reasonable; the fatal flaw is sampling people who did not experience the outcome under study.",
        ],
        'solution': (
            "To understand why subscribers cancel in month two, researchers must sample people who actually cancelled "
            "(e.g., via exit outreach to recently churned accounts). Retained 6-month users are survivors whose "
            "experience differs systematically from those who left, and asking them what *almost* made them leave relies on "
            "speculative recall rather than actual cancellation decisions."
        ),
        'tests': [
            {'skill': 'des_recruiting_and_sampling', 'w': 0.6},
            {'skill': 'des_research_planning', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 3, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Recruiting Usability-Study Participants (NN/g)',
            'url': 'https://www.nngroup.com/articles/recruiting-usability-study-participants/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Participants should represent the actual target audience for the research question, including people who experienced the behaviour being studied.',
            'attribution': '',
        },
    },

    # -----------------------------------------------------------------------
    # SCREEN DESCRIPTION ITEMS
    # -----------------------------------------------------------------------

    # 22 — easy (raw 7): contrast below 4.5:1 (#777777 on #FFFFFF) — anchor+code
    {
        'question_text': (
            "A screen shows body text in `#777777` on a `#FFFFFF` background. "
            "The text is 16px, weight 400 (normal). "
            "WCAG 2.1 SC 1.4.3 requires a contrast ratio of at least 4.5:1 for normal-weight text under 24px (18pt). "
            "\n\nWhich change fixes the accessibility failure?"
        ),
        'options': [
            "Darken the foreground colour from `#777777` to `#595959` to achieve a ratio above 4.5:1.",
            "Increase the font size to 24px (18pt) bold — this qualifies as large text (3:1 threshold) and the current ratio passes.",
            "Add a text shadow to increase perceived contrast without changing the hex colour.",
            "Change the background to `#F5F5F5` — a slightly off-white background improves contrast.",
        ],
        'distractor_reasons': [
            '',
            "Increasing to 24px bold would meet the large-text threshold for a heading, but body copy is meant to stay at 16px; darkening the ink fixes the failure without breaking type hierarchy.",
            "CSS text-shadow is a visual effect; WCAG contrast is computed from the foreground and background hex values, not perceived shadow.",
            "Changing `#FFFFFF` to `#F5F5F5` reduces the background luminance, which makes contrast slightly worse, not better.",
        ],
        'solution': (
            "The contrast ratio of `#777777` on `#FFFFFF` is approximately 4.48:1, which falls just below the 4.5:1 "
            "WCAG AA threshold for normal text. Darkening the foreground to `#595959` gives a ratio of approximately 7.00:1, "
            "well above the threshold. Resizing body text to 24px bold breaks typography hierarchy, while "
            "shadow and off-white background do not improve the computed ratio."
        ),
        'tests': [{'skill': 'des_wcag_contrast_ratios', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 2, 'calculation': 2},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 22 — easy (raw 7): 14px spacing not on 8px grid — anchor+code
    {
        'question_text': (
            "A card component has the following spacing: "
            "inner padding-top: 14px, padding-right: 16px, padding-bottom: 14px, padding-left: 16px. "
            "The design system uses an 8px spacing grid. "
            "\n\nWhich change brings the component onto the 8px grid?"
        ),
        'options': [
            "Change padding-top and padding-bottom from 14px to 16px.",
            "Change padding-top and padding-bottom from 14px to 15px.",
            "Change all padding values to 12px for visual balance.",
            "Remove padding-top and padding-bottom entirely and use line-height instead.",
        ],
        'distractor_reasons': [
            '',
            "15px is not on an 8px grid (15 ÷ 8 = 1.875); choosing the nearest multiple of 8 (16px) is correct.",
            "12px is on the 8px grid (12 ÷ 8 = 1.5) but changes the design intent of the right/left padding too; the minimal fix is adjusting only the off-grid values.",
            "Using line-height for vertical spacing bypasses the spacing system and makes the component non-compliant.",
        ],
        'solution': (
            "14px ÷ 8 = 1.75 — not a whole number, so 14px is off the 8px grid. "
            "The nearest on-grid value is 16px (16 ÷ 8 = 2). "
            "16px is already used for horizontal padding, maintaining visual consistency. "
            "15px and 12px are either off-grid or change more values than necessary."
        ),
        'tests': [{'skill': 'des_8pt_spacing_system', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 2, 'calculation': 2},
        'checked_by': 'anchor+code',
        'source': {
            'title': '8-Point Grid System (spec.fm)',
            'url': 'https://spec.fm/specifics/8-pt-grid',
            'licence': 'spec.fm',
            'quote': False,
            'anchor': 'All spacing and sizing values should be multiples of 8 to maintain a consistent spatial rhythm.',
            'attribution': '',
        },
    },

    # 23 — easy (raw 5): heading same weight as body
    {
        'question_text': (
            "A screen in the Velari app displays: "
            "— Section heading: 'Your Projects', 20px, weight 400 (regular). "
            "— Body copy: 'You have 3 active projects. Click to view details.', 16px, weight 400 (regular). "
            "— CTA button: 'Open Project', 14px, weight 600 (semi-bold). "
            "\n\nWhich change most directly fixes the visual hierarchy problem?"
        ),
        'options': [
            "Increase the heading weight to 700 (bold) so it is visually distinct from the body copy.",
            "Decrease the body copy size from 16px to 14px to match the button.",
            "Move the CTA button above the heading to establish a stronger call-to-action hierarchy.",
            "Increase the heading colour contrast relative to the body text.",
        ],
        'distractor_reasons': [
            '',
            "Reducing body size to 14px matches the button, but the primary problem is heading weight matching body, not body-to-button relationship.",
            "Button placement is a layout concern; the core issue is the heading not standing out visually from body text.",
            "Colour contrast is a secondary lever; weight difference is the most direct fix for the stated hierarchy problem.",
        ],
        'solution': (
            "The heading and body text share the same weight (400), so there is no typographic signal that the heading "
            "is more important. Making the heading bold (weight 700) creates an immediate visual distinction. "
            "Size alone (20 vs 16px) is insufficient differentiation when weights are identical."
        ),
        'tests': [{'skill': 'des_visual_hierarchy_contrast', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Visual Hierarchy (NN/g)',
            'url': 'https://www.nngroup.com/articles/visual-hierarchy-ux-definition/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Weight is one of the strongest visual signals for hierarchy; headings and body text at the same weight produce no clear distinction.',
            'attribution': '',
        },
    },

    # 24 — easy (raw 5): heading smaller than body
    {
        'question_text': (
            "A settings screen in Nuvio shows: "
            "— Page heading: 'Account Settings', 13px, weight 700 (bold). "
            "— Section label: 'Notifications', 16px, weight 400. "
            "— Description text: 'Control how and when you receive alerts.', 14px, weight 400. "
            "— Toggle label: 'Email notifications', 14px, weight 400. "
            "\n\nWhich element breaks the typographic hierarchy most severely?"
        ),
        'options': [
            "The page heading ('Account Settings') at 13px is smaller than the section label (16px), inverting the expected size hierarchy.",
            "The section label and toggle label share the same size (16px vs 14px), which is an insufficient size step.",
            "Description text and toggle label are both 14px, making them visually indistinguishable.",
            "The bold weight on the smallest text (heading) creates a confusing contrast with the larger, unbolded section label.",
        ],
        'distractor_reasons': [
            '',
            "The size step between section label and toggle is a secondary concern; a 13px page heading below a 16px section label is the primary inversion.",
            "Same-size body elements is acceptable for peers; the heading being smaller than a subordinate element is the critical flaw.",
            "While the bold+small combination is unusual, the core problem is the size inversion, not the weight on small text.",
        ],
        'solution': (
            "In a type hierarchy, the page heading should be the largest text because it represents the highest-level label. "
            "A 13px bold page heading is smaller than a 16px section label below it, which inverts the hierarchy. "
            "Increasing the heading to at least 20px (and adjusting weights accordingly) is the primary fix."
        ),
        'tests': [{'skill': 'des_visual_hierarchy_contrast', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Typography in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/typography-terms-ux/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Page headings should be visually larger than subordinate section labels to reinforce document hierarchy.',
            'attribution': '',
        },
    },

    # 25 — easy (raw 6): no whitespace between sections
    {
        'question_text': (
            "A dashboard in Keptar shows three sections stacked vertically: "
            "— 'Overview' section (4 metric cards). "
            "— 'Recent Activity' section (a table). "
            "— 'Quick Actions' section (3 buttons). "
            "All sections are separated by 0px gap. Each section has a heading at 18px bold. "
            "Users are reporting that the page 'feels cluttered and hard to scan'. "
            "\n\nWhich change most directly addresses the user complaint?"
        ),
        'options': [
            "Add at least 32px of vertical spacing between each section to create visual separation.",
            "Reduce each section heading from 18px to 14px to tighten the layout.",
            "Add a horizontal divider line between sections instead of vertical spacing.",
            "Move Quick Actions to a sidebar so the page has fewer stacked sections.",
        ],
        'distractor_reasons': [
            '',
            "Reducing heading size makes the hierarchy weaker and the page denser, worsening clutter.",
            "Divider lines can help but are a weaker signal than generous whitespace and do not reduce density.",
            "Restructuring layout is a heavy intervention; adding whitespace directly addresses the stated complaint.",
        ],
        'solution': (
            "Zero gap between sections forces the eye to work hard to distinguish section boundaries. "
            "Adding generous whitespace (at least 32px, on the 8px grid) gives each section breathing room "
            "and immediately reduces the perceived density. This is the direct fix for 'cluttered and hard to scan'."
        ),
        'tests': [{'skill': 'des_layout_and_spacing_whitespace', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Whitespace in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/use-whitespace/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Whitespace between sections signals boundaries and reduces cognitive load, directly improving scannability.',
            'attribution': '',
        },
    },

    # 26 — easy (raw 6): label far from input (Gestalt proximity)
    {
        'question_text': (
            "A checkout form in Flova shows: "
            "— 'First name' label, then 48px gap, then a text input field. "
            "— 'Last name' label, then 48px gap, then a text input field. "
            "— 'Email address' label, then 48px gap, then a text input field. "
            "Users report they frequently type in the wrong field. "
            "\n\nWhich Gestalt principle explains the problem, and what is the fix?"
        ),
        'options': [
            "Proximity — labels are farther from their own input than from the input below; reducing label-to-input gap to 8px groups each label with its field.",
            "Similarity — labels and inputs look too alike; adding a border to inputs distinguishes them.",
            "Closure — users are mentally completing a pattern that associates labels with the wrong fields.",
            "Figure-ground — inputs do not stand out from the background; adding a background colour fixes the association.",
        ],
        'distractor_reasons': [
            '',
            "Similarity relates to visual appearance matching; the problem is spatial grouping, which is Proximity.",
            "Closure is about completing incomplete shapes; the grouping error here is caused by spatial distance, not shape completion.",
            "Figure-ground is about foreground/background distinction; the association error is about spatial proximity of label to field.",
        ],
        'solution': (
            "The Gestalt principle of Proximity states that elements close together are perceived as a group. "
            "When a label is 48px above its input but only ~16px above the next label, users group the label "
            "with the wrong field. Setting label-to-input gap to 8px and input-to-next-label gap to 24px+ "
            "makes each label-field pair a clear visual unit."
        ),
        'tests': [{'skill': 'des_gestalt_principles', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 3, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Gestalt Principles for UX Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/gestalt-proximity/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Elements placed close together are perceived as a group; a label must be closer to its own field than to the next label.',
            'attribution': '',
        },
    },

    # 27 — easy (raw 7): CTA top-left breaking F-pattern
    {
        'question_text': (
            "A product landing page in Zexo has: "
            "— Row 1: 'Get started free' CTA button (top-left corner). "
            "— Row 2: Hero headline 'Automate your analytics in minutes'. "
            "— Row 3: Three benefit bullets (left-aligned). "
            "— Row 4: Social proof logos. "
            "— Row 5: 'Get started free' repeated CTA button. "
            "Analytics show very few clicks on the top-left CTA but high clicks on the bottom CTA. "
            "\n\nWhich layout change would best align the page with how users scan content?"
        ),
        'options': [
            "Move the primary CTA to after the headline and benefit bullets, so users see the value proposition before the action.",
            "Make the top-left CTA larger (increase from 14px to 18px text) to draw more attention.",
            "Remove the bottom CTA to force users to see the top CTA first.",
            "Add an arrow graphic pointing to the top-left CTA to direct attention.",
        ],
        'distractor_reasons': [
            '',
            "Increasing CTA size may help visibility but does not address the structural reason users scroll past it — they need context before acting.",
            "Removing the bottom CTA would likely reduce total conversions; the placement of CTAs after context is the right fix.",
            "Arrows and decorative elements are visual patches; reordering content to match reading patterns is the structural fix.",
        ],
        'solution': (
            "F-pattern research shows users scan horizontally at the top, then further down before scrolling. "
            "Placing a CTA before any value proposition means users are asked to act without motivation. "
            "Moving the CTA below the headline and benefits gives users context first, matching their natural "
            "scan pattern and explaining the low top-CTA click rate."
        ),
        'tests': [{'skill': 'des_f_and_z_reading_patterns', 'w': 1.0}],
        'difficulty_parts': {'concepts': 1, 'length': 3, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'F-Shaped Pattern For Reading Web Content (original study)',
            'url': 'https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content-discovered/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Users scan the page in an F-shaped pattern — two horizontal stripes followed by a vertical stripe',
            'attribution': '',
        },
    },

    # 28 — medium (raw 10): large text contrast 3:1 threshold — anchor+code
    {
        'question_text': (
            "A section heading on a Truve report page shows: "
            "text '#777777' on background '#FFFFFF', 24px, weight 700 (bold). "
            "WCAG 2.1 SC 1.4.3 defines large text as at least 24px (18pt) regular or ~18.67px (14pt) bold; large text requires a contrast ratio of at least 3:1. "
            "The computed contrast ratio for #777777 on #FFFFFF is approximately 4.48:1. "
            "\n\nWhich statement is correct?"
        ),
        'options': [
            "The heading passes WCAG AA for large text (ratio 4.48:1 ≥ 3:1 required), so no colour change is needed.",
            "The heading fails WCAG AA — large text requires a 4.5:1 ratio just like normal text.",
            "The heading fails because 24px bold is not classified as large text under WCAG.",
            "The heading passes only if anti-aliasing is disabled in the browser.",
        ],
        'distractor_reasons': [
            '',
            "Large text has a lower threshold (3:1) than normal text (4.5:1); the heading at 4.48:1 exceeds 3:1 and passes.",
            "24px bold exceeds both the 24px (18pt) regular and ~18.67px (14pt) bold thresholds for large text; the classification is correct.",
            "WCAG contrast ratios are computed from hex values, not affected by browser rendering or anti-aliasing.",
        ],
        'solution': (
            "WCAG 2.1 SC 1.4.3 specifies 3:1 for large text (≥24px regular or ≥18.67px bold). "
            "24px bold qualifies as large text. The contrast ratio of #777777 on #FFFFFF is approximately 4.48:1, "
            "which exceeds the 3:1 threshold. The heading passes AA for large text. "
            "The normal-text threshold of 4.5:1 does not apply here."
        ),
        'tests': [
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.6},
            {'skill': 'des_visual_hierarchy_contrast', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 2, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 29 — medium (raw 9): two spacings off-grid — anchor+code
    {
        'question_text': (
            "A modal dialog in Mindo has the following spacing values: "
            "— Padding between dialog edge and content: 20px on all sides. "
            "— Gap between form fields: 12px. "
            "— Gap between the last field and the action buttons: 20px. "
            "— Button height: 40px. "
            "The design system uses an 8px grid. "
            "\n\nWhich set of values breaks the 8px grid?"
        ),
        'options': [
            "Both the 20px values and the 12px field gap — neither 20 nor 12 is a multiple of 8 (20 ÷ 8 = 2.5, 12 ÷ 8 = 1.5); only the 40px button height is on-grid.",
            "Only the 12px gap — 12 ÷ 8 = 1.5 is off-grid, whereas 20px is on-grid.",
            "All four values — none of them are multiples of 8.",
            "Only the 20px dialog padding — the form field gap (12px) is acceptable as a half-step.",
        ],
        'distractor_reasons': [
            '',
            "12px is off-grid (12 ÷ 8 = 1.5), and so is 20px (20 ÷ 8 = 2.5); both need fixing.",
            "40px (40 ÷ 8 = 5) is on-grid; only the 20px and 12px values break the 8px grid.",
            "There is no 'half-step' exception in a strict 8px grid; 12px is off-grid just like 20px.",
        ],
        'solution': (
            "8px grid check: 20 ÷ 8 = 2.5 (off-grid), 12 ÷ 8 = 1.5 (off-grid), 40 ÷ 8 = 5 (on-grid). "
            "Both 20px values and the 12px gap violate the grid. "
            "Fix: 20px → 24px (3×8), 12px → 16px (2×8) or 8px (1×8)."
        ),
        'tests': [
            {'skill': 'des_8pt_spacing_system', 'w': 1.0},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 2, 'calculation': 2},
        'checked_by': 'anchor+code',
        'source': {
            'title': '8-Point Grid System (spec.fm)',
            'url': 'https://spec.fm/specifics/8-pt-grid',
            'licence': 'spec.fm',
            'quote': False,
            'anchor': 'All spacing and sizing values should be multiples of 8 to maintain a consistent spatial rhythm.',
            'attribution': '',
        },
    },

    # 30 — medium (raw 9): type scale ratio < 1.2 — anchor+code
    {
        'question_text': (
            "A screen in Polra uses three heading levels: "
            "— H1: 20px. — H2: 18px. — H3: 16px. "
            "The design team wants a type scale with a consistent ratio between adjacent levels. "
            "\n\nCompute the ratio between adjacent levels. Does the scale meet the minimum 1.2 ratio recommended for clear typographic hierarchy?"
        ),
        'options': [
            "H1/H2 = 20/18 ≈ 1.11 and H2/H3 = 18/16 = 1.125 — both ratios are below 1.2, so the scale is too compressed for clear hierarchy.",
            "H1/H2 = 20/18 ≈ 1.11 passes because the absolute size difference (2px) is sufficient.",
            "H1/H2 = 1.11 fails but H2/H3 = 1.125 passes the 1.2 threshold.",
            "The scale is fine — a ratio of 1.1 is standard for compact UI type scales.",
        ],
        'distractor_reasons': [
            '',
            "Absolute pixel difference is not the standard; ratio is used to assess consistent hierarchical contrast, and 1.11 fails 1.2.",
            "1.125 < 1.2; both ratios fail the threshold.",
            "A 1.1 ratio may be used in very dense UIs but does not meet the standard 1.2 minimum recommended for clear hierarchy.",
        ],
        'solution': (
            "H1/H2 = 20/18 ≈ 1.111. H2/H3 = 18/16 = 1.125. "
            "Both are below the minimum 1.2 ratio recommended for clear typographic hierarchy. "
            "Using a scale such as 24/20/16 (ratios 1.2 and 1.25) or the Major Third (1.25) would create "
            "perceptible steps between heading levels."
        ),
        'tests': [
            {'skill': 'des_type_scale', 'w': 0.6},
            {'skill': 'des_hierarchy_with_type', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 2, 'calculation': 2},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'Typography in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/typography-terms-ux/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'A type scale ratio of at least 1.2 between adjacent levels creates perceptible visual hierarchy between heading levels.',
            'attribution': '',
        },
    },

    # 31 — medium (raw 8): error state uses green (wrong semantic colour)
    {
        'question_text': (
            "A form in Sentu shows validation errors with green text (#2E7D32) and a green border on the input. "
            "The design team chose green because it is the brand accent colour. "
            "The error message text reads: 'Invalid email address.' "
            "\n\nWhich problem does this design introduce?"
        ),
        'options': [
            "Green is a semantic colour associated with success; using it for error states breaks the semantic convention and will confuse users.",
            "Green text on a white background may fail WCAG contrast ratios for small text.",
            "The brand accent colour should only be used for primary actions, not validation states.",
            "Error messages should always appear below the input, not beside it.",
        ],
        'distractor_reasons': [
            '',
            "Contrast is a secondary concern here; the semantic meaning of green (success/confirmation) directly conflicts with the error state.",
            "Brand usage guidelines vary; the more universal problem is semantic colour convention being violated.",
            "Error placement is a secondary UX consideration; the semantic colour conflict is the primary issue.",
        ],
        'solution': (
            "Red is universally associated with error states in digital interfaces, and green signals success or confirmation. "
            "Using green for 'Invalid email address' creates cognitive dissonance: users expect green to mean 'correct'. "
            "This is a semantic colour violation. The fix is to use red (#B00020 or similar) with an error icon, "
            "decoupling the error state from the brand accent."
        ),
        'tests': [
            {'skill': 'des_semantic_colours', 'w': 0.5},
            {'skill': 'des_colour_theory', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Colour in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/color-enhance-design/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Using colour that conflicts with established semantic conventions (red for error, green for success) increases error rate and user confusion.',
            'attribution': '',
        },
    },

    # 32 — medium (raw 11): amber #FFBF00 on #FFFFFF — anchor+code
    {
        'question_text': (
            "A warning badge in Cadex shows text '#FFBF00' on background '#FFFFFF'. "
            "The badge uses colour only (no icon) to signal a warning. "
            "Normal body text, 14px, weight 400. "
            "\n\nWhich two problems does this design have?"
        ),
        'options': [
            "The contrast ratio of #FFBF00 on #FFFFFF is below 4.5:1, failing WCAG AA; and using colour alone (without an icon) fails WCAG 1.4.1 (Use of Colour).",
            "The amber colour fails only for colour-blind users; sighted users can perceive the warning adequately.",
            "The badge fails WCAG only because 14px is below the 18px large-text threshold; increasing size would fix it.",
            "Amber on white passes WCAG AA — amber is a bright, saturated colour with high perceived contrast.",
        ],
        'distractor_reasons': [
            '',
            "The contrast ratio failure affects all users, not only colour-blind users; and colour-only signalling is an independent WCAG failure.",
            "WCAG AA contrast failure is independent of large-text classification; both contrast and colour-only are issues.",
            "High saturation does not equal high luminance contrast; the WCAG algorithm uses relative luminance, not perceived saturation.",
        ],
        'solution': (
            "The relative luminance of #FFBF00 is high (bright yellow), making it very close in luminance to #FFFFFF. "
            "The computed contrast ratio is approximately 1.65:1, far below 4.5:1. "
            "Additionally, WCAG 1.4.1 (Use of Colour) requires that colour is not the only visual means of conveying information. "
            "An icon (e.g., ⚠) must accompany the colour to convey the warning to users who cannot distinguish colours."
        ),
        'tests': [
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.5},
            {'skill': 'des_semantic_colours', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 3, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 33 — medium (raw 8): line length >75 chars, single-spaced
    {
        'question_text': (
            "An article page in Velari renders body text in a single full-width column across a 1200px viewport. "
            "At 16px with the current font, each line contains approximately 100 characters. "
            "Line height is set to 1.0 (no leading). "
            "Users report the text is 'tiring to read and hard to find the next line'. "
            "\n\nWhich two changes most directly address the readability complaint?"
        ),
        'options': [
            "Constrain the column to 60–75 characters per line (roughly 600–700px) and increase line height to 1.5.",
            "Increase the font size to 20px and add letter-spacing to spread characters further apart.",
            "Break the article into two side-by-side columns so each column is narrower.",
            "Add a fixed margin of 24px on each side and reduce font size to 14px.",
        ],
        'distractor_reasons': [
            '',
            "Larger font size widens characters and may worsen line length; letter-spacing does not replace line height for vertical readability.",
            "Two-column layout can help line length but introduces reading order complexity and does not fix the missing line height.",
            "24px margins on a 1200px viewport barely affect line length; reducing font size worsens readability.",
        ],
        'solution': (
            "Optimal line length for body text is 60–75 characters. At 100 characters, the eye must travel too far "
            "horizontally and struggles to track back to the start of the next line. "
            "Line height of 1.0 provides no leading, making adjacent lines hard to distinguish. "
            "Constraining column width and setting line-height to 1.4–1.6 are the two most direct fixes."
        ),
        'tests': [
            {'skill': 'des_line_height_and_line_length', 'w': 0.6},
            {'skill': 'des_layout_and_spacing_whitespace', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Readability: Optimal Line Length (Baymard Institute / NN/g)',
            'url': 'https://www.nngroup.com/articles/visual-design-checklists/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Optimal line length for body text is 50–75 characters; line height of at least 1.4 helps the eye track from line to line.',
            'attribution': '',
        },
    },

    # 34 — medium (raw 10): misalignment + 20px margin off-grid — anchor+code
    {
        'question_text': (
            "A product card in Mindo has the following layout values: "
            "— Left margin of the card relative to the page grid: 20px. "
            "— Product image left edge: aligns to 20px. "
            "— Product title left edge: aligns to 28px (8px inset from image). "
            "— Price label left edge: aligns to 20px. "
            "— CTA button left edge: aligns to 28px. "
            "The design system uses an 8px grid with a 24px page margin. "
            "\n\nWhich set of issues does this component have?"
        ),
        'options': [
            "The 20px left margin is off-grid (should be 24px), and the title and button are misaligned with the image and price.",
            "Only the title misalignment is an issue; 20px margins are acceptable as a design decision.",
            "The 28px inset is off-grid (28 ÷ 8 = 3.5), and the price should match the title alignment.",
            "All left edges are on the 8px grid; the only issue is inconsistent visual weight.",
        ],
        'distractor_reasons': [
            '',
            "20px margins are off-grid (20 ÷ 8 = 2.5); both the margin and the resulting misalignment are issues.",
            "28px ÷ 8 = 3.5 — yes, 28px is off-grid too, but the question identifies the 20px margin and misalignment as the primary issues.",
            "20px ÷ 8 = 2.5 (off-grid); the left edges are not all on the grid.",
        ],
        'solution': (
            "20 ÷ 8 = 2.5 — the left margin is off the 8px grid. The design system specifies 24px (3×8). "
            "With the margin corrected, the image and price both sit at 24px. "
            "The title and button at 28px are also off-grid (28 ÷ 8 = 3.5); they should be at 32px (4×8) for an 8px inset. "
            "The misalignment (image at 20px, title at 28px, price at 20px, button at 28px) compounds the grid violation."
        ),
        'tests': [
            {'skill': 'des_layout_and_spacing_alignment', 'w': 0.5},
            {'skill': 'des_8pt_spacing_system', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 4, 'insight': 2, 'calculation': 2},
        'checked_by': 'anchor+code',
        'source': {
            'title': '8-Point Grid System (spec.fm)',
            'url': 'https://spec.fm/specifics/8-pt-grid',
            'licence': 'spec.fm',
            'quote': False,
            'anchor': 'All spacing and sizing values should be multiples of 8 to maintain a consistent spatial rhythm.',
            'attribution': '',
        },
    },

    # 35 — medium (raw 9): two groups not distinguished by proximity
    {
        'question_text': (
            "A settings panel in Nuvio displays 6 toggles arranged in a vertical list with 16px gaps between all items: "
            "— Email digest, Push notifications, SMS alerts (notification settings). "
            "— Public profile, Searchable by email, Show activity (privacy settings). "
            "There are no headings or dividers. All gaps are identical. "
            "Users report that they cannot tell which settings belong to which category. "
            "\n\nWhich Gestalt principle explains the problem, and what is the minimum change that fixes it?"
        ),
        'options': [
            "Proximity — equal gaps between items signal equal grouping; adding 32px between the two groups and 8px within each group creates perceptible clusters.",
            "Similarity — the toggles look identical; adding different colours to each group would signal the distinction.",
            "Common region — there are no bounding boxes; wrapping each group in a card fixes the grouping.",
            "Continuity — the vertical list reads as a single stream; adding a horizontal divider interrupts continuity.",
        ],
        'distractor_reasons': [
            '',
            "Colour-coding groups is a heavier intervention and introduces colour-dependency; proximity change is the minimal fix.",
            "Cards are a valid but heavier solution; changing spacing ratios is the minimal application of the proximity principle.",
            "A divider is one implementation, but Continuity is about aligned elements leading the eye; Proximity is the operative principle.",
        ],
        'solution': (
            "The Gestalt principle of Proximity means equally-spaced items are perceived as one group. "
            "With 16px between all 6 items, users have no spatial cue to distinguish the two categories. "
            "Setting within-group gaps to 8px and between-group gaps to 32px or more makes the clusters visually obvious, "
            "implementing Proximity with a minimum structural change."
        ),
        'tests': [
            {'skill': 'des_gestalt_principles', 'w': 0.6},
            {'skill': 'des_layout_and_spacing_whitespace', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 4, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Gestalt Principles for UX Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/gestalt-proximity/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Elements placed close together are perceived as a group; a label must be closer to its own field than to the next label.',
            'attribution': '',
        },
    },

    # 36 — medium (raw 10): icon 12px and bold label same visual weight
    {
        'question_text': (
            "A navigation bar in Keptar has 5 items, each with: "
            "— An icon: 12px × 12px. "
            "— A label: 14px, weight 700 (bold). "
            "Users say the navigation 'looks cluttered and the icons are hard to see'. "
            "\n\nWhich change most directly addresses the visual weight imbalance?"
        ),
        'options': [
            "Increase icon size to 24px so icons carry comparable visual weight to the bold 14px labels.",
            "Reduce label weight from 700 to 400 — this makes labels lighter but does not address icon size.",
            "Remove the labels entirely and rely on icons alone for navigation.",
            "Increase label size from 14px to 18px to match the visual mass of the icons.",
        ],
        'distractor_reasons': [
            '',
            "Reducing label weight is a secondary fix; the icons at 12px are too small to register as navigation anchors alongside 14px bold labels.",
            "Icon-only navigation reduces discoverability for new users; a balanced icon+label approach is preferred.",
            "Increasing label size widens the weight gap further; icons need to grow, not labels.",
        ],
        'solution': (
            "At 12px × 12px, icons are smaller than a single character of the 14px bold label — they carry almost no visual weight. "
            "In icon-and-label nav bars, icons should be 20–24px so they anchor each item visually alongside the label. "
            "Bold label weight is acceptable for navigation items; the icon size is the primary imbalance."
        ),
        'tests': [
            {'skill': 'des_visual_hierarchy_contrast', 'w': 1.0},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 4, 'insight': 3, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Icon Usability (NN/g)',
            'url': 'https://www.nngroup.com/articles/icon-usability/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Icons should carry sufficient visual weight to be recognised alongside text labels; tiny icons next to large labels create visual imbalance.',
            'attribution': '',
        },
    },

    # 37 — medium (raw 10): F-pattern + hierarchy wrong placement
    {
        'question_text': (
            "A SaaS pricing page in Flova has this layout from top to bottom: "
            "— Row 1: Fine-print legal disclaimer (8px, grey). "
            "— Row 2: Three pricing tier cards side by side. "
            "— Row 3: 'Compare all features' link. "
            "— Row 4: Page heading 'Choose your plan' (32px, bold). "
            "— Row 5: 'Start free trial' CTA button (prominent, full-width). "
            "\n\nWhich two layout problems most violate expected reading and hierarchy patterns?"
        ),
        'options': [
            "The page heading (Row 4) appears after the tier cards, and the fine-print (Row 1) is placed where the heading should be — both violate F-pattern scan order and typographic hierarchy.",
            "The 'Compare all features' link (Row 3) should be above the tier cards, not below them.",
            "The CTA button (Row 5) is too far down the page; it should be Row 2 for maximum visibility.",
            "The fine-print size (8px) fails WCAG minimum font size requirements.",
        ],
        'distractor_reasons': [
            '',
            "The link placement is a secondary concern; heading and fine-print position are more fundamental violations.",
            "Moving the CTA above the value proposition repeats the leading-action anti-pattern; the heading and fine-print positions are the primary problems.",
            "WCAG does not mandate a minimum font size; hierarchy and scan-order violations are the operative issues.",
        ],
        'solution': (
            "F-pattern scanning begins at the top-left. The first item in the scan path should be the highest-level "
            "content — the page heading ('Choose your plan'). Instead, users first encounter 8px fine print, then product cards, "
            "before reaching the heading in Row 4. This inverts hierarchy and wastes prime scan real estate. "
            "Correct order: Heading → tier cards → CTA → fine print."
        ),
        'tests': [
            {'skill': 'des_f_and_z_reading_patterns', 'w': 0.5},
            {'skill': 'des_hierarchy_with_type', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 4, 'insight': 3, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'F-Shaped Pattern For Reading Web Content (original study)',
            'url': 'https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content-discovered/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Users scan the page in an F-shaped pattern — two horizontal stripes followed by a vertical stripe',
            'attribution': '',
        },
    },

    # 38 — hard (raw 12): exact contrast ratio #777777 on #FFFFFF = 4.48:1 fails 4.5:1 — anchor+code
    {
        'question_text': (
            "A help article in Zexo renders body text in `#777777` on `#FFFFFF`. "
            "Text is 16px, weight 400. The WCAG 2.1 AA threshold for normal text is 4.5:1. "
            "The computed contrast ratio for #777777 on #FFFFFF is approximately 4.48:1. "
            "\n\nWhich single change is the minimum needed to pass WCAG 2.1 AA?"
        ),
        'options': [
            "Darken the foreground from #777777 to #767676 or darker — #767676 on #FFFFFF yields approximately 4.54:1.",
            "Increase the font size from 16px to 24px (18pt) — this reclassifies it as large text with a 3:1 threshold.",
            "Change the background from #FFFFFF to #FAFAFA to improve relative contrast.",
            "Add `font-weight: 700` — bold weight at 16px qualifies as large text under WCAG.",
        ],
        'distractor_reasons': [
            '',
            "24px regular text does qualify as large text (threshold 3:1) but the question asks for the minimum change; darkening the colour by one hex step is simpler and preserves body type size.",
            "Changing to #FAFAFA slightly reduces background luminance, making contrast worse, not better.",
            "WCAG large text requires at least 24px (18pt) regular or ~18.67px (14pt) bold; 16px bold does not meet either threshold.",
        ],
        'solution': (
            "#777777 on #FFFFFF: ratio ≈ 4.48:1, failing the 4.5:1 AA threshold by 0.02. "
            "Darkening to #767676 gives a ratio of approximately 4.54:1 — the minimal hex step that crosses 4.5:1. "
            "Increasing size to 24px would qualify as large text (3:1 threshold) but breaks body layout. "
            "16px bold is below 18.67px (14pt) so it does not qualify as large text. #FAFAFA background worsens contrast."
        ),
        'tests': [
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.6},
            {'skill': 'des_semantic_colours', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 4, 'insight': 3, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 39 — hard (raw 13): type scale 22/16 passes but colour contrast fails
    {
        'question_text': (
            "A dashboard in Truve shows: "
            "— H1 heading: 22px, weight 400, colour `#777777` on `#FFFFFF`. "
            "— H2 heading: 16px, weight 400, colour `#777777` on `#FFFFFF`. "
            "The designer notes two concerns: (1) The H1/H2 ratio is 22/16 = 1.375 — 'is the scale step large enough?' "
            "(2) The heading colour `#777777` on `#FFFFFF` has a contrast ratio of approximately 4.48:1. "
            "\n\nWhich concern is the more critical accessibility failure, and why?"
        ),
        'options': [
            "The colour contrast (4.48:1) is the critical failure — both headings are normal-weight text under 24px (18pt), so 4.5:1 applies; the scale ratio of 1.375 exceeds 1.2 and passes.",
            "The scale ratio (1.375) is the more critical failure — a ratio under 1.5 is insufficient for accessible heading hierarchy.",
            "Both are equally critical failures: 1.375 is below 1.5 and 4.48:1 is below 4.5:1.",
            "Neither is a failure: 1.375 ≥ 1.2 and 4.48:1 is close enough to 4.5:1 to be acceptable.",
        ],
        'distractor_reasons': [
            '',
            "There is no WCAG requirement for a 1.5 minimum scale ratio; 1.375 ≥ 1.2 passes. Contrast is the codified failure.",
            "Scale ratio 1.375 ≥ 1.2 is not a failure; contrast 4.48 < 4.5 is a codified WCAG failure.",
            "4.48:1 is below 4.5:1 — it is a WCAG failure, not 'close enough'. Scale passes; contrast fails.",
        ],
        'solution': (
            "H1/H2 = 22/16 = 1.375, which exceeds the recommended 1.2 minimum. No failure here. "
            "Both headings are weight 400 and smaller than 24px (18pt), so neither qualifies as WCAG large text; "
            "both require 4.5:1 contrast. #777777 on #FFFFFF ≈ 4.48:1, which falls below 4.5:1 and fails WCAG AA. "
            "The colour contrast is the critical accessibility failure."
        ),
        'tests': [
            {'skill': 'des_type_scale', 'w': 0.4},
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.6},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 3, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 40 — hard (raw 13): 3 issues — off-grid spacing, off-grid margin, same-weight heading/body — anchor+code
    {
        'question_text': (
            "A settings card in Mindo has these properties: "
            "— Card left margin from page edge: 20px. "
            "— Section heading: 'Preferences', 16px, weight 400. "
            "— Body text: 'Manage your account preferences below.', 16px, weight 400. "
            "— Gap between heading and body: 14px. "
            "— Gap between body and first setting: 24px. "
            "The 8px grid requires all spacing to be multiples of 8. "
            "\n\nThis card has three issues. Which fix addresses the most critical issue first?"
        ),
        'options': [
            "Change the heading weight to 700 so it is visually distinct from the body text — heading and body at identical weight and size is the most direct hierarchy failure.",
            "Fix the 20px margin to 24px — the off-grid margin is the most critical issue because it misaligns the entire card.",
            "Fix the 14px gap to 16px — the off-grid gap is the most critical because it affects spacing rhythm most directly.",
            "Increase the heading size from 16px to 20px before changing anything else.",
        ],
        'distractor_reasons': [
            '',
            "Off-grid spacing matters, but heading and body text that are visually identical create a navigation failure — users cannot distinguish structure from content.",
            "The 14px gap is also off-grid, but the identical heading/body weight produces no visual hierarchy, which is the most critical user-facing issue.",
            "Size change is a valid second step but does not address the weight mismatch that is the most direct hierarchy failure.",
        ],
        'solution': (
            "Three issues: (1) 20px margin off-grid (20÷8=2.5); (2) 14px gap off-grid (14÷8=1.75); "
            "(3) heading and body identical at 16px weight 400. "
            "Issue 3 is the most critical because a user scanning the card cannot identify where the heading ends and body begins. "
            "Fix heading weight to 700 first. Then fix spacing: 20px→24px, 14px→16px. "
            "24px gap to first setting is on-grid (24÷8=3)."
        ),
        'tests': [
            {'skill': 'des_8pt_spacing_system', 'w': 0.4},
            {'skill': 'des_visual_hierarchy_contrast', 'w': 0.4},
            {'skill': 'des_hierarchy_with_type', 'w': 0.2},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 3, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': '8-Point Grid System (spec.fm)',
            'url': 'https://spec.fm/specifics/8-pt-grid',
            'licence': 'spec.fm',
            'quote': False,
            'anchor': 'All spacing and sizing values should be multiples of 8 to maintain a consistent spatial rhythm.',
            'attribution': '',
        },
    },

    # 41 — hard (raw 13): computed ratio fails AA body, ask which fix is smallest change
    {
        'question_text': (
            "A body paragraph in Velari uses `#8A8A8A` on `#FFFFFF`, 15px weight 400. "
            "WCAG AA requires 4.5:1 for this text. "
            "The designer has three proposed fixes: "
            "(A) Darken foreground to `#777777` — this yields approximately 4.48:1. "
            "(B) Darken foreground to `#737373` — this yields approximately 4.74:1. "
            "(C) Change background from `#FFFFFF` to `#F0F0F0`. "
            "\n\nWhich fix correctly passes WCAG AA with the smallest colour change?"
        ),
        'options': [
            "Fix B — #737373 on #FFFFFF achieves approximately 4.74:1, which passes 4.5:1. Fix A (#777777) achieves only 4.48:1 and still fails.",
            "Fix A — #777777 is very close to 4.5:1 and can be considered to pass within tolerance.",
            "Fix C — changing the background to #F0F0F0 increases contrast by reducing background luminance.",
            "Both Fix A and Fix B pass WCAG AA — the 0.02 difference between 4.48 and 4.5 is within measurement error.",
        ],
        'distractor_reasons': [
            '',
            "WCAG thresholds are exact; 4.48:1 fails 4.5:1 regardless of proximity. Fix A does not pass.",
            "Changing #FFFFFF to #F0F0F0 darkens a light background toward the grey foreground, reducing the luminance gap and lowering contrast to about 3.03:1.",
            "WCAG thresholds are not subject to measurement tolerance; 4.48 fails and 4.74 passes.",
        ],
        'solution': (
            "Starting colour #8A8A8A on #FFFFFF yields ≈3.45:1, failing WCAG AA. "
            "Fix A (#777777) gives ≈4.48:1 — still below 4.5:1 — FAIL. "
            "Fix B (#737373) gives ≈4.74:1 — above 4.5:1 — PASS. "
            "Fix C (#F0F0F0 background): darkening the white background brings it closer to #8A8A8A, lowering contrast to ≈3.03:1. "
            "Fix B is the passing option."
        ),
        'tests': [
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.6},
            {'skill': 'des_colour_theory', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 3, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 42 — hard (raw 13): Gestalt + 8px grid + whitespace
    {
        'question_text': (
            "An onboarding checklist in Polra shows 8 steps in a single vertical list: "
            "— Steps 1–4: 'Account setup' tasks. "
            "— Steps 5–8: 'Workspace configuration' tasks. "
            "All gaps between items: 20px. No headings, no dividers. "
            "Card padding-left: 20px, padding-right: 20px, padding-top: 12px, padding-bottom: 12px. "
            "Users say the checklist 'looks like one long undifferentiated list'. "
            "\n\nThis component has three issues. Which combination of fixes is most correct?"
        ),
        'options': [
            "Add section headings + set within-group gap to 8px and between-group gap to 32px + fix padding to 24px/16px (all on-grid).",
            "Add a horizontal divider between step 4 and step 5; keep all current spacing unchanged.",
            "Change the 20px gaps to 24px to put spacing on the grid; this alone resolves the grouping problem.",
            "Reduce all gaps from 20px to 16px so the list is tighter and easier to scan.",
        ],
        'distractor_reasons': [
            '',
            "A divider alone does not add section context (headings) and leaves off-grid padding unfixed.",
            "Fixing the gaps to 24px addresses the grid violation but not the equal-gap grouping problem or the missing labels.",
            "Reducing gaps worsens the grouping signal (tighter uniform spacing makes groups even harder to distinguish).",
        ],
        'solution': (
            "Three issues: (1) Proximity — equal 20px gaps between all items make two logical groups look like one list. "
            "Fix: within-group 8px, between-group 32px. "
            "(2) Missing group labels — users need headings to understand structure. "
            "(3) Off-grid spacing — 20px and 12px are off-grid (20÷8=2.5, 12÷8=1.5). "
            "Fix: 24px horizontal padding, 16px vertical padding."
        ),
        'tests': [
            {'skill': 'des_gestalt_principles', 'w': 0.4},
            {'skill': 'des_8pt_spacing_system', 'w': 0.3},
            {'skill': 'des_layout_and_spacing_whitespace', 'w': 0.3},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 4, 'calculation': 2},
        'checked_by': 'anchor',
        'source': {
            'title': 'Gestalt Principles for UX Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/gestalt-proximity/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Elements placed close together are perceived as a group; a label must be closer to its own field than to the next label.',
            'attribution': '',
        },
    },

    # 43 — hard (raw 14): large headings contrast passes + scale ratio < 1.2
    {
        'question_text': (
            "A blog in Sentu has three heading levels with these properties: "
            "— H1: 28px, weight 400, colour `#8A8A8A` on `#FFFFFF`. "
            "— H2: 26px, weight 400, colour `#8A8A8A` on `#FFFFFF`. "
            "— H3: 24px, weight 400, colour `#8A8A8A` on `#FFFFFF`. "
            "Computed contrast ratio for #8A8A8A on #FFFFFF is approximately 3.45:1. "
            "WCAG AA for large text (≥24px / 18pt regular) requires 3:1. "
            "\n\nWhich statement correctly identifies the accessibility status?"
        ),
        'options': [
            "All three headings are ≥24px regular (large text) so the 3:1 threshold applies; 3.45:1 ≥ 3:1 — all pass on contrast. The scale ratios H1/H2=28/26≈1.08 and H2/H3=26/24≈1.08 are below 1.2 — hierarchy is too compressed, but this is not a WCAG failure.",
            "H1 fails contrast because 3.45:1 < 4.5:1 for 28px weight 400.",
            "The scale ratios fail WCAG SC 1.4.6 (Enhanced Contrast) so the headings must be redesigned.",
            "H2 and H3 fail because their size steps are under 1.2 — WCAG requires distinct heading levels.",
        ],
        'distractor_reasons': [
            '',
            "28px regular qualifies as large text (≥24px / 18pt); the threshold is 3:1, not 4.5:1. 3.45:1 ≥ 3:1 so it passes.",
            "WCAG SC 1.4.6 (AAA) requires a higher contrast ratio for text, not type scale ratios; scale ratio is a design best practice, not a WCAG checkpoint.",
            "WCAG does not mandate type scale ratios between heading levels; that is a design best-practice rule, not a conformance requirement.",
        ],
        'solution': (
            "All headings (H1=28px, H2=26px, H3=24px) are ≥24px (18pt) regular — they qualify as large text. "
            "WCAG AA large text threshold is 3:1. With 3.45:1 ≥ 3:1, all pass on contrast. "
            "Scale ratios: 28/26 ≈ 1.08, 26/24 ≈ 1.08 — both below the recommended 1.2. "
            "This is a design quality issue (compressed hierarchy) but not a WCAG conformance failure."
        ),
        'tests': [
            {'skill': 'des_hierarchy_with_type', 'w': 0.3},
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.4},
            {'skill': 'des_type_scale', 'w': 0.3},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 4, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 44 — hard (raw 13): visual hierarchy contrast + semantic + colour theory
    {
        'question_text': (
            "A status indicator bar in Cadex shows: "
            "— 'Success' label: green `#2E7D32` on white. "
            "— 'Warning' label: amber `#FFBF00` on white. "
            "— 'Error' label: purple `#9C27B0` on white. "
            "All labels are 14px, weight 400. No icons are shown. "
            "\n\nWhich combination of issues does this design have?"
        ),
        'options': [
            "Semantic violation (error should be red, not purple) + colour-only encoding (no icons) + amber contrast failure (#FFBF00 on white is well below 4.5:1).",
            "Only the colour-only encoding is a WCAG failure; semantic colours are a convention, not a requirement.",
            "Purple for error is acceptable because it is distinct from green and amber; the main issue is amber contrast only.",
            "All three colours pass WCAG contrast — green and purple are both dark enough, and amber is acceptable for 14px bold.",
        ],
        'distractor_reasons': [
            '',
            "Colour-only encoding is a WCAG 1.4.1 failure; semantic violation compounds usability risk; amber contrast is also a WCAG 1.4.3 failure — all three coexist.",
            "Purple being distinct from green does not resolve the semantic expectation mismatch; and amber contrast still fails.",
            "Amber #FFBF00 on white has a contrast ratio of about 1.65:1, far below 4.5:1 regardless of weight; this is a failure.",
        ],
        'solution': (
            "Three issues: (1) Purple for error violates the universal semantic convention (red = error); "
            "users will misinterpret status at a glance. "
            "(2) Colour alone encodes status — WCAG 1.4.1 requires a non-colour indicator (icon or text). "
            "(3) #FFBF00 on white has very low luminance contrast (approximately 1.65:1) — well below 4.5:1, "
            "whereas #2E7D32 (≈5.13:1) and #9C27B0 (≈6.31:1) pass."
        ),
        'tests': [
            {'skill': 'des_visual_hierarchy_contrast', 'w': 0.3},
            {'skill': 'des_semantic_colours', 'w': 0.4},
            {'skill': 'des_colour_theory', 'w': 0.3},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 4, 'calculation': 2},
        'checked_by': 'anchor',
        'source': {
            'title': 'Colour in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/color-enhance-design/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Using colour that conflicts with established semantic conventions (red for error, green for success) increases error rate and user confusion.',
            'attribution': '',
        },
    },

    # 45 — hard (raw 14): contrast + line length + misalignment
    {
        'question_text': (
            "A help article in Velari has: "
            "— Body text: `#8A8A8A` on `#FFFFFF`, 16px weight 400. "
            "— Column width: 1100px across a 1280px viewport (~110 chars per line). "
            "— Line height: 1.2. "
            "— Inline code snippets left-aligned to 32px; body text left-aligned to 20px (the page margin). "
            "\n\nThis screen has three issues. Which fix addresses the WCAG conformance failure first?"
        ),
        'options': [
            "Darken the foreground from #8A8A8A to #737373 or darker — this is the only WCAG conformance failure (contrast below 4.5:1); line length and alignment are design quality issues, not WCAG failures.",
            "Constrain the column to 70 characters — excessive line length is a WCAG SC 1.4.8 failure (Enhanced Contrast).",
            "Fix the alignment mismatch — WCAG SC 1.3.1 (Info and Relationships) requires visual alignment to match logical structure.",
            "Fix all three simultaneously — WCAG requires holistic compliance, so a single-fix approach is insufficient.",
        ],
        'distractor_reasons': [
            '',
            "SC 1.4.8 is the AAA level requirement for line length and applies to blocks of text, not AA; it is not the same as a mandatory conformance failure at AA level.",
            "SC 1.3.1 concerns programmatic structure (HTML/ARIA), not visual pixel alignment; it is not violated by misaligned visual elements alone.",
            "WCAG conformance does not require all issues to be fixed simultaneously; the contrast failure is the only AA-level failure here.",
        ],
        'solution': (
            "#8A8A8A on #FFFFFF: luminance computations yield a contrast ratio of approximately 3.45:1, below 4.5:1 — a WCAG AA failure. "
            "Darkening to #737373 (≈4.74:1) passes. "
            "Line length of 110 chars exceeds readability best practice but is only a WCAG AAA concern (SC 1.4.8). "
            "Visual alignment mismatch is a design quality issue, not a SC 1.3.1 failure without structural markup issues. "
            "Fix contrast first as the only AA conformance failure."
        ),
        'tests': [
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.4},
            {'skill': 'des_line_height_and_line_length', 'w': 0.3},
            {'skill': 'des_layout_and_spacing_alignment', 'w': 0.3},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 4, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 46 — hard (raw 14): F-pattern + hierarchy + Gestalt
    {
        'question_text': (
            "An analytics dashboard in Keptar shows (top to bottom, left to right): "
            "— Row 1: Fine-print data source attribution (10px, grey, bottom of page — displayed at top). "
            "— Row 2: Six KPI tiles arranged in two rows of three with equal 16px gaps between all tiles. "
            "— Row 3: 'Monthly Revenue' chart (primary metric). "
            "— Row 4: Page heading 'Performance Overview', 28px bold. "
            "— Row 5: 'Download CSV' button. "
            "Users say: 'I cannot find the main chart quickly and I do not know which KPIs are related.' "
            "\n\nThis layout has three issues. Which is the root cause of the most user complaints?"
        ),
        'options': [
            "The page heading (Row 4) is below the content it labels — violating F-pattern scan order; users never see the page context before encountering data.",
            "The KPI tiles have equal gaps (Gestalt proximity failure) — users cannot tell which KPIs belong to which group.",
            "The primary chart (Row 3) is below six KPI tiles — the most important content is not in the primary scan zone.",
            "The fine-print attribution (Row 1) occupies the highest-attention position, wasting prime real estate.",
        ],
        'distractor_reasons': [
            '',
            "Equal KPI gaps is a grouping issue, but the heading position directly causes users to encounter data without context — the most universal navigation failure.",
            "Chart position is a priority concern, but without a page heading visible at the top, users do not know what any of the content means.",
            "Fine-print in Row 1 wastes attention but the heading in Row 4 is the more fundamental orientation failure.",
        ],
        'solution': (
            "F-pattern scanning begins at the top of the page. The page heading ('Performance Overview') in Row 4 "
            "means users encounter fine print, six unlabelled KPI tiles, and a chart before understanding the page purpose. "
            "The heading must be Row 1. KPI grouping (equal gaps) and chart position are secondary; "
            "without the heading, users cannot orient themselves at all."
        ),
        'tests': [
            {'skill': 'des_f_and_z_reading_patterns', 'w': 0.4},
            {'skill': 'des_hierarchy_with_type', 'w': 0.3},
            {'skill': 'des_gestalt_principles', 'w': 0.3},
        ],
        'difficulty_parts': {'concepts': 4, 'length': 4, 'insight': 4, 'calculation': 2},
        'checked_by': 'anchor',
        'source': {
            'title': 'F-Shaped Pattern For Reading Web Content (original study)',
            'url': 'https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content-discovered/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Users scan the page in an F-shaped pattern — two horizontal stripes followed by a vertical stripe',
            'attribution': '',
        },
    },

    # 47 — hard (raw 16): all three issues computed — anchor+code
    {
        'question_text': (
            "A design token audit of Flova's component library reveals: "
            "— Body text token: foreground `#8A8A8A`, background `#FFFFFF`, 14px weight 400. "
            "— Spacing token: component gap = 20px; card padding = 12px. "
            "— Type scale tokens: display=32px, heading=24px, subheading=20px, body=14px. "
            "\n\nCompute: (1) contrast ratio for #8A8A8A on #FFFFFF; (2) which spacing tokens break the 8px grid; "
            "(3) which scale step has the smallest ratio and whether it meets 1.2. "
            "Then identify all failing tokens."
        ),
        'options': [
            "Contrast fails (below 4.5:1 for 14px); 20px and 12px are off-grid; subheading/body ratio = 20/14 ≈ 1.43 (passes 1.2) — two token failures: contrast and spacing.",
            "Contrast passes (the ratio is above 4.5:1); 20px is off-grid but 12px is acceptable as a quarter-step; scale is fine.",
            "All three fail: contrast is below 4.5:1, all spacings are off-grid, and 20/14 = 1.43 is below the required 1.5.",
            "Only spacing fails; contrast and type scale both pass their respective thresholds.",
        ],
        'distractor_reasons': [
            '',
            "#8A8A8A on #FFFFFF contrast is below 4.5:1; both 20px and 12px are off-grid; scale 1.43 ≥ 1.2 passes.",
            "1.43 ≥ 1.2 passes the type scale threshold; there is no 1.5 requirement for type scale.",
            "Contrast for #8A8A8A on #FFFFFF is below 4.5:1 — it fails; spacing also fails.",
        ],
        'solution': (
            "(1) #8A8A8A on #FFFFFF: R=G=B=138, sRGB normalised 138/255 ≈ 0.541, linearised ((0.541+0.055)/1.055)^2.4 ≈ 0.254, "
            "so luminance L ≈ 0.254. "
            "Ratio = (1.0+0.05)/(0.254+0.05) ≈ 3.45:1 — fails 4.5:1 for 14px normal text. "
            "(2) 20÷8=2.5 (off-grid), 12÷8=1.5 (off-grid). "
            "(3) Smallest step: subheading/body = 20/14 ≈ 1.43 ≥ 1.2 — passes. "
            "Failing: contrast token, 20px gap, 12px padding."
        ),
        'tests': [
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.4},
            {'skill': 'des_type_scale', 'w': 0.2},
            {'skill': 'des_8pt_spacing_system', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 4, 'length': 4, 'insight': 4, 'calculation': 4},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 48 — hard (raw 14): mixed — research + contrast in prototype
    {
        'question_text': (
            "Nuvio's team is testing a high-fidelity prototype of a data entry form. "
            "They note that some form labels use `#777777` on `#FFFFFF` at 13px weight 400. "
            "During usability testing, 3 of 7 participants (all over 50) say label text is 'very faint and hard to read'. "
            "The team's response: *'This is just a prototype — we will fix contrast before launch. The usability findings are still valid.'* "
            "\n\nWhich aspect of the team's reasoning is most flawed?"
        ),
        'options': [
            "If contrast failures cause participants to misread labels, the resulting task errors may be artefacts of the prototype's inaccessibility rather than genuine usability problems — invalidating some findings.",
            "The team is correct to defer contrast fixes to launch; prototype fidelity rarely affects usability findings.",
            "Three of seven participants is a large enough sample to generalise the contrast finding to the full user base.",
            "The team should switch to an unmoderated test to remove researcher influence on contrast-related complaints.",
        ],
        'distractor_reasons': [
            '',
            "Prototype fidelity directly affects findings when the fidelity problem (contrast) causes the task errors being measured.",
            "Three out of seven is an observational note, not a statistical generalisation; the core problem is the confound between contrast failure and usability failure.",
            "Switching to unmoderated testing does not resolve the confound between contrast and usability failures.",
        ],
        'solution': (
            "#777777 on #FFFFFF at 13px weight 400 has a contrast ratio of approximately 4.48:1 — just below the 4.5:1 "
            "WCAG AA threshold. At 13px, it may be even harder to read than the contrast ratio suggests. "
            "If participants struggle to read labels, some task failures may stem from legibility, not the interaction design. "
            "The team cannot cleanly separate contrast-caused errors from UX-caused errors, "
            "making affected findings unreliable as evidence for the interaction design quality."
        ),
        'tests': [
            {'skill': 'des_research_planning', 'w': 0.5},
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 4, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 49 — hard (raw 15): visual hierarchy contrast + contrast ratio + 8px grid — anchor+code
    {
        'question_text': (
            "A profile card in Zexo has: "
            "— Name label: 18px, weight 400, `#8A8A8A` on `#FFFFFF`. "
            "— Role label: 14px, weight 400, `#8A8A8A` on `#FFFFFF`. "
            "— Card left/right padding: 20px. "
            "— Gap between name and role: 6px. "
            "— Avatar image: 48px × 48px. "
            "— Name and role labels share identical weight and colour — no visual differentiation. "
            "List ALL compliance and design failures in this card."
        ),
        'options': [
            "Contrast failure (#8A8A8A on #FFFFFF fails 4.5:1 for 14px and 18px normal text); 20px and 6px off-grid; name/role visual hierarchy absent (same weight and colour).",
            "Only the contrast fails; 20px is an acceptable design margin and 6px gap is a micro-spacing choice.",
            "The 18px label passes as large text (3:1 threshold), so only the 14px role label fails contrast.",
            "All issues are equal; the most critical is the 6px gap being off-grid.",
        ],
        'distractor_reasons': [
            '',
            "20px ÷ 8 = 2.5 (off-grid); 6px ÷ 8 = 0.75 (off-grid); both spacing values fail the grid check.",
            "WCAG large text requires at least 24px (18pt) regular or ~18.67px (14pt) bold, so 18px weight 400 is still normal text requiring 4.5:1 — both 18px and 14px fail at 3.45:1.",
            "The 6px gap is a grid violation but the contrast failure on both labels and the hierarchy absence are higher-priority design failures.",
        ],
        'solution': (
            "#8A8A8A on #FFFFFF luminance ≈ 0.254 (R=G=B=138). Ratio = (1.05)/(0.254+0.05) ≈ 3.45:1. "
            "Both 18px weight 400 (< 24px / 18pt) and 14px weight 400 count as normal text, so both require 4.5:1 and fail at 3.45:1. "
            "Spacing: 20÷8=2.5 (off-grid), 6÷8=0.75 (off-grid). "
            "Hierarchy: same weight (400) and colour for name and role — no visual distinction. "
            "Failures: contrast on 18px and 14px text, 20px and 6px spacing, visual hierarchy."
        ),
        'tests': [
            {'skill': 'des_visual_hierarchy_contrast', 'w': 0.3},
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.4},
            {'skill': 'des_8pt_spacing_system', 'w': 0.3},
        ],
        'difficulty_parts': {'concepts': 4, 'length': 4, 'insight': 3, 'calculation': 4},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 50 — hard (raw 16): type scale + visual hierarchy + Gestalt + contrast
    {
        'question_text': (
            "A feature comparison table in Truve's pricing page has: "
            "— Section header: 'Core Features', 16px weight 400, `#8A8A8A` on `#FFFFFF`. "
            "— Feature names: 16px weight 400, `#8A8A8A` on `#FFFFFF`. "
            "— Tick icons: ✓ rendered as 10px text. "
            "— Cross icons: ✗ rendered as 10px text with no additional label. "
            "— Row spacing: 10px between all rows (uniform). "
            "— Section header to first feature gap: 10px (same as between features). "
            "\n\nIdentify all design failures and rank the most critical."
        ),
        'options': [
            "Section header and features share size, weight, and colour (no hierarchy); colour-only ✗ icons violate WCAG 1.4.1; contrast #8A8A8A/#FFFFFF fails 4.5:1; equal row spacing means section boundaries are invisible. Most critical: absent hierarchy prevents table navigation.",
            "Only the contrast failure matters; hierarchy and icon issues are accessibility enhancements, not requirements.",
            "The most critical failure is the uniform row spacing; fix spacing first, then hierarchy.",
            "The ✗ icon is the most critical failure because colour-blind users cannot perceive it without a label.",
        ],
        'distractor_reasons': [
            '',
            "WCAG 1.4.1 (colour-only encoding) and 1.4.3 (contrast) are both AA requirements; hierarchy and spacing are design failures that compound the accessibility issues.",
            "Fixing spacing is important, but absent visual hierarchy means users cannot distinguish section headers from data rows at all — hierarchy is the more fundamental failure.",
            "The ✗ icon failure is a WCAG 1.4.1 violation, but absent header hierarchy prevents table structure navigation — it is the more fundamental issue.",
        ],
        'solution': (
            "Four failures: "
            "(1) Hierarchy — section header and feature rows at 16px weight 400 same colour; users cannot distinguish headers from content. "
            "(2) Contrast — #8A8A8A/#FFFFFF ≈ 3.45:1 fails 4.5:1 for 16px weight 400 (normal text). "
            "(3) Colour-only ✗ — WCAG 1.4.1 requires a non-colour indicator alongside colour for conveying information. "
            "(4) Uniform row spacing — 10px everywhere violates Gestalt proximity: section headers and features appear as one undifferentiated list. "
            "Most critical: absent typographic hierarchy — without it, users cannot parse the table structure at all."
        ),
        'tests': [
            {'skill': 'des_type_scale', 'w': 0.3},
            {'skill': 'des_visual_hierarchy_contrast', 'w': 0.4},
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.3},
        ],
        'difficulty_parts': {'concepts': 4, 'length': 4, 'insight': 4, 'calculation': 4},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 52 — easy (raw 7): low-contrast muted blue link (#64B5F6 on #FFFFFF = 2.21:1) — anchor+code
    {
        'question_text': (
            "A billing screen in Velari displays a text link 'Download invoice' in `#64B5F6` on `#FFFFFF` at 14px, weight 400. "
            "The designer picked `#64B5F6` to match a soft pastel palette. "
            "WCAG 2.1 AA requires at least 4.5:1 for normal-weight text. "
            "\n\nWhat is the contrast problem, and which change fixes it while keeping the blue hue family?"
        ),
        'options': [
            "`#64B5F6` on `#FFFFFF` has a contrast ratio of about 2.21:1 (failing 4.5:1); darken the link to `#1565C0` (about 5.75:1) to keep the blue hue while passing AA.",
            "`#64B5F6` on `#FFFFFF` passes 4.5:1 because blue hues appear darker than yellow hues of similar brightness.",
            "Keep `#64B5F6` and add an underline — underlined links are exempt from WCAG contrast requirements.",
            "Increase the link text to 16px weight 600 so it qualifies as large text with a 3:1 threshold.",
        ],
        'distractor_reasons': [
            '',
            "Perceived hue darkness does not override WCAG relative luminance; `#64B5F6` has luminance ~0.424 and yields only ~2.21:1 against `#FFFFFF`.",
            "Underlining helps distinguish links without relying on colour alone (SC 1.4.1), but links still must meet SC 1.4.3 contrast ratios.",
            "16px weight 600 is below 18.67px (14pt) bold and 24px (18pt) regular, and `#64B5F6` (~2.21:1) would still fail even the 3:1 large-text threshold.",
        ],
        'solution': (
            "`#64B5F6` on `#FFFFFF` computes to approximately 2.21:1, well below the 4.5:1 WCAG AA requirement for 14px normal text. "
            "Darkening the value within the same blue hue to `#1565C0` raises the contrast ratio to approximately 5.75:1, "
            "preserving palette harmony while meeting AA."
        ),
        'tests': [
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.6},
            {'skill': 'des_colour_theory', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 1, 'insight': 1, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 53 — easy (raw 6): off-grid margin + misaligned CTA — anchor+code
    {
        'question_text': (
            "A sign-in form in Nuvio sits on an 8px spacing grid: "
            "— Email field left edge: 16px. "
            "— Password field left edge: 16px. "
            "— 'Sign in' button left edge: 22px. "
            "\n\nWhich single change fixes both the alignment and the 8px grid violation?"
        ),
        'options': [
            "Move the 'Sign in' button left edge from 22px to 16px so it aligns with both inputs and sits on the 8px grid.",
            "Move the email and password fields from 16px to 22px so all three controls share the same left edge.",
            "Keep the 22px button edge and increase button width by 8px to balance the layout.",
            "Move the 'Sign in' button left edge from 22px to 24px so it sits on the 8px grid.",
        ],
        'distractor_reasons': [
            '',
            "Moving inputs to 22px aligns the controls but puts all three off the 8px grid (22 ÷ 8 = 2.75).",
            "Changing button width does not fix the off-grid 22px left edge or the vertical misalignment with the inputs.",
            "Moving to 24px puts the button on the 8px grid (3×8) but leaves it misaligned by 8px from the 16px inputs.",
        ],
        'solution': (
            "22 ÷ 8 = 2.75, so 22px is off the 8px grid, and it leaves the submit button 6px indented relative to the 16px inputs. "
            "Setting the button left edge to 16px (2×8) aligns all three form controls on one vertical axis and satisfies the 8px grid."
        ),
        'tests': [
            {'skill': 'des_8pt_spacing_system', 'w': 0.5},
            {'skill': 'des_layout_and_spacing_alignment', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 1, 'insight': 1, 'calculation': 2},
        'checked_by': 'anchor+code',
        'source': {
            'title': '8-Point Grid System (spec.fm)',
            'url': 'https://spec.fm/specifics/8-pt-grid',
            'licence': 'spec.fm',
            'quote': False,
            'anchor': 'All spacing and sizing values should be multiples of 8 to maintain a consistent spatial rhythm.',
            'attribution': '',
        },
    },

    # 54 — easy (raw 5): centred vs left alignment + zero inner padding
    {
        'question_text': (
            "A feature card in Keptar has: "
            "— A 4-line description paragraph set with centred alignment. "
            "— A 3-bullet feature list directly below it set with left alignment. "
            "— Card inner padding: 0px on all four sides (text touches the card border). "
            "\n\nWhich two changes most directly clean up this card?"
        ),
        'options': [
            "Left-align the multi-line paragraph to match the bullet list, and add generous inner padding (e.g., 16px or 24px) inside the card border.",
            "Centre-align the bullet list so it matches the paragraph, and keep 0px padding to maximise text width.",
            "Add a thicker 4px border around the card so the text touching the edge looks intentional.",
            "Reduce the paragraph font size to 11px so more space appears inside the card without adding padding.",
        ],
        'distractor_reasons': [
            '',
            "Centring multi-line lists creates ragged left edges that slow scanning, and 0px padding still leaves text cramped against the border.",
            "A thicker border increases visual weight and clutter without creating breathing room around the content.",
            "Shrinking body text harms legibility and does not create consistent internal card whitespace.",
        ],
        'solution': (
            "Mixing centred multi-line prose with a left-aligned list breaks the vertical scan axis; left-aligning both "
            "gives the eye a clean left edge. Adding inner card padding (whitespace) separates the content from the card border "
            "so the component looks structured rather than cramped."
        ),
        'tests': [
            {'skill': 'des_layout_and_spacing_alignment', 'w': 0.5},
            {'skill': 'des_layout_and_spacing_whitespace', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 1, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Whitespace in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/use-whitespace/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Consistent alignment and internal padding create clean visual structure and keep content from feeling cramped against containers.',
            'attribution': '',
        },
    },

    # 55 — easy (raw 6): tight line-height + heading indistinguishable from body
    {
        'question_text': (
            "A release-notes card in Flova shows: "
            "— Section heading: 'April Update', 16px, weight 400. "
            "— Body paragraph: 16px, weight 400, line-height 1.0, running 90 characters per line. "
            "— Link below: 'View full changelog', 14px, weight 400. "
            "\n\nWhich pair of fixes addresses both the typography hierarchy and readability issues?"
        ),
        'options': [
            "Differentiate the heading from body text (e.g., 22px weight 700), and set body line-height to 1.5 with a narrower 60–75 character column.",
            "Change the heading colour to light grey so it looks distinct from the black body copy.",
            "Set line-height to 1.0 on the heading as well so vertical rhythm matches the body paragraph.",
            "Increase body font size to 18px while keeping line-height at 1.0 and 90 characters per line.",
        ],
        'distractor_reasons': [
            '',
            "Lightening the heading reduces its visual weight below the body text, inverting hierarchy instead of strengthening it.",
            "Tightening heading line-height does not fix the identical size/weight with body copy or the cramped body leading.",
            "Larger text at line-height 1.0 and 90 characters per line remains cramped and hard to track from line to line.",
        ],
        'solution': (
            "A heading and body paragraph at identical 16px weight 400 have no typographic hierarchy. "
            "Raising the heading size and weight distinguishes levels, while increasing body line-height to ~1.5 and "
            "constraining line length to 60–75 characters prevents lines from colliding visually."
        ),
        'tests': [
            {'skill': 'des_line_height_and_line_length', 'w': 0.5},
            {'skill': 'des_hierarchy_with_type', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 2, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Readability: Optimal Line Length (Baymard Institute / NN/g)',
            'url': 'https://www.nngroup.com/articles/visual-design-checklists/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Optimal line length for body text is 50–75 characters; line height of at least 1.4 helps the eye track from line to line.',
            'attribution': '',
        },
    },

    # 56 — easy (raw 6): long line length + Gestalt proximity on radio options
    {
        'question_text': (
            "A help page in Zexo has two stacked elements: "
            "— A troubleshooting paragraph spanning 115 characters per line at line-height 1.05. "
            "— Below it, two radio buttons in a row: `[Radio 1]  (32px gap)  'Email me'  (8px gap)  [Radio 2]  (32px gap)  'Text me'`. "
            "Users misclick the radio buttons and complain the paragraph is tiring to read. "
            "\n\nWhich two fixes directly resolve these issues?"
        ),
        'options': [
            "Constrain the paragraph to 60–75 characters with ~1.5 line-height, and put each radio label 8px from its own button with 32px between options.",
            "Increase paragraph width to 130 characters to shorten vertical scrolling, and add borders around the radio labels.",
            "Keep 32px between each radio button and its label so the labels look neatly spaced across the row.",
            "Reduce paragraph font size to 12px so fewer lines wrap, and swap the order of the two radio buttons.",
        ],
        'distractor_reasons': [
            '',
            "Wider lines worsen horizontal eye travel, and borders do not fix a 32px-vs-8px Gestalt proximity inversion.",
            "Keeping 32px between a control and its own label while only 8px separates it from the next control causes users to pair 'Email me' with Radio 2.",
            "Smaller text at 12px and reordering controls do not solve excessive line length or reversed label proximity.",
        ],
        'solution': (
            "At 115 characters and 1.05 line-height, the paragraph is far outside the 50–75 character / 1.4–1.6 line-height comfort range. "
            "For the radio row, Gestalt proximity causes users to group `'Email me'` with `[Radio 2]` because 8px < 32px; "
            "each label must sit closer to its own control (8px) than to the neighbouring control (32px)."
        ),
        'tests': [
            {'skill': 'des_line_height_and_line_length', 'w': 0.5},
            {'skill': 'des_gestalt_principles', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 2, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Gestalt Principles for UX Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/gestalt-proximity/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Elements placed close together are perceived as a group; a label must be closer to its own field than to the next label.',
            'attribution': '',
        },
    },

    # 57 — easy (raw 7): compressed type scale 18/16 = 1.125 < 1.2 — anchor+code
    {
        'question_text': (
            "A billing screen in Truve uses these font sizes: "
            "— H1 page title: 'Billing', 18px, weight 600. "
            "— H2 section title: 'Payment method', 16px, weight 600. "
            "— Body copy: 14px, weight 400. "
            "\n\nWhat is the H1-to-H2 type-scale ratio, and why does this heading pair fail to establish clear hierarchy?"
        ),
        'options': [
            "H1/H2 = 18/16 = 1.125, which is below the recommended 1.2 minimum step — H1 and H2 look nearly the same size and blur the hierarchy.",
            "H1/H2 = 18/16 = 1.125 passes because a 2px step is clearly visible at normal viewing distances.",
            "H1/H2 = 16/14 ≈ 1.14 is the only failing step; 18px vs 16px is large enough for a page title.",
            "Both headings share weight 600, which is forbidden — H1 and H2 cannot use the same font weight regardless of size.",
        ],
        'distractor_reasons': [
            '',
            "A 1.125 ratio (2px difference) is too subtle when both headings share weight 600; ratios of at least 1.2 create clear steps.",
            "Both 18/16 (1.125) and 16/14 (1.143) fall below 1.2; H1 vs H2 at 1.125 is even tighter.",
            "Adjacent heading levels can share a weight if the type-scale step between sizes is large enough (e.g., 24px H1 and 18px H2, ratio 1.33).",
        ],
        'solution': (
            "18 ÷ 16 = 1.125, which falls below the 1.2 minimum ratio recommended for adjacent heading levels. "
            "Because H1 and H2 also share weight 600, a 2px difference does not establish clear visual hierarchy. "
            "Raising H1 to 24px (24/16 = 1.50) or 22px (22/16 = 1.375) creates an unmistakable step."
        ),
        'tests': [
            {'skill': 'des_type_scale', 'w': 0.5},
            {'skill': 'des_hierarchy_with_type', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 1, 'insight': 2, 'calculation': 2},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'Typography in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/typography-terms-ux/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'A type scale ratio of at least 1.2 between adjacent levels creates perceptible visual hierarchy between heading levels.',
            'attribution': '',
        },
    },

    # 58 — easy (raw 7): compressed type scale 17/16 + reversed F-pattern order — anchor+code
    {
        'question_text': (
            "A pricing header in Mindo stacks four items from top to bottom: "
            "— Row 1: 'Start free trial' button (top-left). "
            "— Row 2: H2 'Compare plans', 16px, weight 700. "
            "— Row 3: H1 'Team Pricing', 17px, weight 700. "
            "— Row 4: Short subcopy, 14px, weight 400. "
            "\n\nWhich pair of defects undermines this header?"
        ),
        'options': [
            "The CTA appears before the page heading (violating F-pattern scan order), and the H1/H2 type-scale ratio is 17/16 = 1.0625 (well below 1.2).",
            "The subcopy is 14px instead of 12px, and the button is left-aligned rather than centred.",
            "The H1/H2 ratio of 1.0625 is acceptable, so only the CTA placement above the heading needs fixing.",
            "Moving the subcopy to Row 1 fixes the scan order without needing to change the heading sizes.",
        ],
        'distractor_reasons': [
            '',
            "14px subcopy and left alignment are sound choices; the scan-order inversion and compressed 17/16 heading step are the actual defects.",
            "A 1px difference (17/16 = 1.0625) makes H1 and H2 visually indistinguishable and falls well short of the 1.2 minimum ratio.",
            "Users expect the page title (H1) first in an F-pattern scan, not body subcopy, and the 17/16 ratio still fails hierarchy.",
        ],
        'solution': (
            "In an F-pattern scan, users look to the top-left for the page title (H1) before a subordinate H2 or action button. "
            "In addition, H1/H2 = 17/16 = 1.0625 < 1.2, leaving H1 and H2 virtually identical. "
            "Place H1 (e.g., 24px) at Row 1, followed by subcopy/H2 and then the CTA."
        ),
        'tests': [
            {'skill': 'des_type_scale', 'w': 0.5},
            {'skill': 'des_f_and_z_reading_patterns', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 2, 'insight': 1, 'calculation': 2},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'Typography in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/typography-terms-ux/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'A type scale ratio of at least 1.2 between adjacent levels creates perceptible visual hierarchy between heading levels.',
            'attribution': '',
        },
    },

    # 59 — easy (raw 5): red used for success confirmation banner
    {
        'question_text': (
            "After a user saves profile changes in Polra, a confirmation toast appears: "
            "— Background: `#FFFFFF`. "
            "— Text and border: `#C62828` (deep red), 14px, weight 500, reading 'Profile updated successfully.' "
            "\n\nWhich design issue does this toast introduce?"
        ),
        'options': [
            "Red semantically signals error or danger; using `#C62828` for a success toast conflicts with user expectations even though contrast passes.",
            "`#C62828` on `#FFFFFF` fails WCAG AA contrast for 14px text and must be darkened.",
            "Success toasts must never appear on a white background; only solid fills are valid.",
            "Weight 500 is too heavy for toast messages and causes visual fatigue.",
        ],
        'distractor_reasons': [
            '',
            "`#C62828` on `#FFFFFF` has a contrast ratio of approximately 5.62:1, which passes WCAG AA (4.5:1); the problem is semantic colour, not contrast.",
            "White cards with coloured accents are common and valid when contrast and semantics are respected.",
            "Medium weight (500) at 14px is legible; the conflicting red hue is the clear usability error.",
        ],
        'solution': (
            "Red is strongly associated with errors, warnings, and destructive actions. "
            "Displaying `'Profile updated successfully'` in `#C62828` (despite its 5.62:1 contrast passing AA) "
            "triggers momentary alarm because colour contradicts copy. Use a high-contrast semantic green (e.g., `#2E7D32`, ≈5.13:1) "
            "paired with a check icon."
        ),
        'tests': [
            {'skill': 'des_semantic_colours', 'w': 0.5},
            {'skill': 'des_colour_theory', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 1, 'insight': 1, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Colour in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/color-enhance-design/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Using colour that conflicts with established semantic conventions (red for error, green for success) increases error rate and user confusion.',
            'attribution': '',
        },
    },

    # 60 — easy (raw 6): status dots with colour only (no text/icon)
    {
        'question_text': (
            "A service-health table in Sentu lists 4 microservices, each with a status column containing only a 10px coloured circle: "
            "— Green circle (`#2E7D32`) for healthy. "
            "— Amber circle (`#FFBF00`) for degraded. "
            "— Red circle (`#C62828`) for outage. "
            "— No text label, tooltip-only status, and identical circle shapes. "
            "\n\nWhich accessibility requirement does this status column violate, and how should it be fixed?"
        ),
        'options': [
            "WCAG 1.4.1 (Use of Colour) — colour is the sole means of distinguishing statuses; add a visible text label or distinct icon shape next to each dot.",
            "WCAG 1.4.3 only — making all circles 16px wide fixes the failure without adding labels.",
            "Only hover tooltips are needed — adding a `title` attribute satisfies WCAG 1.4.1 for all users.",
            "Replace green and red with blue and orange so colour-blind users do not need text labels.",
        ],
        'distractor_reasons': [
            '',
            "Enlarging a 10px circle to 16px does not add a non-colour cue; red-green colour-blind users still cannot tell the dots apart.",
            "Hover tooltips are hidden by default, inaccessible on touchscreens, and not a substitute for visible non-colour indicators.",
            "Even blue/orange palettes do not help users with monochrome vision or screen readers unless text or distinct shapes are present.",
        ],
        'solution': (
            "WCAG 2.1 SC 1.4.1 (Use of Colour) requires that colour is not the only visual means of conveying information. "
            "Because all three statuses use identical 10px circles with no text or distinct icon, users with colour-vision deficiency "
            "cannot reliably distinguish healthy, degraded, and outage states. Adding text labels (or distinct icons + labels) fixes it."
        ),
        'tests': [
            {'skill': 'des_semantic_colours', 'w': 1.0},
        ],
        'difficulty_parts': {'concepts': 1, 'length': 2, 'insight': 2, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.1 Use of Color',
            'url': 'https://www.w3.org/TR/WCAG21/#use-of-color',
            'licence': 'W3C Document License 2023',
            'quote': False,
            'anchor': 'Colour must not be the only visual means of conveying information, indicating an action, or distinguishing a visual element.',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

    # 61 — medium (raw 9): Z-pattern header + Gestalt proximity in nav bar
    {
        'question_text': (
            "A SaaS landing page header in Cadex follows a top-bar Z-pattern and contains 6 elements from left to right: "
            "— Brand logo (far left). "
            "— Four navigation links ('Product', 'Pricing', 'Docs', 'Blog') on the right, spaced 16px apart. "
            "— Primary 'Get Started' CTA button immediately after 'Blog', also spaced 16px away, styled as plain 14px text matching the links. "
            "Users rarely notice the primary CTA at the top-right corner. "
            "\n\nWhich two improvements best restore Z-pattern clarity and Gestalt grouping?"
        ),
        'options': [
            "Separate the 'Get Started' CTA from the nav links with a larger gap (e.g., 32px) and give it distinct button styling so the top-right Z-pattern endpoint stands out.",
            "Move the 'Get Started' CTA next to the brand logo on the left so users see it before reading the nav links.",
            "Keep the 16px gap and italicise 'Get Started' so all 6 elements remain evenly spaced.",
            "Remove 'Docs' and 'Blog' from the header; having fewer links automatically fixes the CTA's lack of grouping.",
        ],
        'distractor_reasons': [
            '',
            "Putting the primary CTA next to the logo crowds the top-left anchor and breaks the Z-pattern sweep across the top bar to the top-right action.",
            "Uniform 16px spacing merges the CTA into the navigation link group by Gestalt proximity, and italics alone is a weak action cue.",
            "Removing links leaves the CTA spaced identically and styled identically to the remaining links, so the grouping and prominence flaw persists.",
        ],
        'solution': (
            "In a Z-pattern header, the eye sweeps horizontally from the top-left logo to the top-right primary CTA. "
            "When the CTA shares both the 16px spacing and plain-text styling of the nav links, Gestalt proximity and similarity "
            "merge it into the link list. Increasing the gap before the CTA (32px+) and styling it as a prominent button "
            "separates the action group and anchors the Z-pattern endpoint."
        ),
        'tests': [
            {'skill': 'des_gestalt_principles', 'w': 0.5},
            {'skill': 'des_f_and_z_reading_patterns', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 3, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Gestalt Principles for UX Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/gestalt-proximity/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Elements placed close together are perceived as a group; separating distinct functional groups with larger gaps clarifies hierarchy.',
            'attribution': '',
        },
    },

    # 62 — medium (raw 9): alignment + line length/line height in onboarding modal
    {
        'question_text': (
            "An onboarding modal in Velari contains 6 elements: "
            "— Modal title (centred, 20px bold). "
            "— Instructional paragraph: 95 characters per line, line-height 1.15, centred. "
            "— Label 'Workspace name' (left-aligned at 16px). "
            "— Text input (left-aligned at 24px). "
            "— Helper note below input (left-aligned at 16px). "
            "— 'Continue' button (right-aligned). "
            "\n\nWhich two changes most directly improve scannability and reading comfort?"
        ),
        'options': [
            "Left-align the paragraph, label, input, and helper note on one consistent left edge (e.g., 24px), and narrow the paragraph to 60–75 characters with 1.5 line-height.",
            "Centre-align the input label and helper note to match the centred paragraph and title.",
            "Keep the 95-character paragraph width and increase line-height to 1.25 while leaving the input at 24px.",
            "Move the 'Continue' button to 16px on the left and leave the centred 95-character paragraph unchanged.",
        ],
        'distractor_reasons': [
            '',
            "Centring form labels and helper notes creates uneven vertical alignment and forces the eye to hunt for each control's start.",
            "95 characters at line-height 1.25 is still overly wide and tight for comfortable reading, and the 16px/24px left-edge zigzag remains.",
            "Moving the button alone leaves the 16px/24px form misalignment and the wide, tightly spaced paragraph unaddressed.",
        ],
        'solution': (
            "Multi-line instructions at 95 characters and 1.15 line-height strain horizontal tracking, and centring them alongside "
            "alternating 16px/24px left edges creates three competing alignment axes. Left-aligning the text and form elements on "
            "a single 24px margin while setting line length to 60–75 characters and line-height to 1.5 resolves both problems."
        ),
        'tests': [
            {'skill': 'des_layout_and_spacing_alignment', 'w': 0.5},
            {'skill': 'des_line_height_and_line_length', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 3, 'insight': 3, 'calculation': 1},
        'checked_by': 'anchor',
        'source': {
            'title': 'Readability: Optimal Line Length (Baymard Institute / NN/g)',
            'url': 'https://www.nngroup.com/articles/visual-design-checklists/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Optimal line length for body text is 50–75 characters; line height of at least 1.4 helps the eye track from line to line.',
            'attribution': '',
        },
    },

    # 63 — medium (raw 10): type scale 22/20 + low contrast #9E9E9E on #FFFFFF — anchor+code
    {
        'question_text': (
            "An analytics summary card in Nuvio displays 5 elements on a `#FFFFFF` surface: "
            "— Card H1: 'Monthly Revenue', 22px, weight 700, `#111111`. "
            "— Card H2: 'By Region', 20px, weight 700, `#111111`. "
            "— Primary figure: '$48,200', 28px, weight 700. "
            "— Body caption: 'Compared to previous 30 days', 14px, weight 400, `#9E9E9E` on `#FFFFFF`. "
            "— Action link: 'View breakdown', 14px, weight 500. "
            "\n\nWhich two failures are present in this card?"
        ),
        'options': [
            "The caption `#9E9E9E` on `#FFFFFF` has a contrast ratio of about 2.68:1 (failing WCAG AA 4.5:1), and the H1/H2 type-scale ratio is 22/20 = 1.10 (below the 1.2 minimum).",
            "Only the caption contrast fails; 22px vs 20px meets the 1.2 type-scale guideline because both headings are bold.",
            "The H1/H2 ratio of 1.10 fails, while `#9E9E9E` on `#FFFFFF` passes WCAG AA because it is secondary caption text.",
            "The 28px primary figure breaks the type scale because it is larger than H1, whereas `#9E9E9E` passes 3:1.",
        ],
        'distractor_reasons': [
            '',
            "22 ÷ 20 = 1.10, which is below 1.2; bold weight on both headings does not change the size ratio.",
            "WCAG 2.1 SC 1.4.3 does not exempt secondary captions from the 4.5:1 requirement for normal text; 2.68:1 fails.",
            "Display KPI numbers can exceed H1 intentionally, and 14px weight 400 text requires 4.5:1 (not 3:1), which 2.68:1 fails.",
        ],
        'solution': (
            "(1) Contrast: `#9E9E9E` on `#FFFFFF` yields approximately 2.68:1, far below the 4.5:1 WCAG AA requirement for 14px normal text. "
            "(2) Type scale: H1/H2 = 22/20 = 1.10 < 1.2, leaving the two heading levels visually cramped. "
            "Darken the caption to `#767676` or darker (≥4.54:1) and widen the H1/H2 step (e.g., 24px / 18px = 1.33)."
        ),
        'tests': [
            {'skill': 'des_type_scale', 'w': 0.5},
            {'skill': 'des_colour_theory', 'w': 0.5},
        ],
        'difficulty_parts': {'concepts': 2, 'length': 2, 'insight': 3, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'Typography in UI Design (NN/g)',
            'url': 'https://www.nngroup.com/articles/typography-terms-ux/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'A type scale ratio of at least 1.2 between adjacent levels creates perceptible visual hierarchy between heading levels.',
            'attribution': '',
        },
    },

    # 64 — hard (raw 12): F-pattern + whitespace + 8px grid — anchor+code
    {
        'question_text': (
            "A workspace activity page in Keptar has 8 elements stacked on an 8px grid: "
            "— Row 1: 'Export CSV' primary button (top-left). "
            "— Row 2: 3 KPI metric cards (14px inner padding, 0px gap below to Row 3). "
            "— Row 3: Activity log table (5 rows, 0px gap below to Row 4). "
            "— Row 4: Page heading 'Workspace Activity', 28px bold (at bottom). "
            "\n\nWhich combination of fixes resolves all structural and grid issues in priority order?"
        ),
        'options': [
            "Move the page heading to Row 1 (restoring F-pattern orientation), add 32px vertical whitespace between sections, and change card padding from 14px to 16px (on the 8px grid).",
            "Change the 14px card padding to 16px first; once spacing sits on the 8px grid, users can scan the page regardless of heading placement.",
            "Move 'Export CSV' to Row 4 and keep 0px gaps between sections so the whole page fits above the fold.",
            "Add 1px horizontal divider lines between Rows 2, 3, and 4 while leaving the heading at Row 4 and padding at 14px.",
        ],
        'distractor_reasons': [
            '',
            "Fixing 14px padding to 16px corrects the grid token, but leaving the page heading at the bottom still breaks F-pattern orientation.",
            "Keeping 0px section gaps creates a wall of dense content with no visual boundaries, harming scannability.",
            "1px hairlines without whitespace or top heading placement leave both the scan-order failure and the 14px off-grid padding unresolved.",
        ],
        'solution': (
            "Three issues: (1) F-pattern scan order is inverted — placing 'Workspace Activity' at Row 4 and an action button at Row 1 "
            "forces users to read metrics and a table before knowing the page title. "
            "(2) 0px gaps between KPI cards, table, and heading remove section whitespace. "
            "(3) 14px card padding fails the 8px grid (14 ÷ 8 = 1.75). "
            "Order: Heading (Row 1) → KPI cards (16px padding) → 32px gap → Activity table → Export CTA."
        ),
        'tests': [
            {'skill': 'des_f_and_z_reading_patterns', 'w': 0.4},
            {'skill': 'des_layout_and_spacing_whitespace', 'w': 0.3},
            {'skill': 'des_8pt_spacing_system', 'w': 0.3},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 3, 'calculation': 2},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'F-Shaped Pattern For Reading Web Content (original study)',
            'url': 'https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content-discovered/',
            'licence': 'nngroup.com',
            'quote': False,
            'anchor': 'Users scan the page in an F-shaped pattern — two horizontal stripes followed by a vertical stripe',
            'attribution': '',
        },
    },

    # 65 — hard (raw 13): alignment + line length/height + WCAG contrast — anchor+code
    {
        'question_text': (
            "A checkout review screen in Flova has 8 elements on a `#FFFFFF` page: "
            "— Order heading: left edge 24px. "
            "— Line-item list: 3 rows, left edge 20px. "
            "— Subtotal and tax summary: left edge 28px. "
            "— Legal terms paragraph: 14px weight 400, `#777777` on `#FFFFFF`, spanning 98 characters per line at line-height 1.1, left edge 20px. "
            "— 'Place order' button: left edge 24px. "
            "\n\nWhich assessment correctly identifies the WCAG AA failure and the two layout/readability issues?"
        ),
        'options': [
            "Legal terms in `#777777` on `#FFFFFF` yield ~4.48:1 (failing WCAG AA 4.5:1 for 14px normal text); additionally, 98 chars at 1.1 line-height impairs reading, and mixed 20px/24px/28px left edges break alignment.",
            "The mixed 20px/24px/28px left edges are the only WCAG AA failure under SC 1.4.3; `#777777` passes at 4.54:1.",
            "98-character lines violate WCAG AA, whereas `#777777` on `#FFFFFF` is acceptable for legal disclaimers.",
            "Increasing line-height from 1.1 to 1.5 resolves the WCAG AA contrast failure without changing `#777777`.",
        ],
        'distractor_reasons': [
            '',
            "`#777777` on `#FFFFFF` computes to ~4.48:1 (failing 4.5:1), whereas visual pixel alignment is a layout quality issue rather than SC 1.4.3.",
            "Legal disclaimers are not exempt from WCAG AA 4.5:1 contrast, and line length is a readability best practice (AAA SC 1.4.8), not an AA failure.",
            "Line-height affects vertical line spacing, not the relative luminance contrast ratio computed from foreground and background hex colours.",
        ],
        'solution': (
            "(1) WCAG AA failure: `#777777` on `#FFFFFF` has a contrast ratio of approximately 4.48:1, below 4.5:1 for 14px normal text — "
            "darken to `#767676` (≈4.54:1) or darker. "
            "(2) Readability: 98 characters per line and 1.1 line-height exceed the 50–75 character / 1.4–1.6 line-height range. "
            "(3) Alignment: elements jump across 20px, 24px, and 28px left edges instead of sharing a consistent 24px alignment axis."
        ),
        'tests': [
            {'skill': 'des_layout_and_spacing_alignment', 'w': 0.3},
            {'skill': 'des_line_height_and_line_length', 'w': 0.3},
            {'skill': 'des_wcag_contrast_ratios', 'w': 0.4},
        ],
        'difficulty_parts': {'concepts': 3, 'length': 4, 'insight': 3, 'calculation': 3},
        'checked_by': 'anchor+code',
        'source': {
            'title': 'WCAG 2.1 Success Criterion 1.4.3 Contrast (Minimum)',
            'url': 'https://www.w3.org/TR/WCAG21/#contrast-minimum',
            'licence': 'W3C Document License 2023',
            'quote': True,
            'anchor': 'The visual presentation of text and images of text has a contrast ratio of at least 4.5:1',
            'attribution': 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/',
        },
    },

]  # end ITEMS


def generate(seed: int = 0) -> list[dict]:
    rng = Random(seed)
    items = []
    key_offset = rng.randrange(4)
    for number, raw in enumerate(ITEMS):
        opts = list(raw['options'])       # correct is opts[0]
        reasons = list(raw['distractor_reasons'])  # '' is reasons[0]
        key = (key_offset + number) % 4
        # shuffle distractors 1-3 (keep correct at key)
        distractors = list(zip(opts[1:], reasons[1:]))
        rng.shuffle(distractors)
        d_opts = [d[0] for d in distractors]
        d_reasons = [d[1] for d in distractors]
        final_opts = d_opts[:key] + [opts[0]] + d_opts[key:]
        final_reasons = d_reasons[:key] + [''] + d_reasons[key:]
        parts = raw['difficulty_parts']
        item = {
            'id': f'g_design_cases_{number+1:04d}',
            'family': 'design_cases',
            'format': 'mcq',
            'question_text': raw['question_text'],
            'options': final_opts,
            'answer': 'ABCD'[key],
            'distractor_reasons': final_reasons,
            'solution': raw['solution'],
            'tests': raw['tests'],
            'difficulty_parts': parts,
            'difficulty_raw': sum(parts.values()),
            'checked_by': raw['checked_by'],
            'source': raw['source'],
        }
        items.append(item)
    return items


if __name__ == '__main__':
    write_items('design_cases', generate())
