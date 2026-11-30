"""Founder judgement questions.

Difficulty rule: direct recognition scores 4–7; comparing a few relevant
facts scores 8–11; resolving competing evidence or constraints scores 12–16.
The four parts record concepts, reasoning steps, insight and calculation.
"""
from fractions import Fraction
from random import Random

from bank.common import write_items


MOM = dict(title='The Mom Test', url='https://www.momtestbook.com/',
           licence='copyright: cited, not quoted', quote=False,
           anchor='Ask about concrete past behaviour instead of pitching or seeking hypothetical approval.',
           attribution='The Mom Test')
BOOK = dict(title='Entrepreneurship', url='https://openstax.org/details/books/entrepreneurship',
            licence='CC BY 4.0: cited, not quoted', quote=False,
            anchor='Define a specific customer problem and evaluate a reachable market using evidence.',
            attribution='OpenStax, Entrepreneurship, CC BY 4.0')
RICE = dict(title='RICE: Simple prioritization for product managers',
            url='https://www.intercom.com/blog/rice-simple-prioritization-for-product-managers/',
            licence='copyright: cited, not quoted', quote=False,
            anchor='Compare initiatives using reach, impact, confidence and effort.',
            attribution='Intercom, RICE prioritization')


def case(question, correct, wrong, skill, source, parts, rice=None):
    if skill == 'fnd_impact_vs_effort':
        source = dict(source, anchor='Consider required constraints and available resources when selecting work.')
    elif skill == 'fnd_problem_statements':
        source = dict(source, anchor='Describe a specific customer difficulty before committing to a solution.')
    return dict(question=question, choices=[(correct, '')] + wrong, skill=skill,
                source=source, parts=parts, rice=rice)


# Each tuple records a different scenario and independently worded distractors.
# Scores vary with the number of facts, comparisons and reasoning steps.
ITEMS = [
    # Customer interviews: 4 easy, 4 medium, 4 hard.
    case('A founder interviews clinic staff about appointment reminders. Which question best elicits past behaviour?', 'Tell me about the last time a reminder failed.', [('Would you buy an automated reminder tool?', 'Asks about a hypothetical purchase.'), ('Our reminder tool is helpful, right?', 'Pitches and invites agreement.'), ('How much would you pay for our tool?', 'Asks for a speculative price.')], 'fnd_avoiding_leading_questions', MOM, (1,1,1,1)),
    case('A delivery startup wants evidence about late orders. Which opening is least leading?', 'Walk me through your most recent late delivery.', [('Late deliveries are frustrating, aren’t they?', 'Suggests the emotional answer.'), ('Would a tracking app solve delays?', 'Tests a hypothetical solution.'), ('Do you agree our tracker is useful?', 'Asks for approval of a pitch.')], 'fnd_avoiding_leading_questions', MOM, (1,1,1,2)),
    case('A founder asks a shopkeeper “You would use a stock alert, right?” What is the main interview flaw?', 'The wording suggests agreement and asks about future behaviour.', [('It asks for a specific past event.', 'The question asks about a future action.'), ('It observes an existing workflow.', 'No workflow is observed.'), ('It asks for an example without suggesting an answer.', 'The wording clearly suggests agreement.')], 'fnd_avoiding_leading_questions', MOM, (1,1,2,2)),
    case('A parent mentions missed school notices. Which follow-up is most useful for discovery?', 'What happened the last time you missed one?', [('Would you install our notice app?', 'Asks about a hypothetical solution.'), ('Surely teachers should send more alerts?', 'Suggests the answer.'), ('Is our design better than email?', 'Requests a comparative pitch reaction.')], 'fnd_avoiding_leading_questions', MOM, (1,2,2,2)),
    case('A baker says ordering supplies is difficult. Which follow-up best turns that claim into observable evidence?', 'Describe the last order, including where it took extra time.', [('Would a dashboard make ordering easier?', 'Asks about a hypothetical tool.'), ('Do you hate ordering every week?', 'Supplies a feeling and frequency.'), ('How many other bakers would buy our software?', 'Requests speculation about others.')], 'fnd_avoiding_leading_questions', MOM, (2,2,2,2)),
    case('A founder has already described a proposed product during an interview. What should they do next to reduce pitch bias?', 'Return to a specific recent incident and ask what the person actually did.', [('Ask the person to rate the pitch again.', 'Keeps the discussion on approval of the solution.'), ('Promise a discount for a positive response.', 'Adds an incentive to agree.'), ('Ask whether everyone in their industry would buy it.', 'Solicits a prediction about others.')], 'fnd_avoiding_leading_questions', MOM, (2,2,2,3)),
    case('A freelancer says “I usually chase invoices.” Which question best distinguishes an occasional annoyance from a recurring problem?', 'How many invoices did you chase last month, and what did you do?', [('Would you like automatic payment reminders?', 'Asks about a proposed solution.'), ('Chasing invoices wastes hours, right?', 'Suggests the amount of harm.'), ('Would all freelancers pay to stop chasing?', 'Asks for a market prediction.')], 'fnd_avoiding_leading_questions', MOM, (2,3,2,3)),
    case('During an interview a participant praises a prototype but has not described a relevant experience. What should the founder ask next?', 'Tell me about the last time you encountered this problem without the prototype.', [('Would you recommend our prototype to everyone?', 'Requests a hypothetical recommendation.'), ('Which colour makes you most likely to purchase?', 'Focuses on an imagined purchase.'), ('Can you confirm the prototype solves the problem?', 'Prompts validation without behavioural evidence.')], 'fnd_avoiding_leading_questions', MOM, (2,3,3,3)),
    case('A founder hears that a team missed a deadline and wants evidence of both the problem and its cost. Which follow-up is strongest?', 'What happened on the last missed deadline, what did you do, and what did that cost?', [('Would you pay to avoid deadlines slipping?', 'A future payment claim is not evidence of past cost.'), ('Was the delay very expensive?', 'Suggests an answer without establishing the cost.'), ('Did our proposed feature seem helpful?', 'Returns to an untested solution.')], 'fnd_avoiding_leading_questions', MOM, (3,3,3,3)),
    case('A founder asks a manager about a purchase they did not make; the manager says budget is tight. Which next question best probes actual alternatives?', 'When the issue last occurred, what did your team use and what did it cost?', [('If budget doubled, would you buy our product?', 'Depends on a hypothetical budget.'), ('Doesn’t our product save money?', 'Pitches a benefit.'), ('Would your competitors purchase it?', 'Requests speculation about other companies.')], 'fnd_avoiding_leading_questions', MOM, (3,3,3,4)),
    case('An interviewee reports that their team solved a recurring issue with a spreadsheet. The founder wants to test whether it is a serious opportunity. What next?', 'Ask about the last use, who maintained the sheet, and the time or money spent.', [('Ask whether a new app sounds exciting.', 'Enthusiasm about an idea does not measure current cost.'), ('Conclude a spreadsheet proves no problem exists.', 'An existing workaround may itself be costly.'), ('Tell them the spreadsheet is inefficient.', 'The founder supplies an untested judgment.')], 'fnd_avoiding_leading_questions', MOM, (3,4,3,4)),
    case('A prospective buyer says they want “better reports” but offers only a feature list. Which follow-up is most likely to reveal the underlying job?', 'Ask about the last decision they made with a report and what information was missing.', [('Ask which colour the new report should use.', 'Visual preference does not establish the underlying job.'), ('Ask whether they would use an AI dashboard.', 'Prompts a hypothetical solution preference.'), ('Promise to build each requested feature.', 'Commits to features before understanding the problem.')], 'fnd_avoiding_leading_questions', MOM, (3,4,4,4)),

    # Beachhead selection: evidence includes pain, access and willingness to pay.
    case('A founder can reach local repair shops with frequent costly missed calls; a larger national market has unknown needs. Which beachhead is stronger?', 'Local repair shops with observed missed-call costs.', [('The national market because it is larger.', 'Size alone does not establish a reachable problem.'), ('Both markets as one undifferentiated group.', 'Combining them hides different needs.'), ('Every business with a phone.', 'The group is too broad to validate a common need.')], 'fnd_beachhead_market', BOOK, (1,1,1,1)),
    case('Which proposed first segment is narrow enough to investigate?', 'Independent bakeries in one city that regularly discard unsold stock.', [('Everyone who buys food.', 'The group combines many unrelated needs.'), ('All businesses worldwide.', 'The population is too broad to test one problem.'), ('Anyone who might want an app.', 'Interest in an app is not a defined customer need.')], 'fnd_beachhead_market', BOOK, (1,1,1,2)),
    case('A founder has access to ten small clinics reporting the same costly scheduling problem. Another segment is larger but inaccessible and unstudied. Where should discovery start?', 'The accessible clinics with a shared observed problem.', [('The inaccessible market solely because it is larger.', 'Size does not resolve access or evidence gaps.'), ('Both segments with the same untested pitch.', 'Different segments may have different needs.'), ('Any person who owns a phone.', 'Device ownership is too broad to define the problem.')], 'fnd_beachhead_market', BOOK, (1,1,2,2)),
    case('Which description is too broad for a first beachhead?', 'All organisations that use computers.', [('Small local studios that lose bookings to missed calls.', 'This identifies a specific customer and pain.'), ('Independent cafes in one district with stock waste.', 'This names a specific group and problem.'), ('Solo tutors with repeated unpaid invoices.', 'This identifies a focused group and need.')], 'fnd_beachhead_market', BOOK, (1,2,2,2)),
    case('A team compares city cafes with frequent food waste and reachable owners against national chains with unknown waste and no contacts. Which is the stronger first segment?', 'City cafes: the team can investigate a concrete recurring pain.', [('National chains: their size guarantees adoption.', 'Large size does not establish need or access.'), ('All food businesses: broader scope guarantees learning.', 'A broad group makes the problem harder to isolate.'), ('Neither: access to owners is irrelevant.', 'Access matters for learning and early validation.')], 'fnd_beachhead_market', BOOK, (2,2,2,2)),
    case('Segment A has severe observed pain and existing paid workarounds; segment B is larger but reports no recent problem. Both are reachable. Which is the better initial test?', 'Segment A, because observed pain and spending support a testable need.', [('Segment B, because size alone dominates.', 'A larger segment without evidence of need is less validated.'), ('Both as one segment.', 'Combining them obscures the difference in need.'), ('Segment B, because no problem means no competition.', 'Absence of observed pain is not evidence of demand.')], 'fnd_beachhead_market', BOOK, (2,2,2,3)),
    case('For an invoice tool, tutors report late payments but have little budget; agencies report the same pain, already pay for workarounds, and can be reached through a partner. Which first segment has stronger evidence?', 'Agencies, because pain, existing spending and access align.', [('Tutors, solely because they are individuals.', 'The description does not establish payment capacity for tutors.'), ('Everyone who sends invoices.', 'This combines groups with different constraints.'), ('Agencies solely because they are larger.', 'The rationale should include pain, spending and reachability.')], 'fnd_beachhead_market', BOOK, (2,3,2,3)),
    case('A founder can interview district stores quickly, while a larger enterprise segment requires months of procurement before any contact. Both report stock problems. What is the strongest first validation choice?', 'Interview the district stores first while recording the enterprise access risk.', [('Choose enterprises only because their contracts are larger.', 'Contract size does not remove the access barrier.'), ('Ignore both groups until the product is complete.', 'Early interviews can test the problem before building.'), ('Treat stores and enterprises as identical buyers.', 'Procurement and access differences matter.')], 'fnd_beachhead_market', BOOK, (2,3,3,3)),
    case('Segment A has 200 reachable shops, weekly costly errors and evidence of paid workarounds. Segment B has 5,000 firms but unknown pain and no access. Which decision and rationale best fit a beachhead test?', 'Start with A: its specific pain, spending and access can be validated quickly.', [('Start with B: its size proves willingness to pay.', 'Size does not establish willingness to pay.'), ('Start with B: access is unnecessary for customer discovery.', 'Customer access is needed to test assumptions.'), ('Combine A and B and assume their needs match.', 'The two groups have not been shown to share needs.')], 'fnd_beachhead_market', BOOK, (3,3,3,3)),
    case('Two segments have similar pain and size. A has reachable buyers but no budget evidence; B has buyers using paid workarounds and an interview channel. Which is the stronger initial choice?', 'B, while testing whether the current spend is for the same problem.', [('A, because the team already knows its budget.', 'The description explicitly says its budget is unknown.'), ('B, because any paid tool proves demand for every feature.', 'Existing spending is evidence, not proof for every feature.'), ('Neither, because evidence of spending is irrelevant.', 'Existing spending can inform willingness to pay.')], 'fnd_beachhead_market', BOOK, (3,3,3,4)),
    case('A founder must select one group for a four-week pilot. A is small, reachable and has documented weekly losses; B is large but needs a six-month approval; C has no observed pain. Which is defensible?', 'A, because its pain and access fit the pilot constraint.', [('B, because the longest approval signals the biggest need.', 'Approval duration does not establish severity and exceeds the pilot.'), ('C, because absence of pain ensures easy onboarding.', 'Without observed pain there is little evidence of a problem.'), ('All three, without adapting the pilot.', 'The described access and needs differ materially.')], 'fnd_beachhead_market', BOOK, (3,4,3,4)),
    case('A founder has three candidate segments: reachable independent labs with costly repeat errors, large hospitals without buyer access, and students who like the concept but report no problem. What should be tested first?', 'Independent labs, while checking who can approve and pay for a solution.', [('Students, because positive opinions prove a painful need.', 'Concept approval does not establish an actual problem.'), ('Hospitals, because size removes the access uncertainty.', 'Market size does not provide buyer access.'), ('All health-related users as one segment.', 'That group combines different needs and buying processes.')], 'fnd_beachhead_market', BOOK, (3,4,4,4)),

    # Constraint-based prioritisation; these do not claim RICE decides feasibility.
    case('A team must meet a legal deadline this week. A security fix is required for that deadline; a new theme is popular but optional. What comes first?', 'The required security fix.', [('The theme because it is popular.', 'Popularity does not satisfy the deadline.'), ('Both after the deadline.', 'The required fix would be late.'), ('A new logo before either.', 'The logo does not meet the constraint.')], 'fnd_impact_vs_effort', BOOK, (1,1,1,1)),
    case('A service must work offline for a field pilot. The backlog has offline access and a decorative animation, but capacity allows only one. Which comes first?', 'Offline access, because it is required for the pilot.', [('The animation, because it is visible.', 'Visibility does not satisfy the pilot requirement.'), ('Neither, until after the pilot.', 'The required capability would be unavailable.'), ('The animation, because all features have equal value.', 'The stated constraint makes their value different.')], 'fnd_impact_vs_effort', BOOK, (1,1,2,2)),
    case('A team has five days before an accessibility review. A required keyboard fix takes three days; a requested chart takes four days. Only one fits. What should be scheduled first?', 'The keyboard fix, because it satisfies the review constraint.', [('The chart, because it takes longer.', 'Effort alone does not satisfy the review requirement.'), ('Both, because their total fits five days.', 'Their combined effort exceeds the available time.'), ('The chart, because a request always outranks a requirement.', 'The stated review requirement is a must-have.')], 'fnd_impact_vs_effort', BOOK, (2,2,2,2)),
    case('A pilot requires data export. The export takes two days and a cosmetic redesign takes three; the team has only three days. Which choice respects the must-have?', 'Build export within the three-day capacity.', [('Build the redesign because it uses all capacity.', 'Using all capacity does not meet the must-have.'), ('Build both before the pilot.', 'Their combined effort exceeds capacity.'), ('Delay export until after the pilot.', 'The pilot requires export.')], 'fnd_impact_vs_effort', BOOK, (2,3,2,3)),
    case('An offline pilot requires encrypted storage. Option A provides it in four days; option B offers attractive analytics in two days but no encryption; capacity is five days. What should the team choose?', 'A, then use remaining capacity only if another task fits.', [('B, because it has higher visual impact.', 'It fails the encryption must-have.'), ('A and B, since each task individually fits.', 'Together they exceed the five-day capacity.'), ('B, assuming encryption can be waived without approval.', 'The constraint is stated as mandatory.')], 'fnd_impact_vs_effort', BOOK, (3,3,3,3)),
    case('Before a payment launch, fraud review is mandatory. A review workflow takes four days; an optional marketing page takes two; only five days remain. The marketing request has more votes. What should be built first?', 'The review workflow, because the launch cannot proceed without it.', [('The marketing page, because it has more votes.', 'Votes do not override the mandatory review.'), ('Both, because they are the two most requested.', 'Six days of work exceeds five days.'), ('The marketing page and launch without review.', 'This violates the launch constraint.')], 'fnd_impact_vs_effort', BOOK, (3,3,3,4)),

    # Problem framing: describe the user, situation and observable difficulty.
    case('Which is the strongest problem statement for customer discovery?', 'Independent tutors spend time chasing overdue invoices after lessons.', [('We need an invoice app.', 'This prescribes a solution without a user problem.'), ('Our product should use artificial intelligence.', 'A technology choice is not a user problem.'), ('Everyone needs better software.', 'The user and difficulty are unspecified.')], 'fnd_problem_statements', BOOK, (1,1,1,1)),
    case('Which statement describes a user problem instead of prescribing a product?', 'Cafe owners discard unsold food when demand is hard to predict.', [('Build a prediction dashboard.', 'This specifies a solution.'), ('Add a forecasting button.', 'A feature is not the underlying problem.'), ('Use machine learning everywhere.', 'This names technology rather than a user difficulty.')], 'fnd_problem_statements', BOOK, (1,1,1,2)),
    case('A team says “We need a mobile app.” What is the best reframing?', 'Identify who is struggling, with what task, and in which situation.', [('Select a framework before speaking to users.', 'Technology does not establish the problem.'), ('Assume all people need mobile access.', 'The user group and need remain untested.'), ('Replace “app” with “platform”.', 'Changing the solution label does not describe a problem.')], 'fnd_problem_statements', BOOK, (1,1,2,2)),
    case('Which statement is easiest to investigate with users?', 'Local repair shops miss customer calls while technicians are on jobs.', [('Our interface needs to be delightful.', 'The affected user problem is not specified.'), ('The market wants innovation.', 'The claim lacks a defined user and observable situation.'), ('We should add a chatbot.', 'This is a proposed solution.')], 'fnd_problem_statements', BOOK, (1,2,2,2)),
    case('A founder proposes “Teachers need a dashboard to see attendance.” Which rewrite keeps the problem open to multiple solutions?', 'Teachers spend time reconciling attendance records from different sources.', [('Teachers need our dashboard immediately.', 'This repeats the proposed solution.'), ('Build an attendance dashboard with charts.', 'This specifies an implementation.'), ('Schools should be more innovative.', 'This omits a concrete user difficulty.')], 'fnd_problem_statements', BOOK, (2,2,2,2)),
    case('A founder wants to test a claim about appointment reminders. Which statement includes a user, situation and observable outcome?', 'Small clinics lose appointment slots when patients miss reminders.', [('Patients need our reminder app.', 'This assumes a specific solution.'), ('Healthcare is inefficient.', 'The scope and observable difficulty are too broad.'), ('Build automated messages.', 'This states an intervention rather than a problem.')], 'fnd_problem_statements', BOOK, (2,2,2,3)),
    case('Which statement avoids embedding the proposed solution while retaining a testable context?', 'Warehouse staff re-enter delivery details from paper forms at shift change.', [('Warehouse staff need our scanning app.', 'The wording prescribes the tool.'), ('Warehouses need modern technology.', 'The user action and difficulty are unspecified.'), ('Automate all paperwork.', 'This is a broad solution directive.')], 'fnd_problem_statements', BOOK, (2,3,2,3)),
    case('A draft says “Everyone wastes time because there is no marketplace.” Which revision is more useful for discovery?', 'Independent growers spend time finding reliable buyers after harvest.', [('Everyone needs our marketplace.', 'The user is too broad and the solution is assumed.'), ('Growers need a marketplace immediately.', 'This still assumes the marketplace is the answer.'), ('Trade is inefficient.', 'The user and specific task remain unclear.')], 'fnd_problem_statements', BOOK, (2,3,3,3)),
    case('Interviewees describe missing handoffs between shifts; a founder writes “Staff need a messaging app.” Which problem framing best preserves the evidence without assuming the remedy?', 'Shift workers lose task context when unfinished work is handed over.', [('Staff need a messaging app for every shift.', 'It embeds a particular solution.'), ('Managers need more innovation.', 'It does not describe the observed handoff difficulty.'), ('The app needs better notifications.', 'This assumes an app and a feature before defining the problem.')], 'fnd_problem_statements', BOOK, (3,3,3,3)),
    case('A team observes late invoices in several interviews, but does not know whether payment reminders are the cause. Which statement handles that uncertainty best?', 'Freelancers report late invoice payments; investigate when and why they occur.', [('Freelancers need automated reminders.', 'This assumes the cause and solution.'), ('Reminders always prevent late payment.', 'The interviews have not established causality.'), ('All customers refuse to pay on time.', 'The claim generalises beyond the evidence.')], 'fnd_problem_statements', BOOK, (3,3,3,4)),
    case('A team observed some shop owners manually count stock weekly, but has no evidence that all owners lose money doing so. Which problem statement is strongest?', 'Some shop owners spend time manually counting stock during weekly inventory checks.', [('Every shop loses money because it lacks our app.', 'This generalises and assumes a cause and solution.'), ('Shop owners need AI forecasts.', 'A specific technology is not the observed problem.'), ('Inventory is broken everywhere.', 'The scope and observable difficulty are vague.')], 'fnd_problem_statements', BOOK, (3,4,3,4)),
    case('A pilot found nurses often search across two systems for discharge information. A teammate proposes an integrated portal. Which statement best guides further testing?', 'Nurses spend time finding discharge information across two systems during handoff.', [('Nurses need an integrated portal.', 'This commits to the proposed solution.'), ('The portal should have a search bar.', 'This specifies a feature before validating the problem.'), ('All hospital software is unusable.', 'The claim overgeneralises beyond the observed workflow.')], 'fnd_problem_statements', BOOK, (3,4,4,4)),
]


def rice_case(scenario, rows, parts):
    scores = [Fraction(reach * impact * confidence, 100 * effort)
              for _, reach, impact, confidence, effort in rows]
    winner = max(range(len(rows)), key=scores.__getitem__)
    assert scores.count(scores[winner]) == 1
    choices = [(rows[winner][0], '')] + [
        (row[0], 'Its RICE score is lower than the highest score.')
        for i, row in enumerate(rows) if i != winner]
    choices.append(('All three are tied', 'The computed scores are not all equal.'))
    details = '; '.join(f'{name}: reach {reach}, impact {impact}, confidence {confidence}%, effort {effort}'
                        for name, reach, impact, confidence, effort in rows)
    question = (f'{scenario} Using RICE = reach × impact × confidence / effort, '
                f'which initiative has the highest score? {details}.')
    return case(question, choices[0][0], choices[1:], 'fnd_prioritising_rice', RICE, parts, rows)


# The reach, impact, confidence percentage and effort are hand-authored.
ITEMS += [
    rice_case('A delivery team compares three improvements.',
              [('A', 100, 2, 100, 10), ('B', 80, 1, 100, 10), ('C', 60, 1, 50, 10)], (1,1,1,1)),
    rice_case('A booking team can build one initiative first.',
              [('A', 40, 2, 100, 10), ('B', 60, 2, 100, 10), ('C', 30, 1, 100, 10)], (1,1,2,2)),
    rice_case('A payment team compares estimates with different confidence levels.',
              [('A', 100, 3, 20, 10), ('B', 60, 2, 80, 10), ('C', 80, 1, 100, 10)], (2,2,2,2)),
    rice_case('A stock-planning team compares options with different effort and confidence.',
              [('A', 120, 2, 50, 10), ('B', 90, 3, 80, 20), ('C', 80, 2, 75, 8)], (2,3,2,3)),
    rice_case('A support team has competing requests; reach, impact, confidence and effort all vary.',
              [('A', 100, 3, 40, 12), ('B', 80, 2, 90, 8), ('C', 150, 1, 60, 10)], (3,3,3,3)),
    rice_case('A scheduling team must choose among three initiatives with different uncertainty and effort.',
              [('A', 200, 2, 50, 20), ('B', 120, 3, 80, 12), ('C', 160, 2, 75, 16)], (3,4,3,4)),
]


def independent_winner(rows):
    """Compare integer cross-products rather than dividing into RICE scores."""
    best = rows[0]
    for row in rows[1:]:
        if row[1] * row[2] * row[3] * best[4] > best[1] * best[2] * best[3] * row[4]:
            best = row
    return best[0]


def generate(seed=0):
    rng = Random(seed)
    offset = rng.randrange(4)
    items = []
    for number, entry in enumerate(ITEMS):
        choices = list(entry['choices'])
        if entry['rice'] and independent_winner(entry['rice']) != choices[0][0]:
            continue
        correct = choices.pop(0)
        rng.shuffle(choices)
        key = (offset + len(items)) % 4
        choices.insert(key, correct)
        concepts, length, insight, calculation = entry['parts']
        parts = dict(concepts=concepts, length=length, insight=insight, calculation=calculation)
        if entry['rice']:
            scores = [f'{name}: {Fraction(reach*impact*confidence, 100*effort)}'
                      for name, reach, impact, confidence, effort in entry['rice']]
            solution = 'RICE scores are ' + ', '.join(scores) + f'; {correct[0]} is highest.'
        else:
            solution = f"{correct[0]} {entry['source']['anchor']}"
        items.append(dict(id=f'g_founder_mcq_{number+1:04d}', family='founder_mcq',
                          format='mcq', question_text=entry['question'],
                          options=[text for text, _ in choices], answer='ABCD'[key],
                          distractor_reasons=[reason for _, reason in choices], solution=solution,
                          tests=[dict(skill=entry['skill'], w=1.0)], source=entry['source'],
                          difficulty_parts=parts, difficulty_raw=sum(parts.values()),
                          checked_by='anchor+code' if entry['rice'] else 'anchor'))
    return items


if __name__ == '__main__':
    write_items('founder_mcq', generate())
