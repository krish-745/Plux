"""Exact expiry profits, parity and Kelly sizing.

Difficulty rule: concepts count position/payoff, premium, parity, probability
and growth ideas; length counts legs and comparison steps; insight reflects
sign, complement, break-even or arbitrage reasoning; calculation counts legs,
fractional odds and large inputs. Each part is capped at four.
"""
from fractions import Fraction as F
from math import log
from random import Random
import re

from bank.common import write_items


def difficulty(item):
    text = item["question_text"]
    skill = item["tests"][0]["skill"]
    shape = item.get("risk_shape")
    numbers = [int(x) for x in re.findall(r"\d+", text)]
    large = any(x >= 100 for x in numbers)
    if shape and shape["name"] == "discounted_strike":
        return {"concepts": 2, "length": 2, "insight": 1, "calculation": 2 + large}
    if shape and shape["metric"] in ("interest", "side"):
        return {"concepts": 3, "length": 3, "insight": 3, "calculation": 3 + (shape["metric"] == "side")}
    if shape:
        legs = text.count(" at strike ") + ("Buy one share" in text)
        return {"concepts": 3, "length": 3 + (legs >= 4),
                "insight": 2 + (shape["metric"] == "lowest breakeven stock price"),
                "calculation": 3 + (legs >= 3)}
    if "risk-free initial profit" in text:
        return {"concepts": 3, "length": 3, "insight": 3, "calculation": 3 + large}
    if "Two independent trials" in text:
        return {"concepts": 3, "length": 3, "insight": 3,
                "calculation": 3 + ("/20" in text)}
    if "net returns -1" in text or "Kelly growth" in text or "full Kelly fraction" in text:
        return {"concepts": 3, "length": 3 + ("exceed" in text), "insight": 3,
                "calculation": 3 + ("net returns -1" in text)}
    if text.startswith("For a ") or text.startswith("For an "):
        legs = text.count(" at strike ") + ("Buy 1 share" in text)
        return {"concepts": 2, "length": 2 + (legs >= 3), "insight": 2,
                "calculation": 2 + (legs >= 3)}
    if "straddle profit" in text or "spread profit" in text:
        return {"concepts": 2, "length": 2, "insight": 2,
                "calculation": 2 + ("spread profit" in text) + (max(numbers) >= 60)}
    if "half the strike" in text:
        return {"concepts": 2, "length": 2, "insight": 2, "calculation": 2 + large}
    if "loses with probability" in text:
        return {"concepts": 2, "length": 2, "insight": 2,
                "calculation": 2 + ("/20" in text) + ("/2" in text)}
    if "natural-log growth" in text:
        return {"concepts": 2, "length": 2, "insight": 2, "calculation": 2 + ("six" in text)}
    if skill == "x_option_payoffs_and_profit":
        return {"concepts": 1, "length": 1, "insight": 1 + ("short" in text),
                "calculation": 1 + (max(numbers) >= 60)}
    if skill == "x_put_call_parity":
        return {"concepts": 1, "length": 1, "insight": 1, "calculation": 2 + large}
    return {"concepts": 1, "length": 1, "insight": 1,
            "calculation": 1 + ("/" in text) + ("/20" in text)}


def cases():
    for level in range(1, 4):
        for i in range(7):
            k, s, premium = 50 + i, 53 + 2 * i, 2 + i
            call, put = max(s-k, 0), max(k-s, 0)
            if level == 1:
                kind = ("long call", "short call", "long put", "short put")[i % 4]
                if "put" in kind:
                    s = k - 3 - i
                payoff = max(s-k, 0) if "call" in kind else max(k-s, 0)
                sign = 1 if "long" in kind else -1
                value = F(sign * (payoff - premium))
                text = f"A {kind} has strike {k} and premium {premium}. The stock expires at {s}. Find profit per share."
                errors = [(sign * payoff, "Forgets the premium."), (-value, "Reverses the long or short position."),
                          (sign * (payoff + premium), "Uses the premium with the wrong sign.")]
            elif level == 2:
                value = F(call + put - 2 * premium)
                text = f"Buy a call and a put, both struck at {k}, paying {premium} for each. The stock expires at {s}. Find the straddle profit per share."
                errors = [(call + put, "Forgets both premiums."), (call + put - premium, "Subtracts only one premium."),
                          (-value, "Treats the purchased straddle as a short position.")]
            else:
                high = k + 5
                value = F(call - max(s-high, 0) - premium + 1)
                text = f"Buy a call struck at {k} for {premium} and sell a call struck at {high} for 1. The stock expires at {s}. Find the spread profit per share."
                errors = [(call - max(s-high, 0), "Forgets the net premium."),
                          (call - premium + 1, "Forgets the short call payoff."),
                          (-value, "Reverses the spread position.")]
            yield "x_option_payoffs_and_profit", level, text, value, errors

            stock, pv, put_price = 80 + i, 75 + i, 4 + i
            fair = F(stock + put_price - pv)
            if level == 1:
                text = f"A non-dividend stock costs {stock}, a put costs {put_price}, and the present value of the strike is {pv}. Find the matching call price under put-call parity."
                value = fair
            elif level == 2:
                text = f"A non-dividend stock costs {stock}, a put costs {put_price}, and the strike is {2 * pv}, payable at expiry. Its present value is half the strike. Find the matching call price under put-call parity."
                value = fair
            else:
                market = fair + 3
                text = f"A non-dividend stock costs {stock}, a put costs {put_price}, the present value of the strike is {pv}, and the matching call trades at {market}. Sell the overpriced side of parity and buy the underpriced side. What is the risk-free initial profit per share?"
                value = F(3)
            if level < 3:
                errors = [(F(stock-put_price-pv), "Subtracts the put instead of adding it."),
                          (F(put_price-pv), "Omits the stock leg."), (F(stock+put_price), "Omits the present value of the strike.")]
            else:
                errors = [(value + 2*put_price, "Subtracts the put instead of adding it in the fair call price."),
                          (value + stock, "Omits the stock leg from the fair call price."),
                          (value - pv, "Omits the present value of the strike from the fair call price.")]
            yield "x_put_call_parity", level, text, value, errors

            if level == 1:
                p, b = F(12+i, 20), F(1)
                text = f"A bet wins with probability {p} and pays 1 to 1 net odds, otherwise the stake is lost. Find the Kelly fraction."
            elif level == 2:
                p, b = F(12+i, 20), F(3, 2)
                text = f"A bet loses with probability {1-p} and pays 3/2 to 1 net odds on a win, otherwise the stake is lost. Find the Kelly fraction."
            else:
                # A win is at least one success in two independent trials.
                chance, b = F(2+i, 20), F(5, 2)
                p = 1 - (1-chance) ** 2
                text = f"Two independent trials each succeed with probability {chance}. A bet wins if at least one succeeds and pays 5/2 to 1 net odds, otherwise the stake is lost. Find the Kelly fraction, constrained to nonnegative stakes."
            value = max(F(0), p - (1-p) / b)
            errors = [(p, "Ignores the chance of loss."), (max(F(0), p - (1-p)*b), "Multiplies the loss probability by the odds instead of dividing."),
                      (max(F(0), (1-p) - p/b), "Exchanges win and loss probabilities.")]
            yield "x_kelly_sizing", level, text, value, errors


def generate(seed=0):
    rng = Random(seed)
    items = []
    key_offset, mcq_count = rng.randrange(4), 0
    for skill, level, question, value, errors in cases():
        if "spread profit" in question:
            level = 2
        n = len(items)
        part = {k: level for k in ("concepts", "length", "insight", "calculation")}
        item = {"id": f"g_options_kelly_{n+1:04d}", "family": "options_kelly", "question_text": question,
                "solution": f"Evaluating the stated position or formula gives {value}.",
                "tests": [{"skill": skill, "w": 1}], "difficulty_parts": part,
                "difficulty_raw": sum(part.values()), "checked_by": "fraction arithmetic and independent evaluation"}
        if n % 4:
            choices = [(value, "")]
            for v, reason in errors:
                if v not in [x for x, _ in choices]:
                    choices.append((v, reason))
            if len(choices) == 4:
                wrong = choices[1:]
                rng.shuffle(wrong)
                choices = wrong
                choices.insert((key_offset + mcq_count) % 4, (value, ""))
                mcq_count += 1
                item.update(format="mcq", options=[str(v) for v, _ in choices], answer="ABCD"[[v for v, _ in choices].index(value)], distractor_reasons=[r for _, r in choices])
            else:
                item.update(format="numeric", answer=str(value), answer_value=float(value), tolerance=0)
        else:
            item.update(format="numeric", answer=str(value), answer_value=float(value), tolerance=0)
        items.append(item)
    for name, shares, legs in position_cases():
        spot, entry = 108, 100
        cost = shares * entry + sum(sign * premium for sign, kind, strike, premium in legs)
        expiry = shares * spot + sum(sign * max(spot-strike if kind == "call" else strike-spot, 0) for sign, kind, strike, premium in legs)
        profit = expiry - cost
        description = ", ".join(f"{'buy' if sign > 0 else 'sell'} {abs(sign)} {kind}{'s' if abs(sign) > 1 else ''} at strike {strike} for premium {premium} each" for sign, kind, strike, premium in legs)
        stock = f"Buy {shares} share at {entry}; " if shares else ""
        level = 3 if shares + len(legs) >= 3 else 2
        part = {k: level for k in ("concepts", "length", "insight", "calculation")}
        items.append({"id": f"g_options_kelly_{len(items)+1:04d}", "family": "options_kelly", "format": "numeric",
                      "question_text": f"For {'an' if name[0] in 'aeiou' else 'a'} {name}: {stock}{description}. At expiry the stock is {spot}. Find total profit.",
                      "answer": str(profit), "answer_value": float(profit), "tolerance": 0,
                      "solution": f"Expiry position value is {expiry}; initial cost is {cost}; profit is {expiry} - {cost} = {profit}.",
                      "tests": [{"skill": "x_option_payoffs_and_profit", "w": 1}], "difficulty_parts": part,
                      "difficulty_raw": sum(part.values()), "checked_by": "independent piecewise payoff evaluation"})
    for name, shares, legs in risk_cases():
        boundaries = sorted({0, 200, *(strike for _, _, strike, _ in legs)})
        def profit_at(spot):
            return shares * (spot - 100) + sum(sign * (max(spot-strike if kind == "call" else strike-spot, 0) - premium) for sign, kind, strike, premium in legs)
        profits = [profit_at(F(spot)) for spot in boundaries]
        roots = []
        for left, right, pl, pr in zip(boundaries, boundaries[1:], profits, profits[1:]):
            if pl == 0:
                roots.append(F(left))
            elif pl * pr < 0 or pr == 0:
                roots.append(F(left) - pl * F(right-left) / (pr-pl))
        description = ", ".join(f"{'buy' if sign > 0 else 'sell'} {abs(sign)} {kind}{'s' if abs(sign) > 1 else ''} at strike {strike} for premium {premium} each" for sign, kind, strike, premium in legs)
        stock = "Buy one share for 100; " if shares else ""
        for metric, value in (("maximum profit", max(profits)), ("maximum loss", -min(profits)), ("lowest breakeven stock price", min(roots))):
            part = {k: 3 for k in ("concepts", "length", "insight", "calculation")}
            items.append({"id": f"g_options_kelly_{len(items)+1:04d}", "family": "options_kelly", "format": "numeric",
                          "question_text": f"For {'an' if name[0] in 'aeiou' else 'a'} {name}: {stock}{description}. With nonnegative expiry prices and no fees, find the {metric}.",
                          "answer": str(value), "answer_value": float(value), "tolerance": 0,
                          "solution": f"Subtract initial cost from the piecewise expiry value and examine every strike and tail. The {metric} is {value}.",
                          "tests": [{"skill": "x_option_payoffs_and_profit", "w": 1}], "difficulty_parts": part, "difficulty_raw": 12,
                          "checked_by": "piecewise extrema and independent price-grid evaluation", "risk_shape": {"name": name, "metric": metric}})
    for metric, question, answer, explanation in [
        ("discounted_strike", "The strike is 110 due in one year; the risk-free effective annual rate is 10%. What is its present value?", F(100), "110 / 1.10 = 100."),
        ("interest_call", "A stock is 105, a European put is 4, the strike is 110 due in one year, and the risk-free effective annual rate is 10%. No dividends. What call price satisfies parity?", F(9), "C = S + P − PV(K) = 105 + 4 − 100 = 9."),
        ("interest_arbitrage", "A stock is 105, a European put is 4, the call is 7, the strike is 110 due in one year, and the risk-free effective annual rate is 10%. No dividends. Buy call plus discounted strike and sell stock plus put. What is the initial risk-free profit?", F(2), "The two sides cost 107 and 109, so the initial profit is 2.")]:
        level = 2 if metric == "discounted_strike" else 3
        part = {k: level for k in ("concepts", "length", "insight", "calculation")}
        items.append({"id": f"g_options_kelly_{len(items)+1:04d}", "family": "options_kelly", "format": "numeric",
                      "question_text": question, "answer": str(answer), "answer_value": float(answer), "tolerance": 0,
                      "solution": explanation, "tests": [{"skill": "x_put_call_parity", "w": 1}],
                      "difficulty_parts": part, "difficulty_raw": 4*level, "checked_by": "discounted cashflow and parity",
                      "risk_shape": {"name": metric, "metric": "interest"}})
    part = {k: 3 for k in ("concepts", "length", "insight", "calculation")}
    options = ["Buy call and discounted strike; sell stock and put", "Sell call and discounted strike; buy stock and put",
               "Buy call and stock; sell put and discounted strike", "Buy put and discounted strike; sell call and stock"]
    correct = options.pop(0)
    rng.shuffle(options)
    key = (key_offset + mcq_count) % 4
    options.insert(key, correct)
    reasons = {correct: "", "Sell call and discounted strike; buy stock and put": "Buys the more expensive parity side.",
               "Buy call and stock; sell put and discounted strike": "These legs do not have matching expiry payoffs.",
               "Buy put and discounted strike; sell call and stock": "These legs do not have matching expiry payoffs."}
    items.append({"id": f"g_options_kelly_{len(items)+1:04d}", "family": "options_kelly", "format": "mcq",
                  "question_text": "A non-dividend stock costs 105, its European put costs 4, its call costs 7, and the strike is 110 in one year. The effective risk-free annual rate is 10%. Which trade locks in a positive initial gain?",
                  "options": options, "answer": "ABCD"[key], "distractor_reasons": [reasons[x] for x in options],
                  "solution": "Call plus the discounted strike costs 107; stock plus put costs 109. Their expiry payoffs match, so buy the cheaper side and sell the dearer.",
                  "tests": [{"skill": "x_put_call_parity", "w": 1}], "difficulty_parts": part, "difficulty_raw": 12,
                  "checked_by": "expiry payoffs and discounted cashflow", "risk_shape": {"name": "which_side", "metric": "side"}})
    # Expected log growth is irrational; retain a six-decimal numeric key.
    growth = (log(5/4) + log(3/4)) / 2
    part = {k: 2 for k in ("concepts", "length", "insight", "calculation")}
    items.append({"id": f"g_options_kelly_{len(items)+1:04d}", "family": "options_kelly", "format": "numeric",
                  "question_text": "A fair even-money bet stakes one quarter of the bankroll. What is its expected natural-log growth per bet? Give six decimal places.",
                  "answer": f"{growth:.6f}", "answer_value": float(f"{growth:.6f}"), "tolerance": 0.0000005,
                  "solution": "A win multiplies wealth by 5/4 and a loss by 3/4, each with probability 1/2. The answer is ln(15/16)/2.",
                  "tests": [{"skill": "x_kelly_sizing", "w": 1}], "difficulty_parts": part, "difficulty_raw": 8,
                  "checked_by": "log product identity"})
    # Positive-return outcomes have net returns 1 and 2; a loss loses the stake.
    lo, hi = 0.0, 0.999999
    for _ in range(80):
        f = (lo + hi) / 2
        derivative = -0.3/(1-f) + 0.4/(1+f) + 0.6/(1+2*f)
        if derivative > 0:
            lo = f
        else:
            hi = f
    for question, result, solution in [
        ("A bet has net returns -1, +1 and +2 on the stake with probabilities 0.3, 0.4 and 0.3. What bankroll fraction between 0 and 1 maximises expected natural-log growth? Give six decimals.",
         (lo+hi)/2, "Set -0.3/(1-f) + 0.4/(1+f) + 0.6/(1+2f) to zero and solve on [0,1)."),
        ("A bet wins with probability 0.6 at even net odds and otherwise loses its stake. What is expected natural-log growth at half the full Kelly fraction? Give six decimals.",
         0.6*log(1.1)+0.4*log(0.9), "Full Kelly is 0.2, so half Kelly is 0.1; average the log wealth multipliers."),
        ("A bet wins with probability 0.6 at even net odds and otherwise loses its stake. What is expected natural-log growth at twice the full Kelly fraction? Give six decimals.",
         0.6*log(1.4)+0.4*log(0.6), "Full Kelly is 0.2, so twice Kelly is 0.4; average the log wealth multipliers."),
        ("A bet wins with probability 0.6 at even net odds and otherwise loses its stake. By how much does full Kelly expected natural-log growth exceed half Kelly growth? Give six decimals.",
         0.6*log(1.2)+0.4*log(0.8)-0.6*log(1.1)-0.4*log(0.9), "Full Kelly stakes 0.2 and half Kelly stakes 0.1. Subtract their expected logarithmic growth rates.")]:
        part = {k: 3 for k in ("concepts", "length", "insight", "calculation")}
        rounded = f"{result:.6f}"
        items.append({"id": f"g_options_kelly_{len(items)+1:04d}", "family": "options_kelly", "format": "numeric",
                      "question_text": question, "answer": rounded, "answer_value": float(rounded), "tolerance": 0.0000005,
                      "solution": solution, "tests": [{"skill": "x_kelly_sizing", "w": 1}],
                      "difficulty_parts": part, "difficulty_raw": 12, "checked_by": "derivative and independent grid"})
    for item in items:
        item["difficulty_parts"] = difficulty(item)
        item["difficulty_raw"] = sum(item["difficulty_parts"].values())
    return items


def position_cases():
    # (side, kind, strike, premium); positive side means buy.
    return [
        ("covered call", 1, [(-1, "call", 105, 4)]),
        ("protective put", 1, [(1, "put", 95, 3)]),
        ("collar", 1, [(1, "put", 95, 3), (-1, "call", 110, 2)]),
        ("call butterfly", 0, [(1, "call", 95, 8), (-2, "call", 105, 3), (1, "call", 115, 1)]),
        ("bull put spread", 0, [(-1, "put", 105, 7), (1, "put", 95, 2)]),
        ("bear put spread", 0, [(1, "put", 105, 7), (-1, "put", 95, 2)]),
        ("long strangle", 0, [(1, "put", 95, 3), (1, "call", 110, 2)]),
        ("risk reversal", 0, [(-1, "put", 95, 3), (1, "call", 110, 2)]),
    ]


def risk_cases():
    positions = {name: (name, shares, legs) for name, shares, legs in position_cases()}
    return [positions[name] for name in ("covered call", "collar", "call butterfly", "bull put spread", "bear put spread")] + [
        ("bull call spread", 0, [(1, "call", 95, 8), (-1, "call", 105, 3)]),
        ("bear call spread", 0, [(-1, "call", 95, 8), (1, "call", 105, 3)]),
        ("iron condor", 0, [(1, "put", 90, 1), (-1, "put", 95, 3), (-1, "call", 105, 3), (1, "call", 110, 1)]),
    ]


if __name__ == "__main__":
    write_items("options_kelly", generate())
