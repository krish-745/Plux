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


# ---------------------------------------------------------------- 6. fnd_jtbd_framework
def build_jtbd(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "opp_score":
        imp = rng.randint(5, 10)
        sat = rng.randint(1, 9)
        s1 = imp + max(imp - sat, 0)
        s2 = (2 * imp - sat) if imp > sat else imp
        if s1 != s2:
            return None
        ans = s1
        text = (f"Under the JTBD Opportunity Score formula Opportunity = Importance + max(Importance - Satisfaction, 0) "
                f"(on 1-10 scales), a customer outcome has Importance = {imp} and Satisfaction = {sat}. "
                f"What is its Opportunity Score?")
        parts = _parts(1, 1, 1, 1) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 2, 3, 2)
        wrongs = [(imp + (imp - sat) if imp < sat else imp + sat, "Forgets the max(..., 0) floor or adds Satisfaction."),
                  (max(imp - sat, 0), "Computes only the gap without adding Importance."),
                  (imp + sat, "Adds Importance and Satisfaction directly."),
                  (s1 + 2, "Arithmetic slip.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="max-gap formula vs piecewise check",
                    solution=f"{imp} + max({imp} - {sat}, 0) = {ans}.")
    else:
        # Table of 4 outcomes, pick the highest Opportunity Score
        rows = []
        for idx in range(4):
            imp = rng.randint(6, 10)
            sat = rng.randint(2, 9)
            rows.append((f"Outcome {chr(65+idx)}", imp, sat, imp + max(imp - sat, 0)))
        scores = [r[3] for r in rows]
        if scores.count(max(scores)) != 1:
            return None
        best1 = max(rows, key=lambda r: r[3])[0]
        best2 = rows[scores.index(max(scores))][0]
        if best1 != best2:
            return None
        ans = best1
        tbl = "; ".join(f"{n}: Imp={i}, Sat={s}" for n, i, s, _ in rows)
        text = (f"Using the JTBD Opportunity Score = Importance + max(Importance - Satisfaction, 0), evaluate four outcomes: "
                f"{tbl}. Which outcome is the top underserved opportunity?")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(n, "Has a lower JTBD Opportunity Score.") for n, _, _, _ in rows if n != ans]
        return dict(text=text, answer=ans, mcq_only=True, parts=parts, wrongs=wrongs, by="max-key vs index-max",
                    solution=f"Opportunity scores are { {n: sc for n, _, _, sc in rows} }; highest is {ans}.")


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
    min_tam = rng.choice([200, 300, 400])  # $k
    if kind == "pick_segment":
        # 4 segments: Homogeneous?, Accessible?, TAM ($k), LTV/CAC ratio >= 3
        cands = [
            ("Segment A", True, True, min_tam + rng.choice([100, 150, 200]), rng.choice([3.5, 4.0, 4.5]), True),
            ("Segment B", False, True, min_tam + 300, 5.0, False),       # fails Homogeneous
            ("Segment C", True, False, min_tam + 250, 4.2, False),       # fails Accessible
            ("Segment D", True, True, min_tam - 50, 4.0, False),         # fails Substantial TAM
        ]
        if tier == "hard":
            cands[3] = ("Segment D", True, True, min_tam + 100, 2.2, False)  # fails LTV/CAC >= 3
        def ok(hom, acc, tam, ltv_cac):
            return hom and acc and tam >= min_tam and ltv_cac >= 3.0
        v1 = [n for n, hom, acc, tam, lc, _ in cands if ok(hom, acc, tam, lc)]
        v2 = [n for n, _, _, _, _, flag in cands if flag]
        if len(v1) != 1 or v1 != v2:
            return None
        ans = v1[0]
        rng.shuffle(cands)
        tbl = "; ".join(f"{n}: Homogeneous={'Yes' if h else 'No'}, Accessible={'Yes' if a else 'No'}, TAM=${t}k, LTV/CAC={lc}x"
                        for n, h, a, t, lc, _ in cands)
        text = (f"A segmentation gate requires ALL four criteria: Homogeneous need = Yes, Accessible channel = Yes, "
                f"Substantial TAM >= ${min_tam}k, and LTV/CAC >= 3.0x. Candidates: {tbl}. "
                f"Which segment passes the segmentation gate?")
        parts = _parts(1, 2, 1, 1) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 2)
        wrongs = [(n, "Fails one of the four segmentation viability criteria.") for n, _, _, _, _, _ in cands if n != ans]
        return dict(text=text, answer=ans, mcq_only=True, parts=parts, wrongs=wrongs, by="4-gate filter vs flag",
                    solution=f"Only {ans} satisfies Homogeneous=Yes, Accessible=Yes, TAM >= ${min_tam}k, and LTV/CAC >= 3.0x.")
    else:
        # Total addressable profit across all segments passing the MASDA gate
        rows = [(f"Seg {k+1}", rng.choice([True, True, False]), rng.choice([True, True, False]),
                 rng.choice([150, 250, 350, 500]), rng.choice([0.2, 0.4, 0.5])) for k in range(4)]
        qual1 = [int(tam * m) for _, hom, acc, tam, m in rows if hom and acc and tam >= min_tam]
        qual2 = [int(Fraction(tam) * Fraction(str(m))) for _, hom, acc, tam, m in rows if not (not hom or not acc or tam < min_tam)]
        if qual1 != qual2 or not qual1:
            return None
        ans = sum(qual1)
        tbl = "; ".join(f"{n}: Homogeneous={'Yes' if h else 'No'}, Accessible={'Yes' if a else 'No'}, TAM=${t}k, Margin={int(m*100)}%"
                        for n, h, a, t, m in rows)
        text = (f"Under a market segmentation rule, a segment qualifies only if Homogeneous = Yes, Accessible = Yes, and "
                f"TAM >= ${min_tam}k. Segments: {tbl}. What is the combined gross profit ($k) of all qualifying segments?")
        parts = _parts(1, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        all_prof = sum(int(tam * m) for _, _, _, tam, m in rows)
        wrongs = [(all_prof if all_prof != ans else ans + 100, "Includes disqualified segments."),
                  (sum(tam for _, h, a, tam, _ in rows if h and a and tam >= min_tam), "Sums TAM instead of gross profit."),
                  (max(qual1) if len(qual1) > 1 else ans + 50, "Takes only the largest qualifying segment instead of summing."),
                  (ans + 40, "Arithmetic slip.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="gate filter sum vs De Morgan Fraction sum",
                    solution=f"Qualifying segments contribute {qual1} -> total = ${ans}k.")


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


# ---------------------------------------------------------------- 12. fnd_pain_vs_nice_to_have
def build_pain_vs_nice(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    thresh = rng.choice([800, 1000, 1200])  # $/month pain cost threshold
    if kind == "pick_pain":
        # 4 problems: (name, freq/mo, cost/incident, easy_workaround)
        cands = [
            ("Problem A", rng.choice([5, 8, 10]), rng.choice([200, 250, 300]), False, True),
            ("Problem B", 2, 150, False, False),       # low monthly cost
            ("Problem C", 10, 200, True, False),       # has easy workaround -> nice-to-have
            ("Problem D", 1, 300, True, False),        # fails both
        ]
        def is_pain(freq, cost, easy_w):
            return (freq * cost >= thresh) and (not easy_w)
        v1 = [n for n, f, c, ew, _ in cands if is_pain(f, c, ew)]
        v2 = [n for n, _, _, _, flag in cands if flag]
        if len(v1) != 1 or v1 != v2:
            return None
        ans = v1[0]
        rng.shuffle(cands)
        tbl = "; ".join(f"{n}: {f}/mo, ${c}/incident, EasyWorkaround={'Yes' if ew else 'No'}"
                        for n, f, c, ew, _ in cands)
        text = (f"A founder classifies a problem as 'hair-on-fire pain' (vs nice-to-have) only if monthly pain cost "
                f"(Frequency * Cost) >= ${thresh} AND EasyWorkaround = No. Candidates: {tbl}. "
                f"Which problem is a true hair-on-fire pain?")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(n, "Has an easy workaround or monthly cost below the pain threshold.") for n, _, _, _, _ in cands if n != ans]
        return dict(text=text, answer=ans, mcq_only=True, parts=parts, wrongs=wrongs, by="pain threshold+workaround vs flag",
                    solution=f"Only {ans} has Frequency*Cost >= ${thresh}/mo and EasyWorkaround=No.")
    else:
        # Annualized pain cost (12 * freq * cost) of all qualifying hair-on-fire pains
        rows = [(f"P{k+1}", rng.choice([4, 6, 8, 10]), rng.choice([120, 150, 200, 250]), rng.choice([False, False, True]))
                for k in range(4)]
        qual1 = [12 * f * c for _, f, c, ew in rows if f * c >= thresh and not ew]
        qual2 = [sum(f * c for _ in range(12)) for _, f, c, ew in rows if not (f * c < thresh or ew)]
        if qual1 != qual2 or not qual1:
            return None
        ans = sum(qual1)
        tbl = "; ".join(f"{n}: {f}/mo, ${c}/incident, EasyWorkaround={'Yes' if ew else 'No'}"
                        for n, f, c, ew in rows)
        text = (f"Under a Pain-vs-Nice-to-Have rule, a problem qualifies as true pain only if (Freq * Cost) >= ${thresh}/mo "
                f"and EasyWorkaround = No. Problems: {tbl}. What is the total ANNUAL pain cost (in dollars) of all qualifying problems?")
        parts = _parts(1, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 3) if tier == "medium" else _parts(3, 3, 3, 3)
        all_ann = sum(12 * f * c for _, f, c, _ in rows)
        wrongs = [(ans // 12, "Reports monthly pain cost instead of annual (x12)."),
                  (all_ann if all_ann != ans else ans + 2400, "Includes nice-to-have problems that have easy workarounds or low cost."),
                  (sum(12 * f * c for _, f, c, ew in rows if f * c >= thresh), "Ignores the EasyWorkaround = No condition."),
                  (ans + 1200, "Arithmetic slip.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="12*monthly filter vs 12-month sum",
                    solution=f"Qualifying annual pain costs {qual1} sum to ${ans}.")


# ---------------------------------------------------------------- 13. fnd_competing_alternatives
def build_competing_alts(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "pick_alt":
        min_cov = rng.choice([75, 80, 85])
        # (name, 12mo_subscription, switching_cost, job_coverage_pct)
        cands = [
            ("Alt A", rng.choice([2400, 3000]), rng.choice([400, 600]), min_cov + 5, True),
            ("Alt B", 4200, 800, min_cov + 10, False),    # more expensive
            ("Alt C", 1200, 200, min_cov - 15, False),    # fails coverage
            ("Alt D", 3600, 1200, min_cov, False),        # more expensive
        ]
        def total_cost(sub, sw):
            return sub + sw
        elig = [(n, total_cost(sub, sw)) for n, sub, sw, cov, _ in cands if cov >= min_cov]
        best1 = min(elig, key=lambda x: x[1])[0]
        best2 = [n for n, _, _, _, flag in cands if flag][0]
        if best1 != best2:
            return None
        ans = best1
        rng.shuffle(cands)
        tbl = "; ".join(f"{n}: 12-mo cost ${sub}, switching cost ${sw}, job coverage {cov}%"
                        for n, sub, sw, cov, _ in cands)
        text = (f"A buyer chooses among competing alternatives using this rule: Job Coverage must be >= {min_cov}%, "
                f"and among qualifying options pick the lowest total first-year cost (12-mo cost + switching cost). "
                f"Alternatives: {tbl}. Which alternative wins?")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(n, "Fails minimum job coverage or has higher total first-year cost.") for n, _, _, _, _ in cands if n != ans]
        return dict(text=text, answer=ans, mcq_only=True, parts=parts, wrongs=wrongs, by="coverage filter + min TCO vs flag",
                    solution=f"Among options with coverage >= {min_cov}%, {ans} has the lowest 12-mo + switching cost.")
    else:
        # 12-month net savings of switching from manual spreadsheet alternative to new tool
        hrs_mo = rng.choice([10, 15, 20, 25])
        rate = rng.choice([40, 50, 60])
        old_tool_mo = rng.choice([0, 50, 100])
        new_price_mo = rng.choice([150, 200, 250])
        hrs_saved_pct = rng.choice([0.6, 0.8])
        switch_cost = rng.choice([300, 500, 800])
        old_yr = 12 * (hrs_mo * rate + old_tool_mo)
        new_yr = 12 * (hrs_mo * (1 - hrs_saved_pct) * rate + new_price_mo) + switch_cost
        sav1 = int(old_yr - new_yr)
        sav2 = int(12 * (hrs_mo * hrs_saved_pct * rate + old_tool_mo - new_price_mo) - switch_cost)
        if sav1 != sav2 or sav1 <= 0:
            return None
        ans = sav1
        text = (f"Currently, a team spends {hrs_mo} hrs/month on a manual spreadsheet (valued at ${rate}/hr) plus ${old_tool_mo}/mo in fees. "
                f"A new product costs ${new_price_mo}/mo, cuts manual hours by {int(hrs_saved_pct*100)}%, and has a one-time ${switch_cost} "
                f"switching cost. What is the net first-year savings (in dollars) compared to the manual alternative?")
        parts = _parts(2, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 3) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(sav1 + switch_cost, "Forgets to subtract the one-time switching cost."),
                  (int(12 * (hrs_mo * hrs_saved_pct * rate - new_price_mo)), "Omits old tool fee or switching cost."),
                  (sav1 // 12, "Reports monthly savings instead of first-year savings."),
                  (sav1 + 600, "Arithmetic error.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="TCO_old - TCO_new vs delta_mo*12 - switch",
                    solution=f"Old 12-mo cost = ${int(old_yr)}, New 12-mo cost = ${int(new_yr)}; net savings = ${ans}.")


# ---------------------------------------------------------------- 14. fnd_scoping_an_mvp
def build_scoping_mvp(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    # Features: (name, tests_riskiest_hyp?, manual_workaround_ok?, eng_days)
    feats = [
        ("Core Engine", True, False, rng.randint(4, 7)),
        ("Data Upload", True, False, rng.randint(2, 4)),
        ("Auto-Billing", False, True, rng.randint(3, 5)),
        ("Admin Dashboard", True, True, rng.randint(3, 6)),   # tests hyp BUT has manual workaround!
        ("Dark Theme", False, False, rng.randint(2, 4)),
    ]
    if kind == "mvp_days":
        # Rule: include ONLY features where tests_hyp == True AND manual_workaround_ok == False
        d1 = sum(d for _, th, mw, d in feats if th and not mw)
        d2 = feats[0][3] + feats[1][3]
        if d1 != d2:
            return None
        ans = d1
        desc = "; ".join(f"{n} (TestsHypothesis={'Yes' if th else 'No'}, ManualWorkaround={'Yes' if mw else 'No'}, {d} days)"
                         for n, th, mw, d in feats)
        text = (f"Under a lean MVP scoping rule, build ONLY features that test the riskiest hypothesis (TestsHypothesis=Yes) "
                f"AND cannot be faked manually (ManualWorkaround=No). Backlog: {desc}. "
                f"How many engineering days does the scoped MVP require?")
        parts = _parts(1, 2, 1, 2) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 2)
        wrongs = [(sum(d for _, th, _, d in feats if th), "Includes features that test the hypothesis even when a manual workaround exists."),
                  (sum(d for _, _, mw, d in feats if not mw), "Includes non-hypothesis features that lack a manual workaround."),
                  (sum(d for _, _, _, d in feats), "Builds the entire backlog without scoping."),
                  (d1 + 2, "Arithmetic slip.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="2-condition filter vs explicit core sum",
                    solution=f"Only Core Engine ({feats[0][3]}d) and Data Upload ({feats[1][3]}d) satisfy both rules -> {ans} days.")
    else:
        # Days saved by cutting non-MVP features (non-hypothesis OR manual workaround)
        tot = sum(d for _, _, _, d in feats)
        mvp = sum(d for _, th, mw, d in feats if th and not mw)
        cut1 = tot - mvp
        cut2 = sum(d for _, th, mw, d in feats if (not th) or mw)
        if cut1 != cut2:
            return None
        ans = cut1
        desc = "; ".join(f"{n} (TestsHypothesis={'Yes' if th else 'No'}, ManualWorkaround={'Yes' if mw else 'No'}, {d} days)"
                         for n, th, mw, d in feats)
        text = (f"An MVP scoping rule cuts any feature that either does NOT test the riskiest hypothesis (TestsHypothesis=No) "
                f"OR can be handled via a manual concierge workaround (ManualWorkaround=Yes). Backlog: {desc}. "
                f"How many engineering days are saved by cutting non-MVP features?")
        parts = _parts(1, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        wrongs = [(mvp, "Reports MVP days kept instead of days saved."),
                  (sum(d for _, th, _, d in feats if not th), "Cuts only non-hypothesis features, keeping manual-workaround features."),
                  (sum(d for _, _, mw, d in feats if mw), "Cuts only manual-workaround features."),
                  (tot, "Reports total backlog days.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="total-minus-MVP vs De Morgan cut sum",
                    solution=f"Cut features save {cut1} days out of {tot} total days.")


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
    if kind == "pick_adopter":
        # 4 prospect profiles: (name, AcutePain?, ActiveWorkaround?, AcceptsUnfinishedV1?, BudgetAuthority?)
        cands = [
            ("Prospect A", True, True, True, True, True),
            ("Prospect B", True, False, True, True, False),   # no active workaround (pain not urgent enough)
            ("Prospect C", True, True, False, True, False),   # demands polished v1 (mainstream, not early adopter)
            ("Prospect D", False, True, True, True, False),   # lacks acute pain
        ]
        if tier == "hard":
            cands[3] = ("Prospect D", True, True, True, False, False)  # lacks budget authority
        def is_ea(pain, work, beta, bud):
            return pain and work and beta and bud
        v1 = [n for n, p, w, b, a, _ in cands if is_ea(p, w, b, a)]
        v2 = [n for n, _, _, _, _, flag in cands if flag]
        if len(v1) != 1 or v1 != v2:
            return None
        ans = v1[0]
        rng.shuffle(cands)
        tbl = "; ".join(f"{n}: AcutePain={'Yes' if p else 'No'}, Workaround={'Yes' if w else 'No'}, AcceptsBeta={'Yes' if b else 'No'}, BudgetAuth={'Yes' if a else 'No'}"
                        for n, p, w, b, a, _ in cands)
        text = (f"An early-adopter scorecard requires ALL four signals: AcutePain=Yes, ActiveWorkaround=Yes, "
                f"AcceptsUnfinishedBeta=Yes, and BudgetAuthority=Yes. Profiles: {tbl}. "
                f"Which prospect is the true early adopter?")
        parts = _parts(1, 2, 1, 1) if tier == "easy" else _parts(2, 2, 2, 2) if tier == "medium" else _parts(3, 3, 3, 2)
        wrongs = [(n, "Missing one of the four early-adopter signals.") for n, _, _, _, _, _ in cands if n != ans]
        return dict(text=text, answer=ans, mcq_only=True, parts=parts, wrongs=wrongs, by="4-signal rule vs flag",
                    solution=f"Only {ans} exhibits all four early-adopter signals.")
    else:
        # Count qualifying early-adopter seats across 4 candidate teams
        min_pain = rng.choice([7, 8])
        rows = [(f"Team {k+1}", rng.randint(5, 10), rng.choice([True, True, False]), rng.choice([True, True, False]),
                 rng.choice([10, 15, 20, 25, 30])) for k in range(4)]
        qual1 = [seats for _, p, w, b, seats in rows if p >= min_pain and w and b]
        qual2 = [seats for _, p, w, b, seats in rows if not (p < min_pain or not w or not b)]
        if qual1 != qual2 or not qual1:
            return None
        ans = sum(qual1)
        tbl = "; ".join(f"{n}: Pain={p}/10, Workaround={'Yes' if w else 'No'}, AcceptsBeta={'Yes' if b else 'No'}, {s} seats"
                        for n, p, w, b, s in rows)
        text = (f"A team qualifies as an early adopter only if Pain >= {min_pain}/10, ActiveWorkaround = Yes, and "
                f"AcceptsBeta = Yes. Teams: {tbl}. How many total seats belong to qualifying early-adopter teams?")
        parts = _parts(1, 2, 2, 2) if tier == "easy" else _parts(2, 3, 2, 2) if tier == "medium" else _parts(3, 3, 3, 3)
        all_seats = sum(r[4] for r in rows)
        wrongs = [(all_seats if all_seats != ans else ans + 20, "Counts all teams regardless of early-adopter criteria."),
                  (sum(s for _, p, _, _, s in rows if p >= min_pain), "Checks Pain score only, ignoring workaround and beta readiness."),
                  (len(qual1), "Counts number of qualifying teams instead of total seats."),
                  (ans + 10, "Arithmetic slip.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="seat filter sum vs De Morgan sum",
                    solution=f"Qualifying teams have {qual1} seats -> total = {ans} seats.")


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


SKILLS = {
    "fnd_kano_model": (build_kano, ["classify", "coeff", "coeff"]),
    "fnd_prioritising_moscow": (build_moscow, ["capacity", "60_20_20"]),
    "fnd_willingness_to_pay": (build_wtp, ["van_westendorp", "profit_max"]),
    "fnd_forces_of_progress_push_pull_anxiety_habit": (build_forces, ["margin", "intervention"]),
    "fnd_channel_selection": (build_channel, ["cac", "net_contrib"]),
    "fnd_jtbd_framework": (build_jtbd, ["top_outcome", "opp_score", "opp_score"]),
    "fnd_cold_outreach": (build_cold_outreach, ["deals", "emails_needed"]),
    "fnd_traction_story": (build_traction, ["cmgr", "ratio_nrr"]),
    "fnd_market_segmentation": (build_segmentation, ["pick_segment", "viable_profit", "viable_profit"]),
    "fnd_picking_a_segment_personas": (build_personas, ["ev", "constrained"]),
    "fnd_a_first_version_onboarding": (build_onboarding, ["funnel", "lift"]),
    "fnd_pain_vs_nice_to_have": (build_pain_vs_nice, ["pick_pain", "annual_cost", "annual_cost"]),
    "fnd_competing_alternatives": (build_competing_alts, ["pick_alt", "tco_switch", "tco_switch"]),
    "fnd_scoping_an_mvp": (build_scoping_mvp, ["mvp_days", "cut_days"]),
    "fnd_prioritising_roadmaps": (build_roadmaps, ["min_delay", "max_wsjf"]),
    "fnd_riskiest_assumption": (build_riskiest, ["ev_save", "risk_score"]),
    "fnd_assumption_mapping": (build_assumption_map, ["count", "days"]),
    "fnd_early_adopters": (build_early_adopters, ["pick_adopter", "count_seats", "count_seats"]),
    "fnd_content_and_seo": (build_seo, ["seo_cac", "breakeven"]),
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
    ("fnd_jtbd_framework", "opp_score"): ("Opportunity equals Importance plus the positive gap between Importance and Satisfaction.",
                                          "Compute Importance - Satisfaction (clamped at 0 if negative), then add Importance."),
    ("fnd_jtbd_framework", "top_outcome"): ("Compute Importance + max(Importance - Satisfaction, 0) for each outcome and pick the max.",
                                            "Evaluate the Opportunity Score for all four outcomes in the table and select the outcome with the highest score."),
    ("fnd_cold_outreach", "deals"): ("Multiply sent emails by (1 - bounce), reply, booking, and close rates.",
                                     "First compute delivered = sent * (1 - bounce_rate), then multiply sequentially by reply rate, booking rate, and close rate."),
    ("fnd_cold_outreach", "emails_needed"): ("Divide target deals by the end-to-end conversion rate and round up.",
                                             "Multiply (1 - bounce), reply, booking, and close rates for the per-email deal rate, divide target deals by it, and take the ceiling."),
    ("fnd_traction_story", "cmgr"): ("Compound starting MRR by (1 + growth_rate) for each month.",
                                     "Multiply starting MRR by (1 + monthly_growth_rate) raised to the number of months."),
    ("fnd_traction_story", "ratio_nrr"): ("Quick Ratio is (New + Expansion) / (Churn + Contraction); NRR excludes New MRR.",
                                          "For Quick Ratio divide gains by losses; for NRR compute (Start + Expansion - Contraction - Churn) / Start * 100."),
    ("fnd_market_segmentation", "pick_segment"): ("Check all four segmentation criteria for every candidate segment.",
                                                  "Verify Homogeneous=Yes, Accessible=Yes, TAM >= minimum, and LTV/CAC >= 3.0x; only one segment passes all four."),
    ("fnd_market_segmentation", "viable_profit"): ("Filter to segments passing all three gates, then sum TAM * Margin.",
                                                   "Keep only segments with Homogeneous=Yes, Accessible=Yes, and TAM >= threshold, then multiply each one's TAM by its Margin and sum."),
    ("fnd_picking_a_segment_personas", "ev"): ("Multiply Buyers * WinRate * NetMargin for each persona and pick the maximum.",
                                               "Compute expected net value for each of the three personas and select the largest."),
    ("fnd_picking_a_segment_personas", "constrained"): ("Filter out personas exceeding the max sales cycle before comparing EV.",
                                                        "Discard any persona with sales cycle above the limit, then compute Buyers * WinRate * Margin for the rest and take the max."),
    ("fnd_a_first_version_onboarding", "funnel"): ("Multiply the sequential step conversion rates together.",
                                                   "Convert each step percentage to a decimal, multiply all three together, and express the result as a percentage."),
    ("fnd_a_first_version_onboarding", "lift"): ("Compute activated users for baseline, Option A, and Option B, then compare gains.",
                                                 "Multiply signups by the three step rates for baseline, Option A (+15 pp on Step 1), and Option B (Step 2 = 100%), then subtract baseline from the larger."),
    ("fnd_pain_vs_nice_to_have", "pick_pain"): ("True pain requires monthly cost >= threshold AND no easy workaround.",
                                                "Compute Frequency * Cost for each problem, rule out any with EasyWorkaround=Yes, and pick the one meeting the threshold."),
    ("fnd_pain_vs_nice_to_have", "annual_cost"): ("Filter to qualifying hair-on-fire pains first, then multiply monthly cost by 12.",
                                                  "Keep only problems with Freq * Cost >= threshold and EasyWorkaround=No, then sum 12 * Freq * Cost for those problems."),
    ("fnd_competing_alternatives", "pick_alt"): ("Filter by minimum job coverage first, then minimize 12-mo cost + switching cost.",
                                                 "Exclude any alternative below the minimum coverage percentage, then sum 12-mo cost and switching cost for the rest and pick the lowest."),
    ("fnd_competing_alternatives", "tco_switch"): ("Compare 12 months of the manual alternative against 12 months of the tool plus switching cost.",
                                                   "Compute 12*(hours*rate + old_fee) minus [12*(remaining_hours*rate + new_price) + switching_cost]."),
    ("fnd_scoping_an_mvp", "mvp_days"): ("Include only features with TestsHypothesis=Yes AND ManualWorkaround=No.",
                                         "Filter the backlog to features that both test the riskiest hypothesis and cannot be faked manually, then sum their engineering days."),
    ("fnd_scoping_an_mvp", "cut_days"): ("Cut any feature that fails TestsHypothesis OR has a manual workaround.",
                                         "Sum the engineering days of all features with TestsHypothesis=No or ManualWorkaround=Yes."),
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
    ("fnd_early_adopters", "pick_adopter"): ("An early adopter must show all four signals, including willingness to use an unfinished beta.",
                                              "Check AcutePain, ActiveWorkaround, AcceptsUnfinishedBeta, and BudgetAuthority for each prospect; pick the one with Yes on all four."),
    ("fnd_early_adopters", "count_seats"): ("Filter to teams meeting all three early-adopter criteria, then sum their seats.",
                                            "Keep only teams with Pain >= threshold, ActiveWorkaround=Yes, and AcceptsBeta=Yes, then add their seat counts."),
    ("fnd_content_and_seo", "seo_cac"): ("Find total organic customers over T months, then divide production cost by that total.",
                                         "Multiply search volume * CTR * signup * paid * months to get total customers, then divide upfront article cost by that count."),
    ("fnd_content_and_seo", "breakeven"): ("Find the smallest integer months where cost / (months * monthly_customers) <= paid_CAC.",
                                           "Divide upfront cost by (monthly_customers * paid_CAC) and round up to the next integer month."),
}


def build(seed=0):
    return run_family(FAMILY, SKILLS, seed, HINTS)


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    write_items(FAMILY, generate())
