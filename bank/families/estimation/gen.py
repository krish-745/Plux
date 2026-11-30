"""Fermi estimates from an offline WDI snapshot.

Difficulty: easy combines two figures; medium adds a unit conversion; hard
combines two figures with two conversions or an explicit population assumption.
Ratings are provisional until calibrated with learner responses.
"""
import json
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path
from random import Random

from bank.common import write_items

PAIRS = (("SP.POP.TOTL", "SP.DYN.CBRT.IN"), ("NY.GDP.PCAP.CD", "SP.DYN.LE00.IN"),
         ("EG.ELC.ACCS.ZS", "IT.NET.USER.ZS"), ("IT.CEL.SETS.P2", "SP.POP.0014.TO.ZS"),
         ("SP.URB.TOTL.IN.ZS", "SP.POP.TOTL.FE.IN"))


def rounded(value, significant, grouping=False):
    """Render a positive rational number to the requested significant figures."""
    with localcontext() as context:
        context.prec = 50
        number = Decimal(value.numerator) / Decimal(value.denominator)
        quantum = Decimal(1).scaleb(number.adjusted() - significant + 1)
        return format(number.quantize(quantum), ",f" if grouping else "f")


def generate(seed=0):
    data = json.loads(Path(__file__).with_name("figures.json").read_text(encoding="utf-8"))["figures"]
    countries = sorted({x["country_code"] for x in data})
    rng = Random(seed)
    offset = rng.randrange(4)
    items = []
    mcq_count = 0
    for kind, (a, b) in enumerate(PAIRS):
        for i, country in enumerate(countries):
            rows = [x for x in data if x["country_code"] == country and x["code"] in (a, b)]
            years = {x["year"] for x in rows if x["code"] == a} & {x["year"] for x in rows if x["code"] == b}
            year = max(years)
            x, y = [next(r for r in rows if r["code"] == code and r["year"] == year) for code in (a, b)]
            v, w = F(str(x["value"])), F(str(y["value"]))
            place = x["country"]
            if kind == 0:
                unit, divisor, level = (("year", 1, 1), ("day", 365, 2), ("hour", 8760, 3))[i % 3]
                answer = v*w/(1000*divisor)
                question = f"Estimate the average number of births per {unit} in {place} in {year}."
                expression = f"population {v} × crude birth rate {w} / 1,000 / {divisor}"
            elif kind == 1:
                unit, divisor, level = (("the whole life expectancy", 1, 1), ("one twelfth of the life expectancy", 12, 2), ("one 365th of the life expectancy", 365, 3))[i % 3]
                answer = v*w/divisor
                question = f"Estimate {place}'s cumulative GDP per person over {unit}, in {year} US dollars, assuming that year's GDP per person stays constant. Use life expectancy at birth."
                expression = f"GDP per person {v} × life expectancy {w} / {divisor}"
            elif kind == 2:
                level = i % 3 + 1
                factor = (1, 100, 1000)[level-1]
                answer = factor*v/w
                question = f"Estimate how many people have electricity access in {place} in {year} for every {factor} people using the internet."
                expression = f"{factor} × electricity access percentage {v} / internet-use percentage {w}"
            elif kind == 3:
                level = i % 3 + 1
                factor = (1, 100, 1000)[level-1]
                answer = factor*v/(100-w)
                question = f"Estimate all mobile subscriptions in {place} in {year} per {factor} residents aged 15 or older. Count all subscriptions, regardless of the subscriber's age."
                expression = f"{factor} × subscriptions per 100 residents {v} / (100 − under-15 percentage {w})"
            else:
                level = i % 3 + 1
                divisor = (1, 1000, 1000000)[level-1]
                unit = ("people", "thousands of people", "millions of people")[level-1]
                answer = v*w/(100*divisor)
                question = f"Estimate the number of female urban residents of {place} in {year}, in {unit}, assuming females have the same urban share as the total population."
                expression = f"urban percentage {v} / 100 × female population {w} / {divisor}"
            n = len(items)
            part = {key: level for key in ("concepts", "length", "insight", "calculation")}
            item = {"id": f"g_estimation_{n+1:04d}", "family": "estimation", "question_text": question,
                    "solution": f"{expression} ≈ {rounded(answer, 3)}. References: {x['indicator']} and {y['indicator']}, {place}, {year}; see bank/families/estimation/figures.json.",
                    "tests": [{"skill": "x_fermi_estimation" if n % 2 else "x_estimation_sanity_checks", "w": 1}],
                    "difficulty_parts": part, "difficulty_raw": sum(part.values()), "checked_by": "fractions and independent float evaluation",
                    "source": x, "figures_used": [x, y], "calculation": {"kind": kind, "scale": divisor if kind in (0, 1, 4) else factor}}
            if n % 4 == 0 or (level == 3 and i == 2):
                choices = [(answer, ""), (answer/3, "Uses a baseline three times too small."),
                           (answer*3, "Uses a baseline three times too large."),
                           (answer*9, "Uses a baseline nine times too large.")]
                wrong = choices[1:]
                rng.shuffle(wrong)
                choices = wrong
                choices.insert((offset + mcq_count) % 4, (answer, ""))
                mcq_count += 1
                item.update(format="mcq", options=[rounded(v, 2, grouping=True) for v, _ in choices],
                            answer="ABCD"[[v for v, _ in choices].index(answer)], distractor_reasons=[r for _, r in choices])
            else:
                display = rounded(answer, 3)
                item.update(format="numeric", answer=display, answer_value=float(display), log_tolerance=0.3)
            items.append(item)
    return items


if __name__ == "__main__":
    write_items("estimation", generate())
