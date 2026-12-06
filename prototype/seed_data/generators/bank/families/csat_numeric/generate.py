"""CSAT basic numeracy family (graph upsc, T245): percentages and ratios, rates and work, counting, data interpretation.

Code writes every stem and computes every key twice: a closed form and an independent second method (Fraction
arithmetic, brute-force simulation or enumeration). A draw whose two methods disagree, or whose distractors collide
with the key or each other, is dropped and drawn again. All four-option MCQs, as in the prelims paper II.
"""
import itertools
import math
import random
from fractions import Fraction as F

from bank.common import write_items

FAMILY = "csat_numeric"
SKILLS = ("ups_percentages_ratios", "ups_rates_work_time", "ups_counting", "ups_data_interpretation")


def fmt(x: F) -> str:
    x = F(x)
    if x.denominator == 1:
        return str(x.numerator)
    v = float(x)
    return f"{v:.2f}".rstrip("0").rstrip(".") if abs(v * 100 - round(v * 100)) < 1e-9 else f"{x.numerator}/{x.denominator}"


# Each builder returns (stem, key, [(distractor, reason) x3], solution, checked_by, parts) or raises ValueError.

def pct_change(r, level):
    base = r.choice([200, 250, 400, 500, 800, 1200])
    up, down = r.choice([10, 20, 25, 30, 40, 50]), r.choice([10, 20, 25, 30, 40])
    if level == 0:
        key = F(base) * (100 + up) / 100
        second = sum(F(base, 100) for _ in range(100 + up))
        stem = f"A town had {base} registered voters. The number rose by {up}%. How many voters are there now?"
        ds = [(F(base) + up, "added the percentage as a number"), (F(base) * up / 100, "gave only the increase"),
              (F(base) * (100 - up) / 100, "took a decrease instead of an increase")]
        sol = f"A rise of {up}% multiplies by {fmt(F(100 + up, 100))}: {base} × {fmt(F(100 + up, 100))} = {fmt(key)}."
    elif level == 1:
        key = F(100 + up, 100) * F(100 - down, 100) * 100 - 100
        price = F(100)
        price += price * up / 100
        price -= price * down / 100
        second = price - 100
        stem = (f"The price of a commodity rises by {up}% and then falls by {down}%. "
                f"What is the net percentage change in price (negative means a fall)?")
        ds = [(F(up - down), "added the two percentages"), (F(up * down, 100), "kept only the cross term"),
              (-key, "flipped the sign")]
        sol = f"Net factor = {fmt(F(100 + up, 100))} × {fmt(F(100 - down, 100))} = {fmt(F(100 + up, 100) * F(100 - down, 100))}, a change of {fmt(key)}%."
    else:
        a, b = r.choice([(2, 3), (3, 5), (4, 7), (5, 8), (3, 4)])
        total = (a + b) * r.choice([12, 15, 20, 24])
        add = r.choice([6, 9, 12, 15])
        key = F(a * total, a + b) + add
        second = next(x for x in range(total + add + 1) if F(x - add, total - (x - add)) == F(a, b))
        stem = (f"In a district committee of {total} members, officers and non-officers are in the ratio {a}:{b}. "
                f"If {add} more officers join, how many officers will there be?")
        ds = [(F(a * total, a + b), "forgot the new officers"), (F(b * total, a + b) + add, "used the other part of the ratio"),
              (F(a * (total + add), a + b), "split the new total in the old ratio")]
        sol = f"Officers now = {a}/{a + b} × {total} = {fmt(F(a * total, a + b))}; adding {add} gives {fmt(key)}."
    if second != key:
        raise ValueError("methods disagree")
    return stem, key, ds, sol, "closed_form+fraction_recompute", (1 + level, 1, 1 + level, 1 + level)


def work_time(r, level):
    if level == 0:
        a, b = r.choice([(10, 15), (12, 24), (20, 30), (6, 12), (15, 30), (12, 18)])
        key = F(a * b, a + b)
        done, t = F(0), F(0)
        step = F(1, 60)
        while done < 1:
            done += step * (F(1, a) + F(1, b))
            t += step
        second = t if done == 1 else None
        stem = f"A can finish a survey in {a} days and B in {b} days. Working together, in how many days will they finish it?"
        ds = [(F(a + b, 2), "averaged the two times"), (F(a + b), "added the two times"), (F(abs(b - a)), "took the difference")]
        sol = f"Together they do 1/{a} + 1/{b} = {fmt(F(1, a) + F(1, b))} of the work a day, so they need {fmt(key)} days."
        checked = "rate_sum+step_simulation"
    elif level == 1:
        v1, v2 = r.choice([(40, 60), (30, 60), (45, 90), (36, 54), (48, 72)])
        key = F(2 * v1 * v2, v1 + v2)
        d = 360
        second = F(2 * d, F(d, v1) + F(d, v2))
        stem = (f"A bus travels from one town to another at {v1} km/h and returns along the same road at {v2} km/h. "
                f"What is its average speed for the round trip, in km/h?")
        ds = [(F(v1 + v2, 2), "took the plain average of speeds"), (F(v2 - v1), "took the difference of speeds"),
              (F(v1 * v2, v1 + v2), "forgot the factor 2 in the harmonic mean")]
        sol = f"Average speed = total distance / total time = 2 × {v1} × {v2} / ({v1} + {v2}) = {fmt(key)} km/h."
        checked = "harmonic_mean+distance_time"
    else:
        fill, leak = r.choice([(6, 10), (8, 12), (4, 6), (10, 15), (12, 20), (9, 18)])
        key = F(fill * leak, leak - fill)
        level_now, t = F(0), 0
        while level_now < 1:
            level_now += F(1, fill) - F(1, leak)
            t += 1
        second = key if t == math.ceil(key) else None
        stem = (f"A pipe fills a tank in {fill} hours, and a leak alone would empty the full tank in {leak} hours. "
                f"With both working, how many hours does it take to fill the empty tank?")
        ds = [(F(fill * leak, leak + fill), "added the leak's rate instead of subtracting it"), (F(leak - fill), "subtracted the times"),
              (F(fill + leak, 2), "averaged the two times")]
        sol = f"Net rate = 1/{fill} − 1/{leak} = {fmt(F(1, fill) - F(1, leak))} of the tank an hour, so it takes {fmt(key)} hours."
        checked = "net_rate+hourly_simulation"
    if second != key:
        raise ValueError("methods disagree")
    return stem, key, ds, sol, checked, (1 + level, 1, 1 + level, 2)


def counting(r, level):
    if level == 0:
        n, k = r.choice([(6, 2), (6, 3), (8, 2), (8, 3), (9, 2), (10, 3), (9, 4), (10, 2)])
        key = F(math.comb(n, k))
        second = F(sum(1 for _ in itertools.combinations(range(n), k)))
        stem = f"In how many ways can a panel of {k} be chosen from {n} candidates?"
        ds = [(F(math.perm(n, k)), "counted ordered selections"), (F(n * k), "multiplied n by k"), (F(math.comb(n, k - 1)), "chose one fewer")]
        sol = f"Order does not matter, so the count is C({n},{k}) = {fmt(key)}."
        checked = "binomial+enumeration"
    elif level == 1:
        n = r.choice([4, 5, 6, 7])
        key = F(math.factorial(n - 1))
        second = F(len({min(tuple(p[i:] + p[:i]) for i in range(n)) for p in itertools.permutations(range(n))}))
        stem = f"In how many distinct ways can {n} delegates be seated around a round table (rotations count as the same)?"
        ds = [(F(math.factorial(n)), "counted rotations as different"), (F(math.factorial(n - 1), 2), "also treated reflections as the same"),
              (F(math.factorial(n - 2)), "fixed two seats instead of one")]
        sol = f"Fix one delegate's seat and arrange the rest: ({n} − 1)! = {fmt(key)}."
        checked = "factorial+rotation_classes"
    else:
        men, women, k = r.choice([(5, 4, 3), (6, 4, 3), (4, 3, 3), (5, 5, 4), (6, 3, 3)])
        key = F(math.comb(men + women, k) - math.comb(men, k))
        second = F(sum(1 for c in itertools.combinations(range(men + women), k) if any(i >= men for i in c)))
        stem = (f"A team of {k} is to be formed from {men} men and {women} women. "
                f"How many teams include at least one woman?")
        ds = [(F(math.comb(men + women, k)), "forgot to remove the all-men teams"), (F(women * math.comb(men + women - 1, k - 1)), "fixed one woman and overcounted"),
              (F(math.comb(women, k)), "counted only all-women teams")]
        sol = f"All teams C({men + women},{k}) minus all-men teams C({men},{k}) = {fmt(key)}."
        checked = "complement+enumeration"
    if second != key:
        raise ValueError("methods disagree")
    return stem, key, ds, sol, checked, (1 + level, 1, 1 + level, 1 + level)


def data_interp(r, level):
    years = ["2019", "2020", "2021", "2022", "2023"]
    vals = [r.choice(range(120, 400, 10)) for _ in years]
    table = "; ".join(f"{y}: {v}" for y, v in zip(years, vals))
    if level == 0:
        key = F(sum(vals), len(vals))
        total = F(0)
        for v in vals:
            total += v
        second = total / len(vals)
        stem = f"A district's rice output (thousand tonnes) by year was {table}. What is the average yearly output?"
        ds = [(F(sorted(vals)[2]), "took the median"), (F(max(vals) + min(vals), 2), "averaged only the extremes"),
              (F(sum(vals), 4), "divided by 4 instead of 5")]
        sol = f"Sum = {sum(vals)} over 5 years, so the average is {fmt(key)}."
        checked = "mean+sum_recount"
    elif level == 1:
        i = r.randrange(1, 5)
        key = F(vals[i] - vals[i - 1], vals[i - 1]) * 100
        second = (F(vals[i], vals[i - 1]) - 1) * 100
        stem = f"A district's rice output (thousand tonnes) by year was {table}. What was the percentage change from {years[i - 1]} to {years[i]}?"
        ds = [(F(vals[i] - vals[i - 1], vals[i]) * 100, "divided by the later year"), (F(vals[i] - vals[i - 1]), "gave the change in tonnes, not percent"),
              (-key, "flipped the sign")]
        sol = f"Change = ({vals[i]} − {vals[i - 1]}) / {vals[i - 1]} × 100 = {fmt(key)}%."
        checked = "pct_change+ratio_form"
    else:
        best = max(range(1, 5), key=lambda j: F(vals[j], vals[j - 1]))
        if sum(F(vals[j], vals[j - 1]) == F(vals[best], vals[best - 1]) for j in range(1, 5)) > 1:
            raise ValueError("tie")
        key = F(int(years[best]))
        second = F(int(years[sorted(range(1, 5), key=lambda j: (vals[j] - vals[j - 1]) / vals[j - 1])[-1]]))
        stem = f"A district's rice output (thousand tonnes) by year was {table}. In which year was the percentage growth over the previous year the highest?"
        biggest_abs = max(range(1, 5), key=lambda j: vals[j] - vals[j - 1])
        biggest_out = vals.index(max(vals))
        picks = []
        for j, why in ((biggest_abs, "picked the largest rise in tonnes"), (biggest_out, "picked the year with the largest output")):
            if j != best and j > 0 and years[j] not in [y for y, _ in picks]:
                picks.append((years[j], why))
        for j in range(1, 5):
            if len(picks) < 3 and j != best and years[j] not in [y for y, _ in picks]:
                picks.append((years[j], "compared the wrong pair of years"))
        ds = [(F(int(y)), why) for y, why in picks[:3]]
        sol = "Growth ratios: " + ", ".join(f"{years[j]} {fmt(F(vals[j], vals[j - 1]))}" for j in range(1, 5)) + f"; the highest is {years[best]}."
        checked = "ratio_max+percent_sort"
    if second != key:
        raise ValueError("methods disagree")
    return stem, key, ds, sol, checked, (1 + level, 2, 1 + level, 1 + level)


NUDGES = {"ups_percentages_ratios": "Turn each percentage into a multiplying factor, or split the total in the ratio's parts.",
          "ups_rates_work_time": "Work with rates per unit time: add rates that help, subtract rates that work against you.",
          "ups_counting": "Decide whether order matters, then count; for 'at least one', count the complement.",
          "ups_data_interpretation": "Read the exact years asked, then compute with the earlier year as the base."}

BUILDERS = {"ups_percentages_ratios": pct_change, "ups_rates_work_time": work_time,
            "ups_counting": counting, "ups_data_interpretation": data_interp}


def build(skill, level, seed, num, rng_pos):
    r = random.Random(f"{FAMILY}:{skill}:{level}:{seed}")
    stem, key, ds, sol, checked, parts = BUILDERS[skill](r, level)
    opts = [fmt(key)] + [fmt(d) for d, _ in ds]
    if len(set(opts)) != 4:
        raise ValueError("options collide")
    pos = rng_pos.randrange(4)
    order = [1, 2, 3]
    rng_pos.shuffle(order)
    options, reasons = [None] * 4, [None] * 4
    options[pos], reasons[pos] = opts[0], ""
    for slot, j in zip([s for s in range(4) if s != pos], order):
        options[slot], reasons[slot] = opts[j], ds[j - 1][1]
    p = dict(zip(("concepts", "length", "insight", "calculation"), parts))
    return {"id": f"g_{FAMILY}_{num:04d}", "family": FAMILY, "format": "mcq", "question_text": stem, "options": options,
            "answer": "ABCD"[pos], "distractor_reasons": reasons, "solution": sol, "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": p, "difficulty_raw": sum(parts), "checked_by": checked,
            "hint": {"nudge": NUDGES[skill], "step": " ".join(sol.split()[:80])}}


def generate(seed: int = 0) -> list[dict]:
    items, seen, num = [], set(), 1
    rng_pos = random.Random(f"{FAMILY}:pos:{seed}")
    for skill in SKILLS:
        for level in range(3):
            for variant in range(4):
                salt = seed * 1000 + variant
                for _ in range(200):
                    try:
                        it = build(skill, level, salt, num, rng_pos)
                    except ValueError:
                        it = None
                    if it and it["question_text"] not in seen:
                        break
                    salt += 1000003
                else:
                    raise RuntimeError(f"{skill} level {level}: no clean draw")
                seen.add(it["question_text"])
                items.append(it)
                num += 1
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate(0)))
