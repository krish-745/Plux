"""Sequences with a single continuation among the stated catalogue.

Difficulty rule: concepts count the rule's ideas (interleaving two streams is
three); length counts continuation steps, with an extra step for large stream
increments; insight distinguishes direct rules, sign/second differences and
interleaving; calculation counts large shown terms and changes. Each is 1–4.
"""
from fractions import Fraction
from random import Random

from bank.common import write_items


def predictions(s):
    """All applicable catalogue rules, each fitted to the displayed terms."""
    out = {}
    d = s[1] - s[0]
    if all(s[i] - s[i - 1] == d for i in range(1, len(s))):
        out["arithmetic"] = s[-1] + d
    if s[0]:
        r = Fraction(s[1], s[0])
        if all(s[i] == s[i - 1] * r for i in range(1, len(s))):
            out["geometric"] = s[-1] * r
    second = s[2] - 2 * s[1] + s[0]
    if all(s[i] - 2 * s[i - 1] + s[i - 2] == second for i in range(2, len(s))):
        out["second differences"] = s[-1] + (s[-1] - s[-2]) + second
    if all(s[i] == s[i - 1] + s[i - 2] for i in range(2, len(s))):
        out["Fibonacci-like"] = s[-1] + s[-2]
    if all(s[i] - s[i - 2] == s[i % 2 + 2] - s[i % 2] for i in range(2, len(s))):
        out["interleaved arithmetic"] = s[-2] + s[2] - s[0]
    unsigned = [v * (-1) ** i for i, v in enumerate(s)]
    if all(unsigned[i] - unsigned[i - 1] == unsigned[1] - unsigned[0] for i in range(1, len(s))):
        out["alternating sign"] = (unsigned[-1] + unsigned[1] - unsigned[0]) * (-1) ** len(s)
    return out


def difficulty(rule, shown):
    largest = max(abs(v) for v in shown)
    change = max(abs(shown[i] - shown[i-1]) for i in range(1, len(shown)))
    if rule == "interleaved arithmetic":
        increments = [abs(shown[i] - shown[i-2]) for i in range(2, len(shown))]
        return {"concepts": 3, "length": 3 + (max(increments) >= 10),
                "insight": 3, "calculation": 3 + (largest >= 35)}
    if rule in ("second differences", "alternating sign", "Fibonacci-like"):
        return {"concepts": 2, "length": 2, "insight": 2,
                "calculation": 1 + (largest >= 50) + (change >= 10) + (largest >= 100)}
    return {"concepts": 1, "length": 1, "insight": 1 + (rule == "geometric"),
            "calculation": 1 + (largest >= 100) + (change >= 10)}


def generate(seed=0):
    rng = Random(seed)
    items, seen = [], set()
    key_offset, mcq_count = rng.randrange(4), 0
    rules = [("arithmetic", 1), ("geometric", 1), ("second differences", 2),
             ("alternating sign", 2), ("interleaved arithmetic", 3), ("Fibonacci-like", 2)]
    for rule, level in rules:
        accepted = 0
        while accepted < 10:
            a, b, c, d = (rng.randint(1, 15) for _ in range(4))
            if rule == "arithmetic":
                s = [a + i * b for i in range(7)]
            elif rule == "geometric":
                s = [a * (2 + b % 2) ** i for i in range(7)]
            elif rule == "second differences":
                s = [a + b * i + c * i * (i - 1) // 2 for i in range(7)]
            elif rule == "alternating sign":
                s = [(-1) ** i * (a + b * i) for i in range(7)]
            elif rule == "interleaved arithmetic":
                s = [a + b * (i // 2) if i % 2 == 0 else c + d * (i // 2) for i in range(7)]
            else:
                s = [a, b]
                while len(s) < 7:
                    s.append(s[-1] + s[-2])
            shown, answer = s[:-1], s[-1]
            possible = predictions(shown)
            if (tuple(shown) in seen or rule not in possible or set(possible.values()) != {answer}
                    or (len(items) % 4 and answer in shown)):
                continue
            seen.add(tuple(shown))
            n = len(items)
            part = difficulty(rule, shown)
            item = {"id": f"g_sequences_{n + 1:04d}", "family": "sequences",
                    "question_text": f"Continue this {rule} sequence: {', '.join(map(str, shown))}, ?",
                    "solution": f"Applying the {rule} rule to the shown terms gives {answer}.",
                    "tests": [{"skill": "x_number_sequence_patterns", "w": 1}],
                    "difficulty_parts": part, "difficulty_raw": sum(part.values()),
                    "checked_by": "catalogue rule fitting"}
            if n % 4:
                candidates = [(answer + (shown[-1] - shown[-2]), "Applies one extra copy of the last displayed change."),
                              (answer - (shown[-1] - shown[-2]), "Subtracts the last displayed change from the next term."),
                              (answer + (shown[-2] - shown[-3]), "Adds the preceding change once too often."),
                              (answer - (shown[-2] - shown[-3]), "Subtracts the preceding change once too often."),
                              (-answer, "Reverses the sign of the next term."),
                              (-shown[-1], "Changes only the sign of the last displayed term.")]
                choices = [(answer, "")]
                for candidate in candidates:
                    if candidate[0] not in shown and candidate[0] not in [v for v, _ in choices]:
                        choices.append(candidate)
                    if len(choices) == 4:
                        break
                if len(choices) < 4:
                    seen.remove(tuple(shown))
                    continue
                wrong = choices[1:]
                rng.shuffle(wrong)
                choices = wrong
                choices.insert((key_offset + mcq_count) % 4, (answer, ""))
                mcq_count += 1
                item.update(format="mcq", options=[str(v) for v, _ in choices],
                            answer="ABCD"[[v for v, _ in choices].index(answer)],
                            distractor_reasons=[reason for _, reason in choices])
            else:
                item.update(format="numeric", answer=str(answer), answer_value=float(answer), tolerance=0)
            items.append(item)
            accepted += 1
    return items


if __name__ == "__main__":
    write_items("sequences", generate())
