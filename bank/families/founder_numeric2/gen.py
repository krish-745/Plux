"""Founder numeric and rule-based items (PRD v2 04f §2-3).

Code writes every stem and computes every key two independent ways; any draw
where the two methods disagree is dropped. Reuses `run_family` from cs_automata.
"""
from fractions import Fraction
from itertools import permutations

from bank.common import write_items
from bank.families.cs_automata.gen import clamp, run_family

FAMILY = "founder_numeric2"

STARTUPS = ("VeloLedger", "QuarryAI", "MingleFlow", "TideDesk", "SproutOps", "KestrelPay", "LoomCart", "HarborSync")


def _num(val, ndigits=2):
    if isinstance(val, Fraction):
        if val.denominator == 1:
            return int(val.numerator)
        f = round(float(val), ndigits)
        return int(f) if f == int(f) else f
    r = round(float(val), ndigits)
    return int(r) if abs(r - round(r)) < 1e-9 else r


def _parts(c, l, i, calc):
    return {"concepts": clamp(c), "length": clamp(l), "insight": clamp(i), "calculation": clamp(calc)}


# ---------------------------------------------------------------- 1. fnd_kano_model
KANO_RESP = ("Like", "Expect", "Neutral", "Live with", "Dislike")
KANO_TABLE = {
    ("Like", "Like"): "Q", ("Like", "Expect"): "A", ("Like", "Neutral"): "A", ("Like", "Live with"): "A", ("Like", "Dislike"): "O",
    ("Expect", "Like"): "R", ("Expect", "Expect"): "I", ("Expect", "Neutral"): "I", ("Expect", "Live with"): "I", ("Expect", "Dislike"): "M",
    ("Neutral", "Like"): "R", ("Neutral", "Expect"): "I", ("Neutral", "Neutral"): "I", ("Neutral", "Live with"): "I", ("Neutral", "Dislike"): "M",
    ("Live with", "Like"): "R", ("Live with", "Expect"): "I", ("Live with", "Neutral"): "I", ("Live with", "Live with"): "I", ("Live with", "Dislike"): "M",
    ("Dislike", "Like"): "R", ("Dislike", "Expect"): "R", ("Dislike", "Neutral"): "R", ("Dislike", "Live with"): "R", ("Dislike", "Dislike"): "Q",
}
KANO_NAMES = {
    "M": "Must-be (M)", "O": "One-dimensional (O)", "A": "Attractive (A)",
    "I": "Indifferent (I)", "R": "Reverse (R)", "Q": "Questionable (Q)",
}


def _kano_rule(func, dys):
    if func == dys and func in ("Like", "Dislike"):
        return "Q"
    if func == "Dislike" or (dys == "Like" and func != "Like"):
        return "R"
    if func == "Like" and dys == "Dislike":
        return "O"
    if func == "Like" and dys in ("Expect", "Neutral", "Live with"):
        return "A"
    if func in ("Expect", "Neutral", "Live with") and dys == "Dislike":
        return "M"
    return "I"


def build_kano(rng, kind, _):
    app = rng.choice(STARTUPS)
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "classify":
        f = rng.choice(KANO_RESP)
        d = rng.choice(KANO_RESP)
        c1 = KANO_TABLE[(f, d)]
        c2 = _kano_rule(f, d)
        if c1 != c2:
            return None
        ans = KANO_NAMES[c1]
        rule_txt = ("Standard Kano evaluation rules: Functional='Like' & Dysfunctional='Dislike' -> One-dimensional (O); "
                    "Functional='Like' & Dysfunctional in {Expect, Neutral, Live with} -> Attractive (A); "
                    "Functional in {Expect, Neutral, Live with} & Dysfunctional='Dislike' -> Must-be (M); "
                    "both 'Like' or both 'Dislike' -> Questionable (Q); Functional='Dislike' or Dysfunctional='Like' (not both) -> Reverse (R); "
                    "otherwise -> Indifferent (I).")
        text = (f"In a Kano survey for {app}, a customer answers Functional (feature present) = '{f}' and "
                f"Dysfunctional (feature absent) = '{d}'. Using the {rule_txt} How is this response classified?")
        parts = _parts(1, 2, 1, 1) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(KANO_NAMES[k], f"Misclassifies the ({f}, {d}) pair as {KANO_NAMES[k]}.")
                  for k in ("M", "O", "A", "I", "R", "Q") if k != c1]
        return dict(text=text, answer=ans, mcq_only=True, parts=parts, wrongs=wrongs, by="Kano table vs rule classifier",
                    solution=f"Pair ({f}, {d}) maps to {ans}.")
    else:
        a = rng.randint(10, 45)
        o = rng.randint(10, 40)
        m = rng.randint(10, 35)
        i = rng.randint(10, 35)
        ask_better = rng.choice([True, False])
        denom = a + o + m + i
        if ask_better:
            v1 = Fraction(a + o, denom)
            v2 = (a + o) / denom
            lbl = "Better (satisfaction) coefficient (A + O) / (A + O + M + I)"
            wrong_opp = _num(-Fraction(o + m, denom), 2)
        else:
            v1 = -Fraction(o + m, denom)
            v2 = -(o + m) / denom
            lbl = "Worse (dissatisfaction) coefficient -(O + M) / (A + O + M + I)"
            wrong_opp = _num(Fraction(a + o, denom), 2)
        if abs(float(v1) - v2) > 1e-9:
            return None
        ans = _num(v1, 2)
        text = (f"A Kano survey for {app} yields A={a}, O={o}, M={m}, I={i} (ignoring R and Q). "
                f"Compute the {lbl}. Round to 2 decimal places.")
        parts = _parts(1, 1, 2, 2) if tier == "easy" else _parts(2, 2, 2, 3) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(wrong_opp, "Computes the opposite Kano coefficient (Better vs Worse)."),
                  (_num(Fraction(a + m, denom), 2), "Pairs A with M instead of O."),
                  (_num(Fraction(a + o, a + o + m), 2), "Omits Indifferent (I) from the denominator."),
                  (_num(-ans, 2), "Uses the wrong sign.")]
        return dict(text=text, answer=ans, tol=0.01, parts=parts, wrongs=wrongs, by="Fraction coeff vs float ratio",
                    solution=f"Total A+O+M+I = {denom}. {lbl} = {ans}.")


# ---------------------------------------------------------------- 2. fnd_prioritising_moscow
def build_moscow(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "capacity":
        cap = rng.choice([20, 24, 30, 36])
        # 5 items: 2 M, 2 S, 1 C, 1 W
        items = [
            ("F1", "M", rng.randint(4, 7), rng.randint(15, 25)),
            ("F2", "M", rng.randint(4, 7), rng.randint(15, 25)),
            ("F3", "S", rng.randint(4, 8), rng.randint(10, 18)),
            ("F4", "S", rng.randint(4, 8), rng.randint(8, 16)),
            ("F5", "C", rng.randint(3, 6), rng.randint(5, 12)),
            ("F6", "W", rng.randint(2, 5), rng.randint(20, 30)),  # high value trap in Won't!
        ]
        m_cost = sum(c for _, cat, c, _ in items if cat == "M")
        if m_cost > cap:
            return None
        order = {"M": 0, "S": 1, "C": 2}
        eligible = sorted([it for it in items if it[1] != "W"], key=lambda x: (order[x[1]], -x[3]))
        rem, val1 = cap, 0
        for _, _, cost, val in eligible:
            if cost <= rem:
                rem -= cost
                val1 += val
        # Independent check: M first, then S, then C
        rem2, val2 = cap - m_cost, sum(v for _, cat, _, v in items if cat == "M")
        for cat in ("S", "C"):
            for _, c2, cost, val in sorted([x for x in items if x[1] == cat], key=lambda x: -x[3]):
                if cost <= rem2:
                    rem2 -= cost
                    val2 += val
        if val1 != val2:
            return None
        ans = val1
        desc = "; ".join(f"{n} ({cat}, {c} pts, value {v})" for n, cat, c, v in items)
        text = (f"A sprint has {cap} story points of capacity. Under MoSCoW rules, include all Must-haves (M), then Should-haves (S) "
                f"in descending value order, then Could-haves (C) if capacity remains; never include Won't-haves (W). "
                f"Candidates: {desc}. What is the total value delivered?")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 3) if tier == "medium" else _parts(3, 3, 4, 3)
        w_val = items[5][3]
        wrongs = [(sum(v for _, _, c, v in sorted(items, key=lambda x: -x[3])[:3]), "Picks highest-value items including Won't-haves."),
                  (val1 + w_val, "Includes the Won't-have item."),
                  (sum(v for _, cat, _, v in items if cat == "M"), "Stops after Must-haves without using remaining capacity."),
                  (val1 - 5, "Drops a valid Should/Could item.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="sorted greedy vs category-by-category pack",
                    solution=f"Must-haves use {m_cost} pts; remaining {cap - m_cost} pts fill S/C items by value -> total value = {ans}.")
    else:
        # 60-20-20 MoSCoW effort budget rule
        cap = rng.choice([40, 50, 60, 80, 100])
        must_pts = rng.randint(int(cap * 0.45), int(cap * 0.75))
        cap_60 = Fraction(60 * cap, 100)
        diff1 = Fraction(must_pts) - cap_60
        diff2 = must_pts - 0.6 * cap
        if abs(float(diff1) - diff2) > 1e-9 or diff1 == 0:
            return None
        ans = _num(abs(diff1), 1)
        over = must_pts > cap_60
        ask = "by how many points do Must-haves exceed the 60% limit?" if over else "how many points of Must-have headroom remain under the 60% limit?"
        text = (f"Under the MoSCoW 60-20-20 effort guideline, Must-haves should take at most 60% of a {cap}-point release. "
                f"Currently, Must-haves total {must_pts} points. {ask.capitalize()}")
        parts = _parts(1, 1, 1, 1) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 2, 3, 2)
        wrongs = [(_num(cap_60, 1), "Reports the 60% cap itself instead of the difference."),
                  (_num(abs(must_pts - cap), 1), "Compares against 100% capacity instead of 60%."),
                  (_num(abs(must_pts - 0.2 * cap), 1), "Uses the 20% Should/Could cap instead of 60%."),
                  (_num(ans + 4, 1), "Arithmetic error.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="Fraction 60% cap vs float check",
                    solution=f"60% of {cap} = {_num(cap_60,1)} pts. |{must_pts} - {_num(cap_60,1)}| = {ans} pts.")


# ---------------------------------------------------------------- 3. fnd_willingness_to_pay
def build_wtp(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "van_westendorp":
        p1 = rng.choice([20, 30, 40])
        step = rng.choice([10, 20])
        p2 = p1 + step
        # Too cheap falls from a1 to a2; Too expensive rises from b1 to b2, crossing between p1 and p2
        a1 = rng.randint(45, 70)
        a2 = rng.randint(10, 30)
        b1 = rng.randint(10, 30)
        b2 = rng.randint(45, 70)
        if a1 <= b1 or a2 >= b2:
            return None
        # Linear intersection: a1 + t*(a2 - a1) = b1 + t*(b2 - b1) => t = (a1 - b1) / ((b2 - b1) - (a2 - a1))
        t = Fraction(a1 - b1, (b2 - b1) - (a2 - a1))
        opp1 = p1 + t * step
        # Method 2: solve two-line intersection in (p, y)
        m_a = Fraction(a2 - a1, step)
        m_b = Fraction(b2 - b1, step)
        opp2 = (Fraction(b1 - a1) + m_a * p1 - m_b * p1) / (m_a - m_b)
        if opp1 != opp2:
            return None
        ans = _num(opp1, 2)
        text = (f"In a Van Westendorp Price Sensitivity survey, the Optimal Price Point (OPP) is where '% Too Cheap' equals "
                f"'% Too Expensive' by linear interpolation. At ${p1}, Too Cheap = {a1}% and Too Expensive = {b1}%. "
                f"At ${p2}, Too Cheap = {a2}% and Too Expensive = {b2}%. What is the OPP in dollars? Round to 2 decimal places.")
        parts = _parts(2, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 3) if tier == "medium" else _parts(3, 3, 4, 4)
        wrongs = [(_num(Fraction(p1 + p2, 2), 2), "Takes the simple midpoint of the two prices without interpolating."),
                  (_num(p1 + Fraction(b2 - b1, (b2 - b1) + (a1 - a2)) * step, 2), "Inverts the interpolation weight."),
                  (p1, "Picks the lower bracket price."),
                  (p2, "Picks the upper bracket price.")]
        return dict(text=text, answer=ans, tol=0.02, parts=parts, wrongs=wrongs, by="Fraction t-interpolation vs slope-intercept",
                    solution=f"t = ({a1}-{b1}) / (({b2}-{b1})+({a1}-{a2})) = {float(t):.4f}; OPP = {p1} + {step}*t = ${ans}.")
    else:
        # Profit-maximizing price from WTP distribution
        mc = rng.choice([5, 10, 15])
        prices = [mc + 10, mc + 20, mc + 30, mc + 40]
        # Buyers willing to pay at least p_i (decreasing)
        b0 = rng.randint(80, 120)
        buyers = [b0, b0 - rng.randint(15, 25), b0 - rng.randint(35, 50), b0 - rng.randint(60, 75)]
        if any(x <= 0 for x in buyers):
            return None
        profits = [(p - mc) * n for p, n in zip(prices, buyers)]
        if profits.count(max(profits)) != 1:
            return None
        best_p1 = prices[profits.index(max(profits))]
        best_p2 = max(zip(prices, buyers), key=lambda pn: (pn[0] - mc) * pn[1])[0]
        if best_p1 != best_p2:
            return None
        ans = best_p1
        tbl = ", ".join(f"${p}: {n} buyers" for p, n in zip(prices, buyers))
        text = (f"A SaaS product has marginal cost ${mc} per seat. A survey shows how many buyers are willing to pay at least "
                f"each price: {tbl}. Which price (in dollars) maximizes total profit (P - MC) * buyers?")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        revs = [p * n for p, n in zip(prices, buyers)]
        rev_best = prices[revs.index(max(revs))]
        wrongs = [(p, "Maximizes revenue instead of profit." if p == rev_best else "Yields lower total profit.")
                  for p in prices if p != best_p1]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="index max vs key-tuple max",
                    solution=f"Profits (P-{mc})*N are {dict(zip(prices, profits))}; max is at ${ans}.")


# ---------------------------------------------------------------- 4. fnd_forces_of_progress_push_pull_anxiety_habit
def build_forces(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    push = rng.randint(3, 9)
    pull = rng.randint(3, 9)
    anx = rng.randint(4, 10)
    hab = rng.randint(4, 10)
    if kind == "margin":
        thresh = rng.choice([0, 2, 3]) if tier != "easy" else 0
        m1 = (push + pull) - (anx + hab) - thresh
        m2 = push + pull - anx - hab - thresh
        if m1 != m2:
            return None
        ans = m1
        t_txt = f" with a switching threshold of +{thresh}" if thresh else ""
        text = (f"In the JTBD Forces of Progress model, a user switches when (Push + Pull) - (Anxiety + Habit) > {thresh}{t_txt}. "
                f"For a prospect, Push={push}, Pull={pull}, Anxiety={anx}, Habit={hab}. "
                f"What is the net switching margin (Push + Pull - Anxiety - Habit - {thresh})?")
        parts = _parts(1, 1, 1, 1) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 2, 3, 3)
        wrongs = [((anx + hab) - (push + pull), "Subtracts motivating forces from resisting forces."),
                  ((push + anx) - (pull + hab), "Groups Push with Anxiety instead of Pull."),
                  (push + pull - anx - hab + thresh if thresh else m1 + 2, "Adds the threshold instead of subtracting."),
                  (m1 - 2, "Arithmetic slip.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="grouped forces vs linear sum",
                    solution=f"({push} + {pull}) - ({anx} + {hab}) - {thresh} = {ans}.")
    else:
        # Minimum Anxiety reduction needed to switch (strictly > 0 => integer >= 1)
        if push + pull > anx + hab:
            anx += (push + pull) - (anx + hab) + rng.randint(1, 4)
        deficit = (anx + hab) - (push + pull)
        need1 = deficit + 1  # integer reduction so Push+Pull > (Anx - dA) + Hab
        need2 = next(d for d in range(1, 30) if push + pull > (anx - d) + hab)
        if need1 != need2 or need1 > anx:
            return None
        ans = need1
        text = (f"Under JTBD Forces of Progress, a user switches only when Push + Pull > Anxiety + Habit. "
                f"Currently Push={push}, Pull={pull}, Anxiety={anx}, Habit={hab}. "
                f"What is the minimum integer reduction in Anxiety needed to trigger a switch?")
        parts = _parts(2, 1, 2, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(deficit, "Gives equality (Push + Pull == Anxiety + Habit) instead of strictly greater."),
                  (deficit + 2, "Reduces Anxiety by 1 more than the minimum needed."),
                  (anx, "Assumes Anxiety must be reduced to zero."),
                  (max(1, deficit - 1), "Leaves resisting forces still stronger.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="deficit+1 vs iterative search",
                    solution=f"Push+Pull = {push+pull}, Anxiety+Habit = {anx+hab}. Need Anxiety+Habit <= {push+pull-1}, so reduce Anxiety by at least {ans}.")


# ---------------------------------------------------------------- 5. fnd_channel_selection
def build_channel(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    spend = rng.choice([1200, 1800, 2400, 3600, 4800])
    leads = rng.choice([200, 300, 400, 600])
    r1 = rng.choice([0.1, 0.2, 0.25])  # lead -> trial
    r2 = rng.choice([0.2, 0.25, 0.5])  # trial -> paid
    paid1 = Fraction(leads) * Fraction(str(r1)) * Fraction(str(r2))
    if paid1 <= 0 or paid1.denominator != 1:
        return None
    cac1 = Fraction(spend, int(paid1))
    cac2 = Fraction(spend, leads) / (Fraction(str(r1)) * Fraction(str(r2)))
    if cac1 != cac2:
        return None
    if kind == "cac":
        ans = _num(cac1, 2)
        text = (f"A channel campaign spends ${spend} to generate {leads} leads. Of those leads, {int(r1*100)}% start a trial, "
                f"and {int(r2*100)}% of trials convert to paid customers. What is the effective Customer Acquisition Cost (CAC) "
                f"in dollars per paid customer? Round to 2 decimal places.")
        parts = _parts(1, 1, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(Fraction(spend, leads), 2), "Computes cost per lead instead of cost per paid customer."),
                  (_num(Fraction(spend, int(leads * r1)), 2), "Computes cost per trial instead of cost per paid customer."),
                  (_num(cac1 * 2, 2), "Halves conversion rate."),
                  (_num(cac1 / 2, 2), "Doubles paid customers.")]
        return dict(text=text, answer=ans, tol=0.01, parts=parts, wrongs=wrongs, by="stage count vs CPL/(r1*r2)",
                    solution=f"Paid customers = {leads} * {r1} * {r2} = {int(paid1)}; CAC = ${spend} / {int(paid1)} = ${ans}.")
    else:
        # Compare 2 channels by net contribution (LTV - CAC)
        ltv = rng.choice([250, 300, 400])
        spend_b = rng.choice([1500, 2000, 3000])
        leads_b = rng.choice([250, 300, 500])
        rb1, rb2 = rng.choice([(0.2, 0.25), (0.15, 0.2), (0.25, 0.2)])
        paid_b = Fraction(leads_b) * Fraction(str(rb1)) * Fraction(str(rb2))
        if paid_b <= 0 or paid_b.denominator != 1:
            return None
        cac_b = Fraction(spend_b, int(paid_b))
        net_a = ltv - cac1
        net_b = ltv - cac_b
        if net_a == net_b:
            return None
        best1 = _num(max(net_a, net_b), 2)
        best2 = _num(ltv - min(cac1, cac_b), 2)
        if abs(best1 - best2) > 1e-9:
            return None
        ans = best1
        text = (f"With customer LTV = ${ltv}, compare two channels: Channel A spends ${spend} for {leads} leads "
                f"({int(r1*100)}% trial, {int(r2*100)}% paid); Channel B spends ${spend_b} for {leads_b} leads "
                f"({int(rb1*100)}% trial, {int(rb2*100)}% paid). What is the higher net contribution (LTV - CAC) in dollars?")
        parts = _parts(2, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 3) if tier == "medium" else _parts(3, 3, 3, 4)
        other = _num(min(net_a, net_b), 2)
        wrongs = [(other, "Picks the worse channel's net contribution."),
                  (_num(min(cac1, cac_b), 2), "Reports the lower CAC instead of LTV - CAC."),
                  (_num(ltv - Fraction(spend, leads), 2), "Uses cost per lead instead of CAC."),
                  (_num(best1 + 25, 2), "Arithmetic error.")]
        return dict(text=text, answer=ans, tol=0.01, parts=parts, wrongs=wrongs, by="max(LTV-CAC) vs LTV-min(CAC)",
                    solution=f"CAC_A=${_num(cac1,2)}, CAC_B=${_num(cac_b,2)}; higher LTV - CAC = ${ans}.")


# ---------------------------------------------------------------- 6. fnd_follow_ups
def build_followups(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    r1 = rng.choice([0.10, 0.15, 0.20])
    r2 = rng.choice([0.10, 0.20, 0.25])
    r3 = rng.choice([0.10, 0.15, 0.20]) if tier == "hard" else 0.0
    rates = [r1, r2] + ([r3] if r3 > 0 else [])
    if kind == "cum_rate":
        # Cumulative reply rate = 1 - prod(1 - r_i)
        p_none = Fraction(1)
        for r in rates:
            p_none *= (1 - Fraction(str(r)))
        cum1 = (1 - p_none) * 100
        # Sequential on 1000 prospects
        rem, replied = Fraction(1000), Fraction(0)
        for r in rates:
            got = rem * Fraction(str(r))
            replied += got
            rem -= got
        cum2 = replied / 10
        if cum1 != cum2:
            return None
        ans = _num(cum1, 2)
        r_str = ", ".join(f"{int(r*100)}% on touch {idx+1}" for idx, r in enumerate(rates))
        text = (f"An outreach sequence sends follow-ups only to non-responders, with reply rates among recipients of {r_str}. "
                f"What is the cumulative reply rate (%) across the sequence? Round to 2 decimal places.")
        parts = _parts(1, 1, 2, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(sum(rates) * 100, 2), "Adds the percentages directly instead of applying them to remaining non-responders."),
                  (_num(p_none * 100, 2), "Reports the non-responder percentage instead of cumulative replies."),
                  (_num(rates[0] * 100, 2), "Uses only the first touch rate."),
                  (_num(ans - 2.0, 2), "Arithmetic slip.")]
        return dict(text=text, answer=ans, tol=0.02, parts=parts, wrongs=wrongs, by="complement product vs 1000-cohort sim",
                    solution=f"Non-responders = prod(1 - r_i) = {float(p_none):.4f}; cumulative reply rate = {ans}%.")
    else:
        n = rng.choice([200, 400, 500, 1000])
        rem, total = Fraction(n), Fraction(0)
        for r in rates:
            got = rem * Fraction(str(r))
            total += got
            rem -= got
        p_none = Fraction(1)
        for r in rates:
            p_none *= (1 - Fraction(str(r)))
        total2 = n * (1 - p_none)
        if total != total2:
            return None
        ans = _num(total, 1)
        r_str = ", ".join(f"{int(r*100)}% on touch {idx+1}" for idx, r in enumerate(rates))
        text = (f"You contact {n} prospects and follow up only with non-responders: reply rates are {r_str}. "
                f"How many total replies do you expect across all touches? Round to 1 decimal place.")
        parts = _parts(1, 1, 2, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(n * sum(rates), 1), "Applies every touch's rate to the full N instead of non-responders."),
                  (_num(n * r1, 1), "Counts only the first touch."),
                  (_num(n - total, 1), "Reports remaining non-responders instead of replies."),
                  (_num(total + 10, 1), "Arithmetic error.")]
        return dict(text=text, answer=ans, tol=0.1, parts=parts, wrongs=wrongs, by="stepwise non-responder vs 1-prod",
                    solution=f"Sequential replies sum to {ans} out of {n}.")


# ---------------------------------------------------------------- 7. fnd_cold_outreach
def build_cold_outreach(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    sent = rng.choice([500, 1000, 2000])
    bounce = rng.choice([0.05, 0.10])
    reply = rng.choice([0.04, 0.05, 0.08, 0.10])
    book = rng.choice([0.25, 0.40, 0.50])
    close = rng.choice([0.20, 0.25, 0.50])
    deliv = Fraction(sent) * (1 - Fraction(str(bounce)))
    deals1 = deliv * Fraction(str(reply)) * Fraction(str(book)) * Fraction(str(close))
    deals2 = Fraction(sent * int(round((1 - bounce) * 100)) * int(round(reply * 100)) * int(round(book * 100)) * int(round(close * 100)), 100 ** 4)
    if deals1 != deals2:
        return None
    if kind == "deals":
        ans = _num(deals1, 2)
        text = (f"A cold email campaign sends {sent} emails. {int(bounce*100)}% bounce; of delivered emails, {int(reply*100)}% reply "
                f"positively; {int(book*100)}% of positive replies book a call; {int(close*100)}% of calls close. "
                f"How many closed deals are expected? Round to 2 decimal places.")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(Fraction(sent) * Fraction(str(reply)) * Fraction(str(book)) * Fraction(str(close)), 2), "Ignores the bounce rate."),
                  (_num(deliv * Fraction(str(reply)) * Fraction(str(book)), 2), "Stops at booked calls instead of closed deals."),
                  (_num(Fraction(sent) * Fraction(str(bounce)) * Fraction(str(reply)) * Fraction(str(book)) * Fraction(str(close)), 2), "Multiplies by bounce rate instead of (1 - bounce rate)."),
                  (_num(ans * 2, 2), "Doubles the conversion.")]
        return dict(text=text, answer=ans, tol=0.02, parts=parts, wrongs=wrongs, by="Fraction funnel vs integer-pct product",
                    solution=f"{sent} * (1-{bounce}) * {reply} * {book} * {close} = {ans} deals.")
    else:
        # Emails needed for K closed deals (ceiling)
        k_deals = rng.choice([5, 8, 10, 12])
        rate_per_email = (1 - Fraction(str(bounce))) * Fraction(str(reply)) * Fraction(str(book)) * Fraction(str(close))
        exact_n = Fraction(k_deals) / rate_per_email
        n1 = (exact_n.numerator + exact_n.denominator - 1) // exact_n.denominator
        n2 = next(m for m in range(1, 100000) if m * rate_per_email >= k_deals)
        if n1 != n2:
            return None
        ans = n1
        text = (f"In cold outreach, {int(bounce*100)}% of sent emails bounce, {int(reply*100)}% of delivered emails reply positively, "
                f"{int(book*100)}% of replies book a call, and {int(close*100)}% of calls close. "
                f"What is the minimum integer number of emails to send to expect at least {k_deals} closed deals?")
        parts = _parts(2, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 3) if tier == "medium" else _parts(3, 3, 4, 3)
        wrongs = [(int(k_deals / float(Fraction(str(reply)) * Fraction(str(book)) * Fraction(str(close)))), "Ignores the bounce rate."),
                  (n1 // 2, "Halves the required volume."),
                  (n1 + 500, "Overestimates required volume."),
                  (max(1, n1 - 200), "Underestimates required volume.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="Fraction ceiling vs iterative search",
                    solution=f"End-to-end rate = {float(rate_per_email):.6f}; ceil({k_deals} / rate) = {ans} emails.")


# ---------------------------------------------------------------- 8. fnd_traction_story
def build_traction(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "cmgr":
        start = rng.choice([1000, 2000, 4000, 5000])
        g = rng.choice([0.10, 0.15, 0.20, 0.25])
        months = 2 if tier == "easy" else 3 if tier == "medium" else 4
        m1 = Fraction(start) * ((1 + Fraction(str(g))) ** months)
        cur = Fraction(start)
        for _ in range(months):
            cur += cur * Fraction(str(g))
        if m1 != cur:
            return None
        ans = _num(m1, 2)
        text = (f"A startup's MRR starts at ${start} and compounds at {int(g*100)}% month-over-month for {months} months. "
                f"What is the ending MRR in dollars? Round to 2 decimal places.")
        parts = _parts(1, 1, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 2, 3, 3)
        wrongs = [(_num(start * (1 + months * g), 2), "Uses simple linear growth instead of compounding."),
                  (_num(start * ((1 + g) ** (months - 1)), 2), "Compounds for one month too few."),
                  (_num(start * ((1 + g) ** (months + 1)), 2), "Compounds for one month too many."),
                  (_num(m1 - start, 2), "Reports only the MRR gain instead of ending MRR.")]
        return dict(text=text, answer=ans, tol=0.02, parts=parts, wrongs=wrongs, by="power formula vs monthly loop",
                    solution=f"${start} * (1 + {g})^{months} = ${ans}.")
    else:
        # SaaS Quick Ratio = (New + Expansion) / (Churned + Contraction) or NRR
        start_mrr = rng.choice([20000, 40000, 50000])
        new_mrr = rng.choice([4000, 6000, 8000])
        exp_mrr = rng.choice([2000, 3000, 5000])
        churn_mrr = rng.choice([1000, 2000, 2500])
        cont_mrr = rng.choice([500, 1000, 1500])
        if tier == "hard":
            # Net Revenue Retention (NRR %) = (Start + Expansion - Contraction - Churn) / Start * 100
            nrr1 = Fraction(start_mrr + exp_mrr - cont_mrr - churn_mrr, start_mrr) * 100
            nrr2 = (1 + Fraction(exp_mrr - cont_mrr - churn_mrr, start_mrr)) * 100
            if nrr1 != nrr2:
                return None
            ans = _num(nrr1, 1)
            text = (f"A SaaS startup starts the quarter at ${start_mrr} MRR, adds ${new_mrr} New MRR, ${exp_mrr} Expansion MRR, "
                    f"loses ${churn_mrr} Churned MRR, and ${cont_mrr} Contraction MRR. What is Net Revenue Retention (NRR) in percent "
                    f"(excluding New MRR)? Round to 1 decimal place.")
            parts = _parts(3, 3, 4, 3)
            wrongs = [(_num(Fraction(start_mrr + new_mrr + exp_mrr - cont_mrr - churn_mrr, start_mrr) * 100, 1), "Wrongly includes New MRR in NRR."),
                      (_num(Fraction(start_mrr - churn_mrr, start_mrr) * 100, 1), "Computes Gross Revenue Retention without Expansion or Contraction."),
                      (_num(Fraction(start_mrr + exp_mrr - churn_mrr, start_mrr) * 100, 1), "Ignores Contraction MRR."),
                      (_num(100 - ans, 1), "Reports churn percentage instead of retention.")]
            return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="direct NRR vs net-delta ratio",
                        solution=f"NRR = ({start_mrr} + {exp_mrr} - {cont_mrr} - {churn_mrr}) / {start_mrr} * 100 = {ans}%.")
        else:
            qr1 = Fraction(new_mrr + exp_mrr, churn_mrr + cont_mrr)
            qr2 = (new_mrr + exp_mrr) / (churn_mrr + cont_mrr)
            if abs(float(qr1) - qr2) > 1e-9:
                return None
            ans = _num(qr1, 2)
            text = (f"In one month, a startup adds ${new_mrr} New MRR and ${exp_mrr} Expansion MRR, while losing ${churn_mrr} Churned MRR "
                    f"and ${cont_mrr} Contraction MRR. What is its SaaS Quick Ratio (New + Expansion) / (Churn + Contraction)? "
                    f"Round to 2 decimal places.")
            parts = _parts(1, 1, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2)
            wrongs = [(_num(Fraction(new_mrr, churn_mrr), 2), "Ignores Expansion and Contraction MRR."),
                      (_num(Fraction(new_mrr + exp_mrr - churn_mrr - cont_mrr, churn_mrr + cont_mrr), 2), "Subtracts losses in the numerator."),
                      (_num(Fraction(churn_mrr + cont_mrr, new_mrr + exp_mrr), 2), "Inverts the Quick Ratio."),
                      (_num(ans + 1.0, 2), "Arithmetic slip.")]
            return dict(text=text, answer=ans, tol=0.01, parts=parts, wrongs=wrongs, by="Fraction Quick Ratio vs float",
                        solution=f"({new_mrr} + {exp_mrr}) / ({churn_mrr} + {cont_mrr}) = {ans}.")


# ---------------------------------------------------------------- 9. fnd_market_segmentation
def build_segmentation(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    pop = rng.choice([100000, 200000, 500000])
    f1 = rng.choice([0.2, 0.25, 0.4, 0.5])
    f2 = rng.choice([0.1, 0.2, 0.25, 0.3])
    f3 = rng.choice([0.2, 0.5]) if tier == "hard" else 1.0
    seg1 = Fraction(pop) * Fraction(str(f1)) * Fraction(str(f2)) * Fraction(str(f3))
    cur = Fraction(pop) * Fraction(str(f1))
    cur *= Fraction(str(f2))
    cur *= Fraction(str(f3))
    if seg1 != cur:
        return None
    if kind == "count":
        ans = _num(seg1, 0)
        f3_txt = f", and {int(f3*100)}% of those have budget" if f3 < 1.0 else ""
        text = (f"A region has {pop} businesses. {int(f1*100)}% are in logistics; of those, {int(f2*100)}% have fleet sizes "
                f"above 20 vehicles{f3_txt}. How many businesses are in this target segment?")
        parts = _parts(1, 1, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(pop * f1, 0), "Stops after the first filter."),
                  (_num(pop * (f1 + f2) / 2, 0), "Averages the filter percentages instead of multiplying."),
                  (_num(seg1 * 2, 0), "Doubles the segment size."),
                  (_num(seg1 / 2, 0), "Halves the segment size.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="product vs sequential filter",
                    solution=f"{pop} * {f1} * {f2}" + (f" * {f3}" if f3 < 1 else "") + f" = {ans}.")
    else:
        # Compare two segments' expected annual revenue
        arpu_a = rng.choice([400, 500, 600])
        conv_a = rng.choice([0.05, 0.10])
        rev_a = seg1 * Fraction(str(conv_a)) * arpu_a
        seg_b = Fraction(pop) * Fraction(str(f2)) * Fraction(str(f1)) * Fraction("0.5")
        arpu_b = arpu_a * 2
        conv_b = conv_a
        rev_b = seg_b * Fraction(str(conv_b)) * arpu_b
        diff1 = abs(rev_a - rev_b)
        diff2 = abs(float(rev_a) - float(rev_b))
        if abs(float(diff1) - diff2) > 1e-6:
            return None
        ans = _num(diff1, 0)
        text = (f"Segment A has {int(seg1)} companies with {int(conv_a*100)}% expected capture and ${arpu_a} ACV. "
                f"Segment B has {int(seg_b)} companies with {int(conv_b*100)}% expected capture and ${arpu_b} ACV. "
                f"What is the absolute difference in expected annual revenue (in dollars) between the two segments?")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 3) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(max(rev_a, rev_b), 0), "Reports the larger segment's revenue instead of the difference."),
                  (_num(rev_a + rev_b, 0), "Sums both segments instead of subtracting."),
                  (_num(abs(seg1 * arpu_a - seg_b * arpu_b), 0), "Forgets to multiply by the capture rate."),
                  (_num(ans + 10000, 0), "Arithmetic error.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="Fraction rev diff vs float diff",
                    solution=f"Rev A = ${int(rev_a)}, Rev B = ${int(rev_b)}; difference = ${ans}.")


# ---------------------------------------------------------------- 10. fnd_picking_a_segment_personas
def build_personas(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    personas = ["Solo Freelancers", "Boutique Agencies", "Mid-Market Ops"]
    sizes = [rng.choice([2000, 4000, 6000]), rng.choice([800, 1200, 1600]), rng.choice([200, 300, 400])]
    wins = [rng.choice([0.1, 0.2]), rng.choice([0.2, 0.3]), rng.choice([0.15, 0.25])]
    margins = [rng.choice([100, 150]), rng.choice([400, 500]), rng.choice([1200, 1500])]
    cycles = [rng.randint(1, 3), rng.randint(2, 5), rng.randint(6, 12)]
    max_cycle = 5
    if kind == "ev":
        evs = [int(s * w * m) for s, w, m in zip(sizes, wins, margins)]
        if len(set(evs)) != 3:
            return None
        best1 = max(evs)
        best2 = max(int(Fraction(s) * Fraction(str(w)) * m) for s, w, m in zip(sizes, wins, margins))
        if best1 != best2:
            return None
        ans = best1
        desc = "; ".join(f"{p}: {s} buyers, {int(w*100)}% win rate, ${m} net margin" for p, s, w, m in zip(personas, sizes, wins, margins))
        text = (f"Evaluate three beachhead personas by expected net value (Buyers * WinRate * NetMargin): {desc}. "
                f"What is the highest expected net value (in dollars)?")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(ev, "Selects a suboptimal persona.") for ev in evs if ev != best1]
        wrongs.append((max(s * m for s, m in zip(sizes, margins)), "Ignores win rate."))
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="float EV vs Fraction EV",
                    solution=f"Expected net values are {dict(zip(personas, evs))}; max = ${ans}.")
    else:
        # Constrained by max sales cycle <= 5 months
        elig = [(p, int(s * w * m), c) for p, s, w, m, c in zip(personas, sizes, wins, margins, cycles) if c <= max_cycle]
        if not elig:
            return None
        best1 = max(x[1] for x in elig)
        best2 = max(int(Fraction(s) * Fraction(str(w)) * m) for s, w, m, c in zip(sizes, wins, margins, cycles) if c <= max_cycle)
        if best1 != best2:
            return None
        ans = best1
        desc = "; ".join(f"{p}: {s} buyers, {int(w*100)}% win, ${m} margin, {c}-mo cycle"
                         for p, s, w, m, c in zip(personas, sizes, wins, margins, cycles))
        text = (f"A startup requires a beachhead persona with sales cycle <= {max_cycle} months. Candidates: {desc}. "
                f"Among eligible personas, what is the highest expected net value (Buyers * WinRate * Margin) in dollars?")
        parts = _parts(2, 2, 2, 2) if tier == "easy" else _parts(2, 3, 3, 2) if tier == "medium" else _parts(3, 3, 4, 3)
        all_evs = [int(s * w * m) for s, w, m in zip(sizes, wins, margins)]
        wrongs = [(ev, "Picks an ineligible or lower-value persona.") for ev in set(all_evs) if ev != best1]
        wrongs.append((best1 + 5000, "Arithmetic error."))
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="filtered max vs Fraction loop",
                    solution=f"Filtering to cycle <= {max_cycle} months leaves {[x[0] for x in elig]}; highest EV = ${ans}.")


# ---------------------------------------------------------------- 11. fnd_a_first_version_onboarding
def build_onboarding(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    s1 = rng.choice([0.55, 0.60, 0.65, 0.70, 0.75, 0.80])
    s2 = rng.choice([0.45, 0.50, 0.60, 0.70, 0.75])
    s3 = rng.choice([0.40, 0.50, 0.60, 0.70, 0.80])
    if kind == "funnel":
        act1 = Fraction(str(s1)) * Fraction(str(s2)) * Fraction(str(s3)) * 100
        act2 = round(s1 * s2 * s3 * 100, 2)
        if abs(float(act1) - act2) > 1e-9:
            return None
        ans = _num(act1, 2)
        text = (f"An onboarding flow has 3 sequential steps: Signup->Verify ({int(s1*100)}%), Verify->Connect ({int(s2*100)}%), "
                f"and Connect->First Action ({int(s3*100)}%). What percentage of signups complete all 3 steps? Round to 2 decimal places.")
        parts = _parts(1, 1, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num((s1 + s2 + s3) / 3 * 100, 2), "Averages step rates instead of multiplying."),
                  (_num(s1 * s2 * 100, 2), "Stops at step 2."),
                  (_num(100 - ans, 2), "Reports total drop-off instead of activation."),
                  (_num(min(s1, s2, s3) * 100, 2), "Takes the minimum step rate as the overall rate.")]
        return dict(text=text, answer=ans, tol=0.02, parts=parts, wrongs=wrongs, by="Fraction product vs float product",
                    solution=f"{s1} * {s2} * {s3} = {ans}%.")
    else:
        # Compare removing a friction step (setting s2 -> 1.0) vs boosting s1 by +0.15
        n_users = rng.choice([500, 800, 1000, 1200, 2000])
        base = Fraction(n_users) * Fraction(str(s1)) * Fraction(str(s2)) * Fraction(str(s3))
        opt_a = Fraction(n_users) * Fraction(str(min(1.0, s1 + 0.15))) * Fraction(str(s2)) * Fraction(str(s3))
        opt_b = Fraction(n_users) * Fraction(str(s1)) * Fraction(1) * Fraction(str(s3))
        best1 = max(opt_a, opt_b) - base
        best2 = max(opt_a - base, opt_b - base)
        if best1 != best2 or opt_a == opt_b:
            return None
        ans = _num(best1, 1)
        text = (f"Out of {n_users} signups, onboarding steps convert at {int(s1*100)}% (Step 1), {int(s2*100)}% (Step 2), and "
                f"{int(s3*100)}% (Step 3). Option A boosts Step 1 by +15 percentage points; Option B removes Step 2 (making it 100%). "
                f"How many additional activated users does the better option produce over baseline? Round to 1 decimal place.")
        parts = _parts(2, 2, 2, 1) if tier == "easy" else _parts(2, 3, 3, 2) if tier == "medium" else _parts(3, 3, 4, 3)
        worse = _num(min(opt_a, opt_b) - base, 1)
        wrongs = [(worse, "Picks the weaker onboarding change."),
                  (_num(max(opt_a, opt_b), 1), "Reports total activated users instead of additional users over baseline."),
                  (_num(base, 1), "Reports the baseline activated users."),
                  (_num(ans + 50, 1), "Arithmetic error.")]
        return dict(text=text, answer=ans, tol=0.1, parts=parts, wrongs=wrongs, by="max(A,B)-base vs max(A-base,B-base)",
                    solution=f"Baseline={_num(base,1)}, Opt A={_num(opt_a,1)}, Opt B={_num(opt_b,1)}; best gain = {ans} users.")


# ---------------------------------------------------------------- 12. fnd_a_first_version_iterating
def build_iterating(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    c0 = rng.choice([0.04, 0.05, 0.08, 0.10])  # baseline conversion
    lift = rng.choice([0.10, 0.15, 0.20])     # relative lift per cycle
    cycles = 2 if tier == "easy" else 3 if tier == "medium" else 4
    if kind == "compound_lift":
        c1 = Fraction(str(c0)) * ((1 + Fraction(str(lift))) ** cycles) * 100
        cur = Fraction(str(c0)) * 100
        for _ in range(cycles):
            cur *= (1 + Fraction(str(lift)))
        if c1 != cur:
            return None
        ans = _num(c1, 2)
        text = (f"A team runs {cycles} weekly iteration cycles on its landing page, starting from a {c0*100:.0f}% conversion rate. "
                f"Each cycle delivers a {int(lift*100)}% relative lift over the previous cycle's rate. "
                f"What is the conversion rate (%) after {cycles} cycles? Round to 2 decimal places.")
        parts = _parts(1, 1, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 2, 3, 3)
        wrongs = [(_num(c0 * 100 * (1 + cycles * lift), 2), "Adds relative lifts linearly instead of compounding."),
                  (_num(c0 * 100 + cycles * lift * 100, 2), "Treats relative lift as percentage-point addition."),
                  (_num(c0 * 100 * ((1 + lift) ** (cycles - 1)), 2), "Compounds one cycle too few."),
                  (_num(c0 * 100 * ((1 + lift) ** (cycles + 1)), 2), "Compounds one cycle too many.")]
        return dict(text=text, answer=ans, tol=0.02, parts=parts, wrongs=wrongs, by="power lift vs cycle loop",
                    solution=f"{c0*100:.0f}% * (1 + {lift})^{cycles} = {ans}%.")
    else:
        # Compare 4 fast iterations of +10% relative vs 1 big release of +35% relative
        fast_n = rng.choice([3, 4])
        fast_r = rng.choice([0.10, 0.12])
        big_r = rng.choice([0.25, 0.30])
        fast_c = Fraction(str(c0)) * ((1 + Fraction(str(fast_r))) ** fast_n) * 100
        big_c = Fraction(str(c0)) * (1 + Fraction(str(big_r))) * 100
        diff1 = (fast_c - big_c)
        diff2 = (c0 * 100 * ((1 + fast_r) ** fast_n)) - (c0 * 100 * (1 + big_r))
        if abs(float(diff1) - diff2) > 1e-6 or diff1 <= 0:
            return None
        ans = _num(diff1, 2)
        text = (f"Starting from {c0*100:.0f}% conversion, Plan A ships {fast_n} fast iterations each giving a {int(fast_r*100)}% "
                f"relative lift; Plan B ships one big release giving a {int(big_r*100)}% relative lift. "
                f"By how many percentage points does Plan A's final conversion exceed Plan B's? Round to 2 decimal places.")
        parts = _parts(2, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 3) if tier == "medium" else _parts(3, 3, 3, 4)
        wrongs = [(_num(c0 * 100 * (1 + fast_n * fast_r) - float(big_c), 2), "Uses linear addition instead of compounding for Plan A."),
                  (_num(fast_c, 2), "Reports Plan A's final conversion instead of the difference."),
                  (_num(big_c, 2), "Reports Plan B's final conversion."),
                  (_num(ans + 0.5, 2), "Arithmetic error.")]
        return dict(text=text, answer=ans, tol=0.02, parts=parts, wrongs=wrongs, by="Fraction diff vs float diff",
                    solution=f"Plan A = {_num(fast_c,2)}%, Plan B = {_num(big_c,2)}%; difference = {ans} pp.")


# ---------------------------------------------------------------- 13. fnd_shipping_fast
def build_shipping_fast(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    burn = rng.choice([2000, 3000, 4000, 5000])  # weekly burn
    rev_wk = rng.choice([1500, 2000, 3000])     # weekly revenue once live
    t_mvp = rng.randint(2, 4)
    t_full = t_mvp + rng.randint(3, 6)
    horizon = t_full + rng.randint(2, 4)
    if kind == "net_cash":
        # Over `horizon` weeks, MVP earns rev_wk for (horizon - t_mvp) weeks; Full earns for (horizon - t_full) weeks
        # Burn is paid for all `horizon` weeks in both; net advantage of shipping MVP earlier:
        mvp_net = (horizon - t_mvp) * rev_wk - horizon * burn
        full_net = (horizon - t_full) * rev_wk - horizon * burn
        adv1 = mvp_net - full_net
        adv2 = (t_full - t_mvp) * rev_wk
        if adv1 != adv2:
            return None
        ans = adv1
        text = (f"A team burns ${burn}/week. Shipping an MVP in week {t_mvp} instead of waiting until week {t_full} starts "
                f"generating ${rev_wk}/week in revenue immediately upon launch. Over a {horizon}-week horizon, how much more "
                f"net cash (in dollars) does shipping the MVP early yield?")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(mvp_net, "Reports MVP net cash instead of the advantage over waiting."),
                  ((t_full - t_mvp) * (rev_wk + burn), "Assumes burn stops once the MVP ships."),
                  ((horizon - t_mvp) * rev_wk, "Counts all MVP revenue instead of the extra weeks."),
                  (adv1 - rev_wk, "Off by one week.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="horizon cash diff vs delta_t * rev",
                    solution=f"Shipping {t_full - t_mvp} weeks earlier yields ({t_full} - {t_mvp}) * ${rev_wk} = ${ans}.")
    else:
        # Break-even week when cumulative revenue >= cumulative burn (starting from week 0, launch at t_mvp)
        if rev_wk <= burn:
            rev_wk = burn + rng.choice([1000, 1500, 2000])
        # At week w >= t_mvp: (w - t_mvp) * rev_wk >= w * burn => w * (rev_wk - burn) >= t_mvp * rev_wk
        num = t_mvp * rev_wk
        den = rev_wk - burn
        w1 = (num + den - 1) // den
        w2 = next(w for w in range(t_mvp, 100) if (w - t_mvp) * rev_wk >= w * burn)
        if w1 != w2:
            return None
        ans = w1
        text = (f"A startup burns ${burn}/week from week 0. It ships an MVP at week {t_mvp}, after which it earns ${rev_wk}/week. "
                f"At which integer week w does cumulative revenue first reach or exceed cumulative burn?")
        parts = _parts(2, 1, 2, 2) if tier == "easy" else _parts(2, 2, 2, 3) if tier == "medium" else _parts(3, 3, 4, 3)
        wrongs = [((t_mvp * burn + rev_wk - 1) // rev_wk + t_mvp, "Only pays back the pre-launch burn without ongoing weekly burn."),
                  (w1 + 1, "Off by one week."),
                  (max(1, w1 - 1), "Off by one week too early."),
                  (t_mvp + (t_mvp * burn) // (rev_wk - burn), "Miscomputes the pre-launch burn term.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="ceiling formula vs week-by-week sim",
                    solution=f"({w1} - {t_mvp}) * {rev_wk} = {(w1-t_mvp)*rev_wk} >= {w1} * {burn} = {w1*burn}; break-even at week {ans}.")


# ---------------------------------------------------------------- 14. fnd_scoping_an_mvp
def build_scoping_mvp(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    feats = [
        ("Auth", True, rng.randint(2, 4), rng.randint(15, 25)),
        ("Core Workflow", True, rng.randint(4, 7), rng.randint(30, 45)),
        ("Analytics", False, rng.randint(3, 5), rng.randint(10, 20)),
        ("Dark Mode", False, rng.randint(2, 4), rng.randint(5, 12)),
        ("Billing Polish", False, rng.randint(3, 6), rng.randint(8, 18)),
    ]
    if kind == "core_days":
        d1 = sum(d for _, core, d, _ in feats if core)
        d2 = feats[0][2] + feats[1][2]
        if d1 != d2:
            return None
        ans = d1
        desc = "; ".join(f"{n} ({'core' if c else 'non-core'}, {d} days, value {v})" for n, c, d, v in feats)
        text = (f"To test a core hypothesis, an MVP must include only 'core' features and cut all 'non-core' features. "
                f"Backlog: {desc}. How many engineering days does the scoped MVP require?")
        parts = _parts(1, 2, 1, 1) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 2, 2)
        wrongs = [(sum(d for _, _, d, _ in feats), "Includes non-core features as well."),
                  (sum(d for _, c, d, _ in feats if not c), "Sums non-core features instead of core features."),
                  (d1 + feats[2][2], "Includes Analytics in the MVP."),
                  (d1 - 1, "Arithmetic slip.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="filter sum vs explicit core sum",
                    solution=f"Core features take {feats[0][2]} + {feats[1][2]} = {ans} days.")
    else:
        # % of total user value retained by core MVP
        core_v = sum(v for _, c, _, v in feats if c)
        tot_v = sum(v for _, _, _, v in feats)
        pct1 = Fraction(core_v * 100, tot_v)
        pct2 = (core_v / tot_v) * 100
        if abs(float(pct1) - pct2) > 1e-9:
            return None
        ans = _num(pct1, 1)
        desc = "; ".join(f"{n} ({'core' if c else 'non-core'}, {d} days, value {v})" for n, c, d, v in feats)
        text = (f"Backlog features: {desc}. If you scope the MVP to only core features, what percentage of total backlog value "
                f"is retained? Round to 1 decimal place.")
        parts = _parts(1, 2, 2, 2) if tier == "easy" else _parts(2, 2, 2, 3) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(100 - pct1, 1), "Reports the value cut instead of value retained."),
                  (_num(Fraction(sum(d for _, c, d, _ in feats if c) * 100, sum(d for _, _, d, _ in feats)), 1), "Computes percentage of days instead of value."),
                  (_num(Fraction(feats[1][3] * 100, tot_v), 1), "Includes only one core feature."),
                  (_num(ans + 5, 1), "Arithmetic slip.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="Fraction value share vs float",
                    solution=f"Core value = {core_v} out of {tot_v} -> {ans}%.")


# ---------------------------------------------------------------- 15. fnd_prioritising_roadmaps
def build_roadmaps(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    # 3 features with (name, CoD/week, duration_weeks)
    cods = rng.sample([10, 15, 20, 24, 30, 36], 3)
    durs = [rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 4)]
    items = [("A", cods[0], durs[0]), ("B", cods[1], durs[1]), ("C", cods[2], durs[2])]
    # Total delay cost for a sequence = sum over i of CoD_i * completion_time_i
    def delay_cost(seq):
        t, cost = 0, 0
        for _, cod, dur in seq:
            t += dur
            cost += cod * t
        return cost
    wsjf_seq = sorted(items, key=lambda x: (-Fraction(x[1], x[2]), x[0]))
    c_wsjf = delay_cost(wsjf_seq)
    c_brute = min(delay_cost(p) for p in permutations(items))
    if c_wsjf != c_brute:
        return None
    if kind == "min_delay":
        ans = c_wsjf
        desc = "; ".join(f"{n}: Cost of Delay ${c}k/wk, Duration {d} wks" for n, c, d in items)
        text = (f"A single engineering squad sequences 3 features sequentially using WSJF (Cost of Delay / Duration) to minimize "
                f"total delay cost (sum of each feature's CoD * its completion week). Features: {desc}. "
                f"What is the minimum total delay cost (in $k)?")
        parts = _parts(2, 2, 2, 2) if tier == "easy" else _parts(2, 2, 3, 3) if tier == "medium" else _parts(3, 3, 4, 3)
        worst = max(delay_cost(p) for p in permutations(items))
        by_cod = delay_cost(sorted(items, key=lambda x: -x[1]))
        wrongs = [(worst, "Sequences in worst order (lowest WSJF first)."),
                  (by_cod if by_cod != c_wsjf else c_wsjf + 20, "Sorts by Cost of Delay alone without dividing by Duration."),
                  (sum(c * d for _, c, d in items), "Ignores waiting time of earlier features."),
                  (c_wsjf + 15, "Arithmetic error in cumulative completion weeks.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="WSJF sort vs all permutations",
                    solution=f"WSJF order {[x[0] for x in wsjf_seq]} gives total delay cost ${ans}k.")
    else:
        # Highest WSJF score
        scores = [Fraction(c, d) for _, c, d in items]
        best1 = max(scores)
        best2 = Fraction(wsjf_seq[0][1], wsjf_seq[0][2])
        if best1 != best2:
            return None
        ans = _num(best1, 2)
        desc = "; ".join(f"{n}: CoD={c}, Duration={d}" for n, c, d in items)
        text = (f"Compute WSJF = (Cost of Delay / Duration) for three roadmap items: {desc}. "
                f"What is the highest WSJF score? Round to 2 decimal places.")
        parts = _parts(1, 1, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 2, 2, 3)
        others = sorted({_num(s, 2) for s in scores if s != best1}, reverse=True)
        wrongs = [(v, "Selects a lower-WSJF item.") for v in others]
        wrongs.append((_num(max(c * d for _, c, d in items), 2), "Multiplies CoD by Duration instead of dividing."))
        wrongs.append((_num(best1 + 2, 2), "Arithmetic error."))
        return dict(text=text, answer=ans, tol=0.01, parts=parts, wrongs=wrongs, by="max Fraction vs top WSJF item",
                    solution=f"Highest WSJF is {wsjf_seq[0][1]}/{wsjf_seq[0][2]} = {ans}.")


# ---------------------------------------------------------------- 16. fnd_riskiest_assumption
def build_riskiest(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    p_fail = rng.choice([0.3, 0.4, 0.5, 0.6, 0.7])
    loss = rng.choice([40000, 60000, 80000, 100000])
    test_cost = rng.choice([2000, 4000, 5000])
    if kind == "ev_save":
        # Expected value of testing before building = P(fail) * loss - test_cost
        ev1 = Fraction(str(p_fail)) * loss - test_cost
        ev2 = (p_fail * (loss - test_cost)) + ((1 - p_fail) * (-test_cost))
        if abs(float(ev1) - ev2) > 1e-6:
            return None
        ans = _num(ev1, 0)
        text = (f"An assumption has a {int(p_fail*100)}% probability of being false; if false after building, it wastes ${loss}. "
                f"Running a validation test upfront costs ${test_cost} and avoids the ${loss} waste whenever the assumption is false. "
                f"What is the expected net savings (in dollars) of running the test?")
        parts = _parts(2, 1, 2, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(p_fail * loss, 0), "Forgets to subtract the test cost."),
                  (_num((1 - p_fail) * loss - test_cost, 0), "Uses P(true) instead of P(false)."),
                  (_num(loss - test_cost, 0), "Assumes the assumption fails with 100% certainty."),
                  (_num(p_fail * (loss - test_cost), 0), "Applies P(false) to the test cost too.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="expected loss minus cost vs decision tree",
                    solution=f"{p_fail} * ${loss} - ${test_cost} = ${ans}.")
    else:
        # Rank 3 assumptions by Risk = Impact * (1 - Confidence)
        impacts = rng.sample([6, 8, 9, 10], 3)
        confs = [rng.choice([0.2, 0.3, 0.4]), rng.choice([0.4, 0.5, 0.6]), rng.choice([0.6, 0.7, 0.8])]
        risks = [Fraction(imp) * (1 - Fraction(str(c))) for imp, c in zip(impacts, confs)]
        if len(set(risks)) != 3:
            return None
        best1 = max(risks)
        best2 = max(imp * (1 - c) for imp, c in zip(impacts, confs))
        if abs(float(best1) - best2) > 1e-9:
            return None
        ans = _num(best1, 2)
        desc = "; ".join(f"A{idx+1}: Impact {imp}, Confidence {int(c*100)}%" for idx, (imp, c) in enumerate(zip(impacts, confs)))
        text = (f"Using Risk = Impact * (1 - Confidence), evaluate three assumptions: {desc}. "
                f"What is the Risk score of the riskiest assumption? Round to 2 decimal places.")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 2, 3, 3)
        wrongs = [(_num(r, 2), "Picks a lower-risk assumption.") for r in sorted(risks, reverse=True)[1:]]
        wrongs.append((_num(max(imp * c for imp, c in zip(impacts, confs)), 2), "Multiplies by Confidence instead of (1 - Confidence)."))
        wrongs.append((_num(best1 + 1, 2), "Arithmetic slip."))
        return dict(text=text, answer=ans, tol=0.01, parts=parts, wrongs=wrongs, by="Fraction risk vs float risk",
                    solution=f"Risk scores = {[ _num(r,2) for r in risks ]}; highest = {ans}.")


# ---------------------------------------------------------------- 17. fnd_assumption_mapping
def build_assumption_map(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    n_items = 5 if tier == "easy" else 6 if tier == "medium" else 7
    # Importance (1..5), Evidence (1..5). Test Now: Imp >= 4 and Ev <= 2
    rows = [(f"H{k+1}", rng.randint(1, 5), rng.randint(1, 5), rng.choice([2, 3, 4, 5])) for k in range(n_items)]
    test_now1 = [r for r in rows if r[1] >= 4 and r[2] <= 2]
    test_now2 = [r for r in rows if not (r[1] < 4 or r[2] > 2)]
    if test_now1 != test_now2 or len(test_now1) == 0:
        return None
    if kind == "count":
        ans = len(test_now1)
        desc = "; ".join(f"{name} (Imp={imp}, Ev={ev})" for name, imp, ev, _ in rows)
        text = (f"In a 2x2 Assumption Map, an assumption falls in 'Test Now' if Importance >= 4 AND Evidence <= 2 (on 1-5 scales). "
                f"Assumptions: {desc}. How many assumptions belong in 'Test Now'?")
        parts = _parts(1, 2, 1, 1) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 2, 2)
        imp_only = sum(1 for r in rows if r[1] >= 4)
        or_rule = sum(1 for r in rows if r[1] >= 4 or r[2] <= 2)
        wrongs = [(imp_only if imp_only != ans else ans + 1, "Counts all High-Importance items regardless of Evidence."),
                  (or_rule if or_rule != ans else ans + 2, "Uses OR instead of AND."),
                  (n_items - ans if n_items - ans != ans else max(0, ans - 1), "Counts items outside 'Test Now'."),
                  (max(0, ans - 1) if ans > 1 else ans + 1, "Off by one.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="conjunction filter vs De Morgan filter",
                    solution=f"'Test Now' items (Imp>=4, Ev<=2): {[r[0] for r in test_now1]} -> count = {ans}.")
    else:
        # Total test days for 'Test Now' items
        days1 = sum(r[3] for r in test_now1)
        days2 = sum(d for _, imp, ev, d in rows if imp >= 4 and ev <= 2)
        if days1 != days2:
            return None
        ans = days1
        desc = "; ".join(f"{name} (Imp={imp}, Ev={ev}, {d} days)" for name, imp, ev, d in rows)
        text = (f"In a 2x2 Assumption Map, 'Test Now' requires Importance >= 4 and Evidence <= 2. "
                f"Assumptions: {desc}. How many total test days are needed to test all 'Test Now' assumptions?")
        parts = _parts(1, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(sum(r[3] for r in rows), "Sums test days for all assumptions."),
                  (sum(r[3] for r in rows if r[1] >= 4), "Includes High-Importance items that already have high Evidence."),
                  (days1 + 3, "Arithmetic slip."),
                  (max(1, days1 - 2), "Misses a 'Test Now' item.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="list filter sum vs generator sum",
                    solution=f"'Test Now' items require {days1} days total.")


# ---------------------------------------------------------------- 18. fnd_early_adopters
def build_early_adopters(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    n0 = rng.choice([50, 100, 200])
    if kind == "viral_gen":
        invites = rng.choice([2, 3, 4])
        conv = rng.choice([0.1, 0.2, 0.25])
        k = Fraction(invites) * Fraction(str(conv))
        if k >= 1:
            return None
        gens = 2 if tier == "easy" else 3 if tier == "medium" else 4
        # Iterative generation sum
        tot1, cur = Fraction(n0), Fraction(n0)
        for _ in range(gens):
            cur *= k
            tot1 += cur
        # Geometric series: n0 * (1 - k^(gens+1)) / (1 - k)
        tot2 = Fraction(n0) * (1 - k ** (gens + 1)) / (1 - k)
        if tot1 != tot2:
            return None
        ans = _num(tot1, 1)
        text = (f"A product starts with {n0} early adopters (generation 0). Each user invites {invites} peers, and {int(conv*100)}% "
                f"of invited peers join in the next generation. How many total users (generations 0 through {gens}) have joined? "
                f"Round to 1 decimal place.")
        parts = _parts(1, 1, 2, 2) if tier == "easy" else _parts(2, 2, 2, 3) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(n0 * (k ** gens), 1), "Reports only generation g instead of cumulative total."),
                  (_num(n0 + n0 * k * gens, 1), "Adds linear referrals instead of compounding across generations."),
                  (_num(Fraction(n0) / (1 - k), 1), "Uses the infinite-generation limit instead of stopping at generation g."),
                  (_num(tot1 - n0, 1), "Excludes the initial early adopters (generation 0).")]
        return dict(text=text, answer=ans, tol=0.1, parts=parts, wrongs=wrongs, by="generation loop vs geometric series",
                    solution=f"Viral coefficient K = {invites}*{conv} = {float(k):.2f}. Sum over 0..{gens} = {ans}.")
    else:
        # Infinite steady-state reach N0 / (1 - K)
        invites = rng.choice([2, 3, 4])
        conv = rng.choice([0.1, 0.15, 0.2, 0.25])
        k = Fraction(invites) * Fraction(str(conv))
        if k >= 1:
            return None
        tot1 = Fraction(n0) / (1 - k)
        tot2 = n0 / (1.0 - float(k))
        if abs(float(tot1) - tot2) > 1e-6:
            return None
        ans = _num(tot1, 1)
        text = (f"Starting with {n0} early adopters, each user brings K = {invites} * {conv} = {float(k):.2f} new users "
                f"across subsequent generations. Under the geometric series limit N0 / (1 - K), what is the total steady-state "
                f"user base? Round to 1 decimal place.")
        parts = _parts(1, 1, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 2, 3, 3)
        wrongs = [(_num(n0 * (1 + float(k)), 1), "Stops after only 1 referral generation."),
                  (_num(Fraction(n0) / k, 1), "Divides by K instead of (1 - K)."),
                  (_num(tot1 - n0, 1), "Subtracts initial N0."),
                  (_num(ans + 25, 1), "Arithmetic error.")]
        return dict(text=text, answer=ans, tol=0.1, parts=parts, wrongs=wrongs, by="Fraction 1/(1-K) vs float",
                    solution=f"K = {float(k):.2f}; {n0} / (1 - {float(k):.2f}) = {ans}.")


# ---------------------------------------------------------------- 19. fnd_content_and_seo
def build_seo(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    vol = rng.choice([2000, 4000, 5000, 8000])
    ctr = rng.choice([0.05, 0.10, 0.15])
    s_rate = rng.choice([0.05, 0.10])
    p_rate = rng.choice([0.20, 0.25])
    monthly_cust = Fraction(vol) * Fraction(str(ctr)) * Fraction(str(s_rate)) * Fraction(str(p_rate))
    if monthly_cust <= 0:
        return None
    cost = rng.choice([600, 1200, 1800, 2400])
    months = rng.choice([6, 12])
    if kind == "seo_cac":
        tot_cust = monthly_cust * months
        cac1 = Fraction(cost) / tot_cust
        cac2 = (cost / months) / float(monthly_cust)
        if abs(float(cac1) - cac2) > 1e-6:
            return None
        ans = _num(cac1, 2)
        text = (f"An SEO guide costs ${cost} to produce and targets a keyword with {vol} monthly searches. "
                f"At {int(ctr*100)}% CTR, {int(s_rate*100)}% visitor-to-signup, and {int(p_rate*100)}% signup-to-paid, "
                f"what is the amortized SEO CAC (in dollars per customer) over {months} months? Round to 2 decimal places.")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 3) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(_num(Fraction(cost) / monthly_cust, 2), "Computes 1-month CAC instead of amortizing over T months."),
                  (_num(Fraction(cost) / (Fraction(vol) * Fraction(str(ctr)) * months), 2), "Computes cost per click instead of cost per paid customer."),
                  (_num(cac1 * 2, 2), "Halves customer count."),
                  (_num(cac1 / 2, 2), "Doubles customer count.")]
        return dict(text=text, answer=ans, tol=0.02, parts=parts, wrongs=wrongs, by="total cust division vs monthly cost/cust",
                    solution=f"Monthly customers = {float(monthly_cust):.2f}; over {months} mo = {float(tot_cust):.2f}; CAC = ${ans}.")
    else:
        # Break-even months vs paid CAC
        paid_cac = rng.choice([60, 80, 100, 120])
        # cost / (months * monthly_cust) <= paid_cac => months >= cost / (monthly_cust * paid_cac)
        exact_m = Fraction(cost) / (monthly_cust * paid_cac)
        m1 = (exact_m.numerator + exact_m.denominator - 1) // exact_m.denominator
        m2 = next(m for m in range(1, 200) if Fraction(cost, m) <= monthly_cust * paid_cac)
        if m1 != m2:
            return None
        ans = m1
        text = (f"An SEO article costs ${cost} upfront and brings {float(monthly_cust):.1f} paid customers per month "
                f"(from {vol} searches, {int(ctr*100)}% CTR, {int(s_rate*100)}% signup, {int(p_rate*100)}% paid). "
                f"Paid ads have a steady CAC of ${paid_cac}. After how many integer months does the SEO article's "
                f"cumulative CAC drop to or below ${paid_cac}?")
        parts = _parts(2, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 3) if tier == "medium" else _parts(3, 3, 4, 3)
        wrongs = [(m1 + 1, "Off by one month."),
                  (max(1, m1 - 1), "Off by one month too early."),
                  (cost // paid_cac, "Assumes 1 customer per month."),
                  (m1 * 2, "Doubles break-even time.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="Fraction ceil vs month search",
                    solution=f"Need m * {float(monthly_cust):.1f} >= {cost}/{paid_cac} -> m = {ans} months.")


# ---------------------------------------------------------------- 20. fnd_problem_solution_fit
def build_psf(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    total = rng.choice([40, 50, 80, 100])
    very = rng.randint(int(total * 0.25), int(total * 0.55))
    somewhat = rng.randint(5, total - very - 5)
    not_dis = total - very - somewhat
    if kind == "ellis_pct":
        pct1 = Fraction(very * 100, total)
        pct2 = (very / total) * 100
        if abs(float(pct1) - pct2) > 1e-9:
            return None
        ans = _num(pct1, 1)
        text = (f"In a Sean Ellis Problem-Solution Fit survey (40% 'Very disappointed' benchmark), {total} active users respond: "
                f"{very} 'Very disappointed', {somewhat} 'Somewhat disappointed', and {not_dis} 'Not disappointed'. "
                f"What is the Sean Ellis score (%)? Round to 1 decimal place.")
        parts = _parts(1, 1, 1, 1) if tier == "easy" else _parts(2, 2, 1, 2) if tier == "medium" else _parts(3, 2, 2, 2)
        wrongs = [(_num(Fraction((very + somewhat) * 100, total), 1), "Includes 'Somewhat disappointed' in the numerator."),
                  (_num(Fraction(very * 100, very + somewhat), 1), "Excludes 'Not disappointed' from the denominator."),
                  (_num(100 - pct1, 1), "Reports the complement."),
                  (_num(ans + 5, 1), "Arithmetic slip.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="Fraction pct vs float pct",
                    solution=f"{very} / {total} * 100 = {ans}%.")
    else:
        # Minimum additional 'Very disappointed' users (out of new or converted from Somewhat) to reach >= 40%
        if very * 100 >= 40 * total:
            very = int(total * 0.30)
            somewhat = total - very - not_dis
        # Convert x 'Somewhat' -> 'Very' (total stays fixed): (very + x) / total >= 0.40
        need1 = ((40 * total + 99) // 100) - very
        need2 = next(x for x in range(1, total) if (very + x) * 100 >= 40 * total)
        if need1 != need2 or need1 <= 0:
            return None
        ans = need1
        text = (f"A {total}-user Sean Ellis survey has {very} 'Very disappointed', {somewhat} 'Somewhat disappointed', and "
                f"{not_dis} 'Not disappointed'. Keeping total respondents fixed at {total}, how many 'Somewhat disappointed' users "
                f"would need to become 'Very disappointed' to reach at least the 40% Problem-Solution Fit threshold?")
        parts = _parts(2, 1, 2, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(int(0.4 * total), "Reports the 40% target count instead of the additional users needed."),
                  (need1 + 2, "Overestimates needed conversions."),
                  (max(1, need1 - 1), "Underestimates by 1 (below 40%)."),
                  (somewhat, "Assumes all 'Somewhat disappointed' users must convert.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="ceiling target-very vs iterative search",
                    solution=f"40% of {total} is {(40*total+99)//100}; minus {very} = {ans} more 'Very disappointed' responses.")


SKILLS = {
    "fnd_kano_model": (build_kano, ["classify", "coeff"]),
    "fnd_prioritising_moscow": (build_moscow, ["capacity", "60_20_20"]),
    "fnd_willingness_to_pay": (build_wtp, ["van_westendorp", "profit_max"]),
    "fnd_forces_of_progress_push_pull_anxiety_habit": (build_forces, ["margin", "intervention"]),
    "fnd_channel_selection": (build_channel, ["cac", "net_contrib"]),
    "fnd_follow_ups": (build_followups, ["cum_rate", "total_replies"]),
    "fnd_cold_outreach": (build_cold_outreach, ["deals", "emails_needed"]),
    "fnd_traction_story": (build_traction, ["cmgr", "ratio_nrr"]),
    "fnd_market_segmentation": (build_segmentation, ["count", "rev_diff"]),
    "fnd_picking_a_segment_personas": (build_personas, ["ev", "constrained"]),
    "fnd_a_first_version_onboarding": (build_onboarding, ["funnel", "lift"]),
    "fnd_a_first_version_iterating": (build_iterating, ["compound_lift", "fast_vs_big"]),
    "fnd_shipping_fast": (build_shipping_fast, ["net_cash", "breakeven"]),
    "fnd_scoping_an_mvp": (build_scoping_mvp, ["core_days", "value_pct"]),
    "fnd_prioritising_roadmaps": (build_roadmaps, ["min_delay", "max_wsjf"]),
    "fnd_riskiest_assumption": (build_riskiest, ["ev_save", "risk_score"]),
    "fnd_assumption_mapping": (build_assumption_map, ["count", "days"]),
    "fnd_early_adopters": (build_early_adopters, ["viral_gen", "steady_state"]),
    "fnd_content_and_seo": (build_seo, ["seo_cac", "breakeven"]),
    "fnd_problem_solution_fit": (build_psf, ["ellis_pct", "to_40"]),
}

HINTS = {
    ("fnd_kano_model", "classify"): ("Match the Functional and Dysfunctional pair against the Kano rules.",
                                     "Check for Questionable (both Like or both Dislike) and Reverse first, then Like+Dislike (O), Like+other (A), other+Dislike (M), else Indifferent (I)."),
    ("fnd_kano_model", "coeff"): ("Use (A + O) for Better and -(O + M) for Worse, divided by A + O + M + I.",
                                  "Sum A + O + M + I for the denominator, then divide (A + O) for Better or -(O + M) for Worse."),
    ("fnd_prioritising_moscow", "capacity"): ("Pack Must-haves first, then Should-haves by value, then Could-haves; skip Won't-haves.",
                                              "Subtract Must-have points from capacity, then greedily add Should-haves and Could-haves in descending value order while ignoring Won't-haves."),
    ("fnd_prioritising_moscow", "60_20_20"): ("Compare Must-have points against 60% of total release capacity.",
                                              "Multiply total capacity by 0.60 and take the difference from the current Must-have points."),
    ("fnd_willingness_to_pay", "van_westendorp"): ("Interpolate linearly where the Too Cheap and Too Expensive percentages cross.",
                                                   "Find fraction t = (TooCheap1 - TooExp1) / ((TooExp2 - TooExp1) + (TooCheap1 - TooCheap2)), then compute P1 + t * (P2 - P1)."),
    ("fnd_willingness_to_pay", "profit_max"): ("Compute (Price - MarginalCost) * Buyers at each price tier and pick the highest.",
                                               "For each price, subtract marginal cost, multiply by the number of buyers willing to pay at least that price, and choose the price with max profit."),
    ("fnd_forces_of_progress_push_pull_anxiety_habit", "margin"): ("Sum motivating forces (Push + Pull) and subtract resisting forces (Anxiety + Habit) and threshold.",
                                                                   "Compute (Push + Pull) - (Anxiety + Habit) and subtract any stated switching threshold."),
    ("fnd_forces_of_progress_push_pull_anxiety_habit", "intervention"): ("Anxiety must drop enough that Anxiety + Habit is strictly below Push + Pull.",
                                                                         "Find (Anxiety + Habit) - (Push + Pull) and add 1 so motivating forces strictly exceed resisting forces."),
    ("fnd_channel_selection", "cac"): ("Multiply leads by both conversion rates to get paid customers, then divide spend.",
                                       "Compute paid_customers = leads * trial_rate * paid_rate, then divide total spend by paid_customers."),
    ("fnd_channel_selection", "net_contrib"): ("Find each channel's CAC from its funnel, subtract from LTV, and pick the larger.",
                                               "For each channel, divide spend by (leads * trial_rate * paid_rate) to get CAC, compute LTV - CAC, and select the higher value."),
    ("fnd_follow_ups", "cum_rate"): ("Multiply the non-response probabilities across touches, then subtract from 1.",
                                     "Compute (1 - r1) * (1 - r2) * ... to get the fraction who never reply, then subtract from 1 and multiply by 100."),
    ("fnd_follow_ups", "total_replies"): ("Apply each follow-up's reply rate only to the remaining non-responders.",
                                          "Multiply N by r1 for touch 1 replies, then apply r2 to the remaining non-responders, repeating for each touch and summing."),
    ("fnd_cold_outreach", "deals"): ("Multiply sent emails by (1 - bounce), reply, booking, and close rates.",
                                     "First compute delivered = sent * (1 - bounce_rate), then multiply sequentially by reply rate, booking rate, and close rate."),
    ("fnd_cold_outreach", "emails_needed"): ("Divide target deals by the end-to-end conversion rate and round up.",
                                             "Multiply (1 - bounce), reply, booking, and close rates for the per-email deal rate, divide target deals by it, and take the ceiling."),
    ("fnd_traction_story", "cmgr"): ("Compound starting MRR by (1 + growth_rate) for each month.",
                                     "Multiply starting MRR by (1 + monthly_growth_rate) raised to the number of months."),
    ("fnd_traction_story", "ratio_nrr"): ("Quick Ratio is (New + Expansion) / (Churn + Contraction); NRR excludes New MRR.",
                                          "For Quick Ratio divide gains by losses; for NRR compute (Start + Expansion - Contraction - Churn) / Start * 100."),
    ("fnd_market_segmentation", "count"): ("Multiply the base population sequentially by each segment filter percentage.",
                                           "Multiply the total population by each percentage filter in decimal form."),
    ("fnd_market_segmentation", "rev_diff"): ("Compute Buyers * CaptureRate * ACV for each segment, then subtract.",
                                              "Multiply each segment's company count by its capture rate and ACV, then take the absolute difference."),
    ("fnd_picking_a_segment_personas", "ev"): ("Multiply Buyers * WinRate * NetMargin for each persona and pick the maximum.",
                                               "Compute expected net value for each of the three personas and select the largest."),
    ("fnd_picking_a_segment_personas", "constrained"): ("Filter out personas exceeding the max sales cycle before comparing EV.",
                                                        "Discard any persona with sales cycle above the limit, then compute Buyers * WinRate * Margin for the rest and take the max."),
    ("fnd_a_first_version_onboarding", "funnel"): ("Multiply the sequential step conversion rates together.",
                                                   "Convert each step percentage to a decimal, multiply all three together, and express the result as a percentage."),
    ("fnd_a_first_version_onboarding", "lift"): ("Compute activated users for baseline, Option A, and Option B, then compare gains.",
                                                 "Multiply signups by the three step rates for baseline, Option A (+15 pp on Step 1), and Option B (Step 2 = 100%), then subtract baseline from the larger."),
    ("fnd_a_first_version_iterating", "compound_lift"): ("Compound the baseline rate by (1 + relative_lift) for each cycle.",
                                                         "Multiply the starting conversion rate by (1 + relative_lift) raised to the number of iteration cycles."),
    ("fnd_a_first_version_iterating", "fast_vs_big"): ("Compound Plan A's fast lifts, compare to Plan B's single lift, and subtract.",
                                                       "Compute baseline * (1 + fast_lift)^cycles for Plan A and baseline * (1 + big_lift) for Plan B, then take the difference."),
    ("fnd_shipping_fast", "net_cash"): ("Burn is identical in both plans; only the extra weeks of revenue differ.",
                                        "Multiply the number of weeks saved by launching early by the weekly revenue."),
    ("fnd_shipping_fast", "breakeven"): ("Find the earliest week where (w - launch_week) * revenue >= w * burn.",
                                         "Solve w * (revenue - burn) >= launch_week * revenue and round up to the next integer week."),
    ("fnd_scoping_an_mvp", "core_days"): ("Sum engineering days only for features tagged 'core'.",
                                          "Filter the backlog to core features and add their engineering days."),
    ("fnd_scoping_an_mvp", "value_pct"): ("Divide the sum of core feature values by total backlog value.",
                                          "Add the value of all core features, divide by the sum of all feature values, and multiply by 100."),
    ("fnd_prioritising_roadmaps", "min_delay"): ("Order features by descending Cost of Delay / Duration (WSJF), then sum CoD * completion week.",
                                                 "Compute WSJF = CoD / Duration for each feature, sort descending, accumulate completion weeks, and sum CoD * completion_week."),
    ("fnd_prioritising_roadmaps", "max_wsjf"): ("Divide each feature's Cost of Delay by its Duration and pick the highest.",
                                                "Compute CoD / Duration for all three features and report the largest value."),
    ("fnd_riskiest_assumption", "ev_save"): ("Expected savings equal P(false) * build_waste minus upfront test cost.",
                                             "Multiply the failure probability by the wasted build cost, then subtract the test cost."),
    ("fnd_riskiest_assumption", "risk_score"): ("Compute Impact * (1 - Confidence) for each assumption and pick the max.",
                                                "For each assumption, multiply Impact by (1 - Confidence) and return the highest score."),
    ("fnd_assumption_mapping", "count"): ("Count assumptions meeting both Importance >= 4 and Evidence <= 2.",
                                          "Check each assumption against both thresholds (Imp >= 4 and Ev <= 2) and count those that satisfy both."),
    ("fnd_assumption_mapping", "days"): ("Filter to Importance >= 4 and Evidence <= 2, then sum their test days.",
                                         "Identify every assumption with Imp >= 4 and Ev <= 2, then add up their required test days."),
    ("fnd_early_adopters", "viral_gen"): ("Compute K = invites * conversion, then sum N0 * K^i for each generation.",
                                          "Find K = invites * conv, start with N0 at generation 0, multiply by K for each new generation, and sum all generations."),
    ("fnd_early_adopters", "steady_state"): ("Apply the geometric series limit N0 / (1 - K).",
                                             "Divide the initial early adopter count N0 by (1 - K)."),
    ("fnd_content_and_seo", "seo_cac"): ("Find total organic customers over T months, then divide production cost by that total.",
                                         "Multiply search volume * CTR * signup * paid * months to get total customers, then divide upfront article cost by that count."),
    ("fnd_content_and_seo", "breakeven"): ("Find the smallest integer months where cost / (months * monthly_customers) <= paid_CAC.",
                                           "Divide upfront cost by (monthly_customers * paid_CAC) and round up to the next integer month."),
    ("fnd_problem_solution_fit", "ellis_pct"): ("Divide 'Very disappointed' responses by total respondents.",
                                                "Take the count of 'Very disappointed' users, divide by all respondents, and multiply by 100."),
    ("fnd_problem_solution_fit", "to_40"): ("Find ceil(0.40 * total) and subtract current 'Very disappointed' count.",
                                            "Multiply total respondents by 0.40, round up to an integer, and subtract the current 'Very disappointed' count."),
}


def build(seed=0):
    return run_family(FAMILY, SKILLS, seed, HINTS)


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    write_items(FAMILY, generate())
