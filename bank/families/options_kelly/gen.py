"""Exact expiry profits, parity and Kelly sizing.

Difficulty rule: a single payoff or direct formula scores 4, a two-leg
position or discounted parity scores 8, and an arbitrage or a Kelly problem
with probability derived from two independent events scores 12.
"""
from fractions import Fraction as F
from math import log
from random import Random

from bank.common import write_items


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
    # Expected log growth is irrational; retain a six-decimal numeric key.
    growth = (log(5/4) + log(3/4)) / 2
    part = {k: 2 for k in ("concepts", "length", "insight", "calculation")}
    items.append({"id": f"g_options_kelly_{len(items)+1:04d}", "family": "options_kelly", "format": "numeric",
                  "question_text": "A fair even-money bet stakes one quarter of the bankroll. What is its expected natural-log growth per bet? Give six decimal places.",
                  "answer": f"{growth:.6f}", "answer_value": float(f"{growth:.6f}"), "tolerance": 0.0000005,
                  "solution": "A win multiplies wealth by 5/4 and a loss by 3/4, each with probability 1/2. The answer is ln(15/16)/2.",
                  "tests": [{"skill": "x_kelly_sizing", "w": 1}], "difficulty_parts": part, "difficulty_raw": 8,
                  "checked_by": "log product identity"})
    return items


if __name__ == "__main__":
    write_items("options_kelly", generate())
