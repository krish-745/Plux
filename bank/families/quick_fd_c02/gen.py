"""Deterministic numeric founder checks for missing T193 bands."""

from fractions import Fraction

from bank.common import PARTS, write_items

FAMILY = "quick_fd_c02"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def item(skill, index, raw, prompt, answer, check, method, working, nudge, step):
    if answer != check or int(answer) != answer:
        raise ValueError(f"{skill}/{raw}/{index}: independent check disagrees")
    answer = int(answer)
    parts = MEDIUM if raw == 8 else HARD
    return {
        "id": f"g_{FAMILY}_{skill}_{raw}_{index:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": str(answer), "answer_value": float(answer),
        "tolerance": 0, "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(check)},
        "solution": f"{working} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts.copy(), "difficulty_raw": raw,
    }


def onboarding():
    skill = "fnd_doing_things_that_don_t_scale"
    # (metric, manual invited/completed/retained, self-serve invited/completed/retained)
    rows = [
        ("completion", (60,42,21), (80,48,24)),
        ("retention among onboarding completers", (45,36,27), (60,45,27)),
        ("retained users per invited user", (90,36,27), (120,42,24)),
    ]
    out=[]
    for i,(metric,m,s) in enumerate(rows,1):
        mn,md,sn,sd = ((m[1],m[0],s[1],s[0]) if metric=="completion" else
                       (m[2],m[1],s[2],s[1]) if metric.startswith("retention") else
                       (m[2],m[0],s[2],s[0]))
        answer = Fraction(100 * mn, md) - Fraction(100 * sn, sd)
        # Cross multiplication is the independent exact ratio comparison.
        check = Fraction(100 * (mn * sd - sn * md), md * sd)
        prompt=(f"Compare manual-onboarding and self-serve cohorts on {metric}. Manual (invited, completed, retained)={m}; "
                f"self-serve (invited, completed, retained)={s}. How many percentage points higher is the manual rate?")
        out.append(item(skill,i,8,prompt,answer,check,"cohort rate and cross-product comparison",
                        f"The requested rates are {100*mn/md:.0f}% and {100*sn/sd:.0f}%; subtract self-serve from manual.",
                        "Select the numerator and denominator that match the requested cohort metric.",
                        "Compute each cohort rate, then take manual minus self-serve."))
    return out


def mvp():
    skill="fnd_mvp_types_landing_page_concierge_wizard_of_oz"
    # Medium cases compare a matched conversion signal; hard cases classify formats, then analyze a different metric.
    rows=[("landing-page demand test",(180,27),(40,22)),("concierge delivery pilot",(240,36),(50,30)),
          ("Wizard-of-Oz prototype",(200,30),(48,36))]
    out=[]
    for i,(context,landing,woz) in enumerate(rows,1):
        lv,ls=landing; wv,ws=woz
        answer = Fraction(100 * ws, wv) - Fraction(100 * ls, lv)
        check = Fraction(100 * (ws * lv - ls * wv), wv * lv)
        prompt=(f"In a {context}, the team tests the same refundable deposit across two versions. "
                f"A landing page collects {ls} deposits from {lv} visitors; a Wizard-of-Oz test collects "
                f"{ws} deposits from {wv} visitors. What is the Wizard-of-Oz deposit rate advantage in percentage points?")
        out.append(item(skill,i,8,prompt,answer,check,"matched-signal conversion and cross-product check",
                        f"Rates are {100*ws/wv:.0f}% for Wizard-of-Oz and {100*ls/lv:.0f}% for the landing page.",
                        "Compare the same success event in both MVP formats.",
                        "Divide deposits by visitors for each format, then subtract the rates."))
    hard = [
        ("Among the three trials (service delivered, customer knows a person fulfilled it, reported completed jobs, invalid jobs among those reported), count the valid jobs in concierge trials: [(yes, yes, 18, 2), (yes, no, 24, 3), (no, no, 0, 0)].",
         [(True,True,18,2),(True,False,24,3),(False,False,0,0)], "concierge valid-job filtering"),
        ("For these trials (service delivered, customer is told fulfillment is manual, visitors, reported completions, invalid completions), what is the Wizard-of-Oz valid completion rate as a percent? [(yes, no, 80, 50, 2), (yes, yes, 40, 20, 1), (no, no, 100, 35, 0)].",
         [(True,False,80,50,2),(True,True,40,20,1),(False,False,100,35,0)], "Wizard-of-Oz valid conversion rate"),
        ("A team compares repeat use among enrolled customers. For each trial the fields are (service delivered, customer knows fulfillment is manual, enrolled, returned): [(yes, yes, 40, 26), (yes, no, 60, 30), (no, no, 50, 20)]. By how many percentage points does concierge repeat use exceed Wizard-of-Oz repeat use?",
         [(True,True,40,26),(True,False,60,30),(False,False,50,20)], "concierge versus Wizard-of-Oz repeat-use comparison"),
    ]
    def format_of(delivered, transparent):
        if not delivered: return "landing"
        return "concierge" if transparent else "woz"
    for offset,(prompt,records,method) in enumerate(hard,1):
        if offset==1:
            selected=[r for r in records if format_of(r[0],r[1])=="concierge"]
            answer=sum(jobs-invalid for _,_,jobs,invalid in selected)
            check=sum(r[2]-r[3] for r in records if r[0] and r[1])
            working = "Only the first trial delivers the service with visible manual fulfillment. Subtract 2 invalid jobs from 18 reported completions."
        elif offset==2:
            trial=next(r for r in records if format_of(r[0],r[1])=="woz")
            answer = 100 * Fraction(trial[3] - trial[4], trial[2])
            trial2=next(r for r in records if r[0] and not r[1])
            check = Fraction(100 * trial2[3], trial2[2]) - Fraction(100 * trial2[4], trial2[2])
            working = "The first trial delivers the service with hidden manual fulfillment. Its valid completion rate is (50 − 2)/80 = 60%."
        else:
            c=next(r for r in records if format_of(r[0],r[1])=="concierge")
            w=next(r for r in records if format_of(r[0],r[1])=="woz")
            answer = 100 * (Fraction(c[3], c[2]) - Fraction(w[3], w[2]))
            c2=next(r for r in records if r[0] and r[1]); w2=next(r for r in records if r[0] and not r[1])
            check = Fraction(100 * (c2[3] * w2[2] - w2[3] * c2[2]), c2[2] * w2[2])
            working = "The first trial is concierge and the second is Wizard-of-Oz. Their repeat rates are 26/40 = 65% and 30/60 = 50%."
        out.append(item(skill,offset+3,12,prompt,answer,check,method,
                        working,
                        "A landing page does not deliver the service; concierge service is visibly manual; Wizard-of-Oz hides manual fulfillment.",
                        "Filter records by format before removing invalid jobs or calculating the requested rate."))
    return out


def pain():
    skill="fnd_pain_vs_nice_to_have"
    # Profile tuples: occurrences/month, workaround hours/month, workaround dollars/month.
    rows=[("count",[(5,5,0),(2,9,80),(4,2,0),(3,1,65),(3,4,20)],8),
          ("total qualifying workaround hours",[(6,3,0),(4,2,75),(2,12,100),(3,1,80),(5,5,0)],8),
          ("count",[(8,1,70),(3,4,0),(2,10,100),(4,2,65),(3,6,0),(6,0,90)],8),
          ("count",[(7,4,0),(3,0,60),(2,10,100),(4,3,0),(5,5,0),(3,2,60)],12),
          ("total qualifying workaround hours",[(9,2,65),(4,6,0),(3,1,70),(2,12,80),(6,4,0),(3,5,0)],12),
          ("count",[(3,4,0),(3,0,60),(2,8,100),(5,3,0),(7,2,80),(4,4,20),(1,12,120)],12)]
    out=[]
    for i,(measure,profiles,raw) in enumerate(rows,1):
        # Pain: >=3 monthly occurrences AND (>=4 hours OR >=$60).
        selected=[p for p in profiles if p[0]>=3 and (p[1]>=4 or p[2]>=60)]
        answer=sum(p[1] for p in selected) if "hours" in measure else len(selected)
        freq={j for j,p in enumerate(profiles) if p[0]>=3}
        burden={j for j,p in enumerate(profiles) if p[1]>=4}|{j for j,p in enumerate(profiles) if p[2]>=60}
        idx=freq & burden
        check=sum(profiles[j][1] for j in idx) if "hours" in measure else len(idx)
        prompt=("Apply this behavior-based pain rule: (an issue happened at least 3 times in 30 days) AND "
                "(its workaround costs at least 4 hours OR at least $60 monthly). Profiles (occurrences, hours, dollars): "
                f"{profiles}. Find the {measure}.")
        out.append(item(skill,i,raw,prompt,answer,check,"frequency and burden set intersection",
                        f"The qualifying profiles are {selected}; apply the requested measure to those profiles.",
                        "Apply the frequency gate before the alternative effort-or-spend burden gates.",
                        "Intersect the frequent issues with issues that meet either burden threshold."))
    return out


def fit():
    skill="fnd_problem_solution_fit"
    rows=[([(40,60),(30,70),(50,40)],8), ([(25,80),(45,40),(60,60),(35,70)],8),
          ([(55,60),(40,40),(70,50),(50,30),(45,55)],8)]
    out=[]
    for i,(groups,raw) in enumerate(rows,1):
        answer=sum(c>=40 and r>=50 for c,r in groups)
        conversion={j for j,(c,r) in enumerate(groups) if c>=40}
        repeat={j for j,(c,r) in enumerate(groups) if r>=50}
        check=len(conversion&repeat)
        prompt=("Fit requires at least 40% of a target segment to convert and at least 50% of converters to return. "
                f"Measured (conversion %, repeat use among converters %): {groups}. How many segments pass both gates?")
        out.append(item(skill,i,raw,prompt,answer,check,"two-gate segment intersection",
                        f"{answer} segment(s) meet both the conversion and repeat-use thresholds.",
                        "Check conversion first, then returning behavior among converters.",
                        "Count only segments in both threshold groups."))
    hard=[
        # (leads, converters, repeat users); compute both conditional rates before gating.
        ("A team requires at least 40% conversion and at least 50% repeat use among converters. Segment data (leads, converted, repeat users among converters): [(80, 40, 24), (60, 24, 18), (100, 55, 22), (50, 25, 15)]. How many segments meet both fit gates?",
         [(80,40,24),(60,24,18),(100,55,22),(50,25,15)], "derive both rates then apply fit gates"),
        ("Four segments have data (leads, converted, repeat users): [(100, 50, 35), (80, 48, 30), (60, 30, 24), (120, 60, 42)]. Among segments with conversion of at least 40%, find the percentage-point gap between the highest repeat-use rate and that segment's conversion rate.",
         [(100,50,35),(80,48,30),(60,30,24),(120,60,42)], "select highest repeat rate among conversion-qualified segments"),
        ("Fit is defined as conversion of at least 40% and repeat use of at least 50% among converters. Across segments (leads, converted, repeat users among converters): [(100,60,36), (80,32,24), (120,60,30), (50,25,20), (90,36,20)], how many repeat users are in fit-qualified segments?",
         [(100,60,36),(80,32,24),(120,60,30),(50,25,20),(90,36,20)], "derive conversion and conditional repeat rates before summing fit-segment users"),
    ]
    for n,(prompt,groups,method) in enumerate(hard,4):
        rates = [(Fraction(100 * c, leads), Fraction(100 * repeat, c)) for leads, c, repeat in groups]
        if n==4:
            answer=sum(conv>=40 and repeat>=50 for conv,repeat in rates)
            check=len({j for j,(l,c,r) in enumerate(groups) if c*100>=40*l}
                      & {j for j,(l,c,r) in enumerate(groups) if r*100>=50*c})
            working = "The conversion and repeat rates for the four segments are (50%, 60%), (40%, 75%), (55%, 40%), and (50%, 60%). Segments 1, 2, and 4 pass both thresholds."
        elif n==5:
            eligible=[(repeat,conv) for conv,repeat in rates if conv>=40]
            best=max(eligible)
            answer = best[0] - best[1]
            qualifying=[g for g in groups if g[1]*100>=40*g[0]]
            top=max(qualifying,key=lambda g:g[2]/g[1])
            check = Fraction(100 * (top[2] * top[0] - top[1] ** 2), top[0] * top[1])
            working = "All four segments clear conversion. Their repeat rates are 70%, 62.5%, 80%, and 70%. The third segment leads and converts 30/60 = 50%, giving an 80% − 50% gap."
        else:
            answer=sum(repeat for (leads,conv,repeat),(cr,rr) in zip(groups,rates) if cr>=40 and rr>=50)
            fit_rows=[(leads,conv,repeat) for leads,conv,repeat in groups
                      if conv*100>=40*leads and repeat*100>=50*conv]
            check=sum(row[2] for row in fit_rows)
            working = "The conversion rates are 60%, 40%, 50%, 50%, and 40%. Each repeat count is at least half of its converter count, so add 36 + 24 + 30 + 20 + 20."
        out.append(item(skill,n,12,prompt,answer,check,method,
                        working,
                        "Repeat use is conditional on the people who converted, not all leads.",
                        "Calculate conversion first, calculate repeat among converters second, and only then apply the stated gate."))
    return out


def scope():
    skill="fnd_scoping_an_mvp"
    rows=[("An onboarding checklist may raise first-session completion. Required for a measurable test: event instrumentation (3h) and checklist prototype (4h). Interviews (2h) and visual polish (5h) are optional. Budget is 9h. How many hours remain after choosing the smallest viable scope?",[("instrumentation",3,True),("prototype",4,True),("interviews",2,False),("polish",5,False)],9,8),
          ("A pricing page may increase annual-plan selection. A measurable pilot needs landing page (3h), price-choice event (2h), and checkout stub (4h); animation (5h) is optional. Budget is 12h. How many hours remain?",[("page",3,True),("event",2,True),("checkout",4,True),("animation",5,False)],12,8),
          ("A guided import may improve first-import success. Minimum measurable scope: upload flow (4h), success event (2h), test dataset (1h). Dashboard (3h) and export feature (4h) are optional. Budget is 10h. How many hours remain?",[("upload",4,True),("event",2,True),("dataset",1,True),("dashboard",3,False),("export",4,False)],10,8),
          ]
    out=[]
    for i,(prompt,tasks,budget,raw) in enumerate(rows,1):
        cost=sum(hours for _,hours,required in tasks if required)
        answer=budget-cost
        # Reconstruct minimum cost from named signal-producing tasks independently.
        required_names=[name for name,hours,required in tasks if required]
        required_hours={name:hours for name,hours,required in tasks}
        check=budget-sum(required_hours[name] for name in required_names)
        if answer<0: raise ValueError(f"scope case {i} exceeds budget")
        out.append(item(skill,i,raw,prompt,answer,check,"minimum-scope signal task budget",
                        f"Required signal tasks {required_names} cost {cost} hours, leaving {answer}.",
                        "Keep the tasks needed to expose the stated measurable signal.",
                        "Add required tasks only, then subtract their hours from the budget."))
    # Hard scope variants require plan selection, dependency closure, or expected-signal optimization.
    plan_prompt=("A pilot must deliver a manual service and capture the same success event. Candidate plans "
                 "(days, delivers service, captures event) are [(5, yes, no), (8, yes, yes), (10, yes, yes), (4, no, yes)]. "
                 "Choose the lowest-cost complete plan under a 9-day cap. How many days remain?")
    plans=[(5,True,False),(8,True,True),(10,True,True),(4,False,True)]
    viable=[days for days,service,event in plans if service and event and days<=9]
    answer=9-min(viable)
    viable_independently=[p[0] for p in plans if p[1] is True and p[2] is True and p[0]<=9]
    check=9-min(viable_independently)
    out.append(item(skill,4,12,plan_prompt,answer,check,"minimum viable plan selection under a budget cap",
                    "Plans 5 and 4 days omit a required outcome; the 10-day complete plan exceeds the cap. The 8-day plan is the least-cost viable option.",
                    "A viable pilot needs both service delivery and an observable event.",
                    "Filter for both requirements, reject over-budget choices, then select the least expensive remaining plan."))

    dependency_prompt=("A pricing hypothesis requires a randomized price display and a recorded paid-selection event. "
                       "Tasks (hours; prerequisites): event logger (2; none), checkout stub (3; event logger), "
                       "price variant (2; checkout stub), random assignment (1; price variant), visual polish (5; none). "
                       "A usable test also needs a fixed customer list (2; random assignment). With a 14-hour cap, how many hours remain after closing the prerequisite chain?")
    tasks={"event logger":(2,()),"checkout stub":(3,("event logger",)),"price variant":(2,("checkout stub",)),
           "random assignment":(1,("price variant",)),"fixed customer list":(2,("random assignment",)),"visual polish":(5,())}
    required={"fixed customer list"}
    frontier=list(required)
    while frontier:
        task=frontier.pop()
        for dependency in tasks[task][1]:
            if dependency not in required:
                required.add(dependency); frontier.append(dependency)
    answer=14-sum(tasks[name][0] for name in required)
    check=14-sum(cost for name,(cost,_) in tasks.items() if name in required)
    out.append(item(skill,5,12,dependency_prompt,answer,check,"prerequisite closure and budget subtraction",
                    f"The required task closes to {sorted(required)}, costing {14-answer} hours; {answer} remain.",
                    "Start from the measurable customer-list output and follow every prerequisite backward.",
                    "Include each prerequisite once, exclude unrelated polish, total the closure, and subtract from the cap."))

    optimization_prompt=("A test needs shared instrumentation costing 2 hours plus one experiment package. Budget is 10 hours. "
                         "Packages (build hours, target visitors, expected conversion %, expected repeat among converters %) are "
                         "[(A, 4, 60, 50, 60), (B, 6, 100, 30, 80), (C, 9, 90, 60, 50)]. "
                         "Choose the affordable package with the most expected repeat users. How many expected repeat users does the chosen scope produce?")
    packages=[("A",4,60,50,60),("B",6,100,30,80),("C",9,90,60,50)]
    feasible=[(visitors*conversion/100*repeat/100,name) for name,hours,visitors,conversion,repeat in packages if hours+2<=10]
    answer=int(max(feasible)[0])
    check=max(int(visitors*conversion*repeat/10000) for name,hours,visitors,conversion,repeat in packages if hours+2<=10)
    out.append(item(skill,6,12,optimization_prompt,answer,check,"budget-constrained expected repeat-user optimization",
                    "After the shared 2-hour instrumentation, A, B, and C cost 6, 8, and 11 hours. C is over budget; B yields 100×0.30×0.80=24 expected repeat users, more than A.",
                    "Include instrumentation in every package's total cost before comparing expected signal.",
                    "Discard infeasible packages, then multiply visitors by conversion rate and conditional repeat rate."))
    return out


def generate(seed=0):
    if seed != 0: raise ValueError("quick_fd_c02 accepts deterministic seed=0 only")
    return onboarding()+mvp()+pain()+fit()+scope()


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
