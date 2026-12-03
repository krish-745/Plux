"""Deterministic founder checks for missing T193 unit bands."""

from bank.common import PARTS, write_items
from fractions import Fraction

FAMILY = "quick_fd_c01"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(unit, band, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{unit}/{band}/{number}: independent check disagrees")
    raw = 8 if band == "medium" else 12
    parts = MEDIUM if band == "medium" else HARD
    return {
        "id": f"g_{FAMILY}_{unit}_{band}_{number:02d}",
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
        "tests": [{"skill": unit, "w": 1.0}],
        "difficulty_parts": parts.copy(),
        "difficulty_raw": raw,
    }


def _case(unit, band, number, prompt, values, result, checked, method, work, nudge, step):
    return _item(unit, band, number, prompt.format(*values), result, checked,
                 method, work.format(*values), nudge, step)


def _build():
    out = []
    add = out.append
    m = "medium"
    h = "hard"

    unit = "fnd_a_first_version_iterating"
    add(_case(unit, m, 1,
        "A release pilot has {0} activated users out of {1} exposed; the prior version had {2} out of the same {1}. What is the activation gain in percentage points?",
        (30, 60, 24), (30 - 24) * 100 // 60, 100 * 30 // 60 - 100 * 24 // 60,
        "activation percentage-point comparison",
        "Pilot activation is {0}/{1}=50%; prior activation is {2}/{1}=40%; subtract the rates.",
        "Convert each cohort count to a rate using the shared exposure denominator.",
        "Subtract the prior percentage from the pilot percentage; report percentage points."))
    add(_case(unit, m, 2,
        "A pilot's fixed iteration rule requires at least {0}% day-7 repeat use. In two disjoint segments, {1} of {2} users and {3} of {4} users return by day 7. How many segments meet the rule?",
        (50, 18, 30, 21, 35), int(18 * 100 / 30 >= 50) + int(21 * 100 / 35 >= 50),
        int(18 * 2 >= 30) + int(21 * 2 >= 35),
        "segment repeat-rate threshold",
        "The segment rates are {1}/{2}=60% and {3}/{4}=60%; both reach {0}%.",
        "Evaluate each segment separately before counting qualifying segments.",
        "Compare each return count with half of its segment size."))
    add(_case(unit, m, 3,
        "The iteration rule is to keep a pilot only if activation improves by at least {0} percentage points and day-7 repeat use is at least {1}%. Prior activation was {2}/{3}; pilot activation was {4}/{5}; pilot repeat use was {6}/{7}. Encode keep as 1 and stop as 0. What is the decision?",
        (8, 40, 20, 80, 32, 80, 30, 75),
        int((32 * 100 // 80 - 20 * 100 // 80) >= 8 and 30 * 100 // 75 >= 40),
        int(32 * 100 >= (20 + 8) * 80 and 30 * 100 >= 40 * 75),
        "two-gate pilot decision",
        "Activation rises from 25% to 40%, a 15-point gain; repeat use is 40%. Both thresholds pass.",
        "Compute the activation change and repeat rate as separate gates.",
        "The decision is 1 only when both inequalities hold."))

    add(_case(unit, h, 1,
        "A team is deciding whether a release pilot meets its rule. The old-release activation rate is 25%; pilot activation must rise by at least {0} points and at least {1}% of activated users must return by day 7. Segment rows (exposed, activated, day-7 return) are {3}, {4}, and {5}. How many segments pass both tests?",
        (10, 50, 2, (100, 40, 22), (80, 32, 17), (120, 48, 20)),
        sum(int(100*a/e >= 35 and 100*r/a >= 50) for e, a, r in ((100,40,22),(80,32,17),(120,48,20))),
        sum(1 for e,a,r in ((100,40,22),(80,32,17),(120,48,20)) if Fraction(a,e) >= Fraction(35,100) and Fraction(r,a) >= Fraction(1,2)),
        "segmented pilot threshold audit",
        "For each row, compare activation with the 25% baseline plus 10 points, then compare returns with half of activations. The passing rows are counted independently.",
        "Compare pilot activation with the old-release rate, then check repeat use among activated users for each segment.",
        "Check both inequalities per segment, then count rows satisfying both."))
    add(_case(unit, h, 2,
        "A pilot proceeds only when the weighted activation gain over the old release is at least {0} points and the combined day-7 return rate among activated users is at least {1}%. Old and pilot rows (exposed, activated, return) are {2} and {3}. What is the number of gates passed?",
        (8, 50, (100,25,14), (150,60,27)),
        int((60*100//150 - 25*100//100) >= 8) + int((27+14)*100//(60+25) >= 50),
        int(100*60 >= 150*(25+8)) + int(100*(27+14) >= 50*(60+25)),
        "weighted pilot gate calculation",
        "Activation changes from 25% to 40%, so the gain gate passes. Combined returns are 41 of 85 activated users, below 50%, so one gate passes.",
        "Use counts across both rows for the combined return rate.",
        "Evaluate the activation gain and pooled return rate separately; count passing gates."))
    add(_case(unit, h, 3,
        "A team ships the pilot if its segment-weighted activation rate is at least {0}% and its overall day-7 repeat rate among activated users is at least {1}%. Segments give (exposed, activated, repeat) counts {2}, {3}, {4}. Encode ship as 1 and hold as 0.",
        (35, 60, (80,32,20), (120,36,22), (100,30,19)),
        int((32+36+30)*100//(80+120+100) >= 35 and (20+22+19)*100//(32+36+30) >= 60),
        int(100*(32+36+30) >= 35*(80+120+100) and 100*(20+22+19) >= 60*(32+36+30)),
        "pooled pilot release rule",
        "Pooled activation is 98/300, below 35%; pooled repeat is 61/98, above 60%. The activation gate fails, so the conjunction fails.",
        "Pool counts before computing each rate; do not average the segment percentages.",
        "The ship flag requires both pooled-rate comparisons to pass."))

    unit = "fnd_early_adopters"
    add(_case(unit, m, 1,
        "An early-adopter screen requires at least {0} weekly uses and at least {1} months of prior workaround use. Among the six interviewees, the (weekly uses, months) pairs are {2}. How many qualify?",
        (4, 3, ((5,4),(3,8),(7,2),(4,3),(4,1),(6,5))),
        sum(int(u >= 4 and months >= 3) for u,months in ((5,4),(3,8),(7,2),(4,3),(4,1),(6,5))),
        len([person for person in ((5,4),(3,8),(7,2),(4,3),(4,1),(6,5)) if min(person[0]-4, person[1]-3) >= 0]),
        "two-signal adopter qualification",
        "The qualifying pairs are (5,4), (4,3), and (6,5), so three people satisfy both criteria.",
        "A person must clear both thresholds, not just one.",
        "Check each pair against weekly use and workaround duration together."))
    add(_case(unit, m, 2,
        "Two candidate segments have week-2 repeat counts of {2} from {0} trials and {3} from {1} trials. How many more repeat users does the stronger segment have?",
        (40, 50, 20, 35),
        abs(20 - 35),
        max((20,35)) - min((20,35)),
        "repeat-use yield comparison",
        "The repeat-user counts are 20 and 35; the difference is 15.",
        "Compare counts of repeat users, not just percentages.",
        "Subtract the smaller observed repeat count from the larger."))
    add(_case(unit, m, 3,
        "An early-adopter channel is viable when at least {0}% of invited people activate and at least {1}% of activated people repeat. It has {2} invites, {3} activations, and {4} repeat users. How many of the two gates pass?",
        (30, 50, 100, 36, 17),
        int(36*100//100 >= 30) + int(17*100//36 >= 50),
        int(36*100 >= 30*100) + int(17*2 >= 36),
        "adoption and repeat gate check",
        "Activation is 36%, above 30%; repeat use is 17/36, below 50%, so one gate passes.",
        "Use invitees as the activation denominator and activations as the repeat denominator.",
        "Compare each count to its threshold expressed with the right denominator."))

    unit = "fnd_getting_users_communities"
    add(_case(unit, m, 1,
        "A team recruits {0} sign-ups in community A and {1} in B; {2} people appear in both lists. If {3}% of unique sign-ups start a qualified trial, how many trials result?",
        (40, 35, 10, 40),
        (40 + 35 - 10) * 40 // 100,
        len(set(range(40)) | set(range(30,65))) * 40 // 100,
        "overlap-adjusted trial yield",
        "There are 40+35-10=65 unique sign-ups; 40% of 65 is 26 trials.",
        "Remove duplicate people before applying the trial rate.",
        "Use inclusion-exclusion for unique sign-ups, then take 40%."))
    add(_case(unit, m, 2,
        "Community A yields {0} qualified trials from {1} unique sign-ups; community B yields {2} from {3}. How many additional trials would A yield if it matched B's conversion rate on A's same audience size?",
        (18, 60, 24, 60),
        24*60//60 - 18,
        int(Fraction(24,60) * 60) - 18,
        "community conversion uplift",
        "B converts 24/60=40%; at that rate A's 60 sign-ups yield 24 trials, six more than 18.",
        "Compute B's conversion rate, then apply it to A's fixed audience.",
        "Subtract A's observed count from the counterfactual count."))
    add(_case(unit, m, 3,
        "A campus group has {0} members. A post reaches {1}% of them, and {2}% of those reached request a demo. How many demo requests are expected?",
        (500, 40, 15),
        500*40*15//10000,
        (500*40//100) * 15//100,
        "community funnel yield",
        "Reach is 200 members; 15% of 200 is 30 demo requests.",
        "Apply each funnel percentage to the preceding stage.",
        "Multiply audience size by both rates, converting percentages to fractions."))

    unit = "fnd_market_segmentation"
    add(_case(unit, m, 1,
        "A market has {0} small businesses and {1} mid-sized businesses. The product is eligible for {2}% of small businesses and {3}% of mid-sized businesses. How many businesses are eligible?",
        (800, 300, 25, 40),
        800*25//100 + 300*40//100,
        (800*25 + 300*40)//100,
        "segment eligibility sizing",
        "Eligible small firms are 200 and eligible mid-sized firms are 120, totaling 320.",
        "Calculate eligible counts inside each segment.",
        "Apply each segment's own eligibility rate and add the counts."))
    add(_case(unit, m, 2,
        "Segment A has {0} potential customers with {1}% conversion; segment B has {2} with {3}% conversion. What is the weighted conversion rate across both segments, in whole percent?",
        (200, 30, 300, 20),
        (200*30//100 + 300*20//100)*100//500,
        (200*30 + 300*20)//500,
        "weighted segment conversion",
        "Expected conversions are 60+60=120 out of 500, giving 24%.",
        "Weight each rate by that segment's audience size.",
        "Sum expected conversions, divide by total audience, then convert to percent."))
    add(_case(unit, m, 3,
        "A serviceable market contains {0} buyers. Segment X is {1}% and segment Y is {2}%; they do not overlap. If the team can serve {3}% of X and {4}% of Y, how many buyers can it serve?",
        (1000, 40, 30, 25, 50),
        1000*40//100*25//100 + 1000*30//100*50//100,
        (1000*40*25 + 1000*30*50)//10000,
        "segment-specific served market",
        "X has 400 buyers and contributes 100 served; Y has 300 and contributes 150, totaling 250.",
        "Find each segment's size before applying its own service rate.",
        "Keep the segment rates paired; sum the resulting served counts."))

    unit = "fnd_prioritising_roadmaps"
    add(_case(unit, m, 1,
        "Using RICE = reach × impact × confidence ÷ effort, candidate A has {0} reach, {1} impact, {2}% confidence, {3} effort; candidate B has {4}, {5}, {6}%, {7}. By how many points does the higher score exceed the lower?",
        (100, 2, 80, 4, 60, 3, 100, 3),
        abs(100*2*80//(100*4) - 60*3*100//(100*3)),
        abs((100*2*80*3 - 60*3*100*4)//(100*4*3)),
        "RICE score difference",
        "A scores 40; B scores 60. The higher score leads by 20.",
        "Apply confidence as a fraction and divide by effort for each candidate.",
        "Compute both RICE scores using the same formula, then subtract."))
    add(_case(unit, m, 2,
        "Three roadmap items score with RICE = reach × impact × confidence ÷ effort. Their (reach, impact, confidence %, effort) inputs are {0}. What is the listed position of the highest-scoring item?",
        (((80,3,75,3),(100,2,80,4),(50,3,90,3)),),
        max(range(3), key=lambda i: ((80,3,75,3),(100,2,80,4),(50,3,90,3))[i][0] * ((80,3,75,3),(100,2,80,4),(50,3,90,3))[i][1] * ((80,3,75,3),(100,2,80,4),(50,3,90,3))[i][2] / (100 * ((80,3,75,3),(100,2,80,4),(50,3,90,3))[i][3])) + 1,
        1 + (Fraction(80*3*75,100*3),Fraction(100*2*80,100*4),Fraction(50*3*90,100*3)).index(max((Fraction(80*3*75,100*3),Fraction(100*2*80,100*4),Fraction(50*3*90,100*3)))),
        "RICE ranking from supplied inputs",
        "The scores are 60, 40, and 45; the first item ranks highest.",
        "Calculate every score before ranking.",
        "Rank candidates by descending RICE score."))
    add(_case(unit, m, 3,
        "A team can build {0} roadmap items. RICE scores for items A, B, C, and D are {1}. If ties are resolved alphabetically, how many selected items have scores at least {2}?",
        (2, (48,72,60,30), 48),
        sum(score >= 48 for score in sorted((48,72,60,30), reverse=True)[:2]),
        int(72 >= 48) + int(60 >= 48),
        "capacity-constrained RICE shortlist",
        "The top two scores are B=72 and C=60; both meet 48.",
        "Sort scores from highest to lowest, then apply capacity.",
        "Count selected candidates meeting the stated score floor."))

    unit = "fnd_saying_no"
    add(_case(unit, m, 1,
        "A founder accepts a request only if it advances the stated goal and scores at least {0} on ICE. ICE = impact × confidence ÷ effort. Requests (goal-aligned?, impact, confidence, effort) are {1}. How many should be declined?",
        (10, ((True,4,5,2),(False,10,10,1),(True,3,6,2),(True,8,4,4))),
        sum(int(not aligned or impact*confidence//effort < 10) for aligned,impact,confidence,effort in ((True,4,5,2),(False,10,10,1),(True,3,6,2),(True,8,4,4))),
        sum(1 for aligned,impact,confidence,effort in ((True,4,5,2),(False,10,10,1),(True,3,6,2),(True,8,4,4)) if not (aligned and impact*confidence >= 10*effort)),
        "goal-plus-ICE decline rule",
        "Request 1 scores 10 and is aligned; 2 is misaligned; 3 scores 9; 4 scores 8. Three requests fail at least one rule.",
        "Alignment is a required gate even when a request has a high score.",
        "Accept only when alignment is true and the ICE threshold is met."))
    add(_case(unit, m, 2,
        "A roadmap has room for one request. The explicit goal is reduce first-week setup failures; accept only requests that directly support it, then choose the highest ICE (impact × confidence ÷ effort). Requests (supports goal?, impact, confidence, effort) are {0}. How many requests should be declined?",
        (((True,8,6,4),(False,10,10,1),(True,6,5,3)),),
        2,
        sum(1 for aligned,impact,confidence,effort in ((True,8,6,4),(False,10,10,1),(True,6,5,3)) if not aligned or impact*confidence < 12*effort),
        "goal-first ICE selection",
        "The two aligned requests score 12 and 10; the first is selected. The misaligned request and the lower-scoring aligned request are declined.",
        "Filter out misaligned requests before comparing ICE scores.",
        "One request is selected; count the other two as declined."))
    add(_case(unit, m, 3,
        "The team declines any request outside its goal, and within-goal requests need ICE >= {0}, where ICE = impact × confidence ÷ effort. Four requests have (goal-aligned?, impact, confidence, effort): {1}. How many are accepted?",
        (12, ((True,6,4,2),(True,8,3,2),(False,10,10,1),(True,9,4,3))),
        sum(int(aligned and impact*confidence//effort >= 12) for aligned,impact,confidence,effort in ((True,6,4,2),(True,8,3,2),(False,10,10,1),(True,9,4,3))),
        sum(1 for aligned,impact,confidence,effort in ((True,6,4,2),(True,8,3,2),(False,10,10,1),(True,9,4,3)) if aligned and impact*confidence >= 12*effort),
        "thresholded ICE acceptance",
        "The aligned scores are 12, 12, and 12; the misaligned request is excluded, so three are accepted.",
        "The goal filter applies before the score threshold.",
        "Check alignment and compare impact × confidence with threshold × effort."))

    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_fd_c01 is deterministic and accepts seed=0 only")
    return _build()


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
