"""Objective numeric quick checks for chunk C17."""
from collections import Counter, deque
from decimal import Decimal
from fractions import Fraction
from random import Random

from bank.common import write_items
from bank.families.quick_check import Case

FAMILY = "quick_v41_c17"
UNITS = (
    "x_lld_problems_bookmyshow", "x_lld_problems_elevator", "x_lld_problems_splitwise",
    "x_llm_as_judge", "x_llm_evaluation_guardrails", "x_llm_fundamentals_pretraining",
    "x_locks_and_mutexes", "x_log_analysis",
)


def build(unit, variant):
    rng = Random(f"c17:{unit}:{variant}")
    if unit == UNITS[0]:
        rows, cols = 3 + variant, 4
        booked = {(rng.randrange(rows), rng.randrange(cols)) for _ in range(5 + variant)}
        a = rows * cols - len(booked)
        b = sum((r, c) not in booked for r in range(rows) for c in range(cols))
        return Case(f"A BookMyShow auditorium has {rows} rows and {cols} seats per row, numbered from zero. Distinct booked seats are {sorted(booked)} as (row, seat) pairs. How many seats remain available?",
                    f"There are {rows} × {cols} = {rows * cols} seats total and {len(booked)} distinct bookings. Thus {rows * cols} − {len(booked)} = {a} remain.", a, b, "capacity subtraction + seat-by-seat enumeration",
                    "Count distinct booked seat pairs; a repeated pair would still describe one seat.", "Subtract distinct bookings from rows times seats per row.")
    if unit == UNITS[1]:
        start, direction = 0, (1 if variant != 1 else -1)
        requests = rng.sample(range(1, 13), 3 + variant)
        order = sorted((f for f in requests if (f - start) * direction > 0), reverse=direction < 0)
        order += sorted((f for f in requests if (f - start) * direction < 0), reverse=direction > 0)
        a = sum(abs(y - x) for x, y in zip([start, *order], order))
        pending, floor, moved = set(requests), start, 0
        while pending:
            ahead = [f for f in pending if (f - floor) * direction >= 0]
            if not ahead:
                direction *= -1
                continue
            target = min(ahead) if direction > 0 else max(ahead)
            moved += abs(target - floor); floor = target; pending.remove(target)
        return Case(f"An elevator starts at floor {start}, initially moving {'up' if variant != 1 else 'down'}; it reverses if no pending request lies ahead. Requests are for floors {requests}. It serves the nearest requested floor ahead each time. How many floor units does it travel until all requests are served?",
                    f"The service order is {order}. Summing adjacent differences gives {a} floor units.", a, moved, "service-route distance + request simulation",
                    "A request at the current floor takes no travel; keep moving in the current direction after serving it.", "Serve the nearest pending floor ahead, reverse only when none remain ahead, and add each movement distance.")
    if unit == UNITS[2]:
        balances = [rng.randrange(-9, 10) for _ in range(5 + variant)]
        balances[-1] = -sum(balances[:-1])
        a = sum(v for v in balances if v > 0)
        debtors, creditors = deque(-v for v in balances if v < 0), deque(v for v in balances if v > 0)
        moved = 0
        while debtors:
            amount = min(debtors[0], creditors[0]); moved += amount
            debtors[0] -= amount; creditors[0] -= amount
            if debtors[0] == 0: debtors.popleft()
            if creditors[0] == 0: creditors.popleft()
        return Case(f"After a Splitwise trip, participant net balances in dollars are {balances}; positive means owed money and negative means owing money. The balances sum to zero. What total dollar amount must move from debtors to creditors?",
                    f"Credits total {a} dollars. Matching debtor and creditor balances transfers each credited dollar once, for {a} dollars total.", a, moved, "positive net-balance sum + greedy settlement simulation",
                    "Count the money transferred once, not once for each side of a payment.", "Sum positive balances (equivalently, absolute negative balances); each dollar moves once.")
    if unit == UNITS[3]:
        gold = [rng.randrange(2) for _ in range(8 + variant)]
        votes = [v if rng.random() < .7 else 1 - v for v in gold]
        matches = sum(x == y for x, y in zip(gold, votes))
        a = Fraction(matches, len(gold))
        b = Fraction(sum(1 for i in range(len(gold)) if gold[i] == votes[i]), len(gold))
        return Case(f"For {len(gold)} examples, reference labels are {gold} and an LLM judge's binary decisions are {votes}. What fraction of decisions agree exactly with the reference labels? Give a decimal rounded to 3 places.",
                    f"There are {matches} exact matches out of {len(gold)}: {matches}/{len(gold)} = {a}, which rounds to {(Decimal(a.numerator) / Decimal(a.denominator)):.3f}.", a, b, "exact-match fraction + position agreement tally",
                    "Compare the judge and reference at the same index.", "Count matching positions, divide by the example count, and round to three places.")
    if unit == UNITS[4]:
        flags = [rng.choice(("allow", "block")) for _ in range(9 + variant)]
        policy = [rng.choice(("allow", "block")) for _ in flags]
        a = sum(x == "block" or y == "block" for x, y in zip(flags, policy))
        b = sum(1 for x, y in zip(flags, policy) if (x, y) != ("allow", "allow"))
        return Case(f"A guardrails pipeline checks {len(flags)} requests. Detector decisions are {flags} and policy decisions are {policy}, in matching order. A request is blocked if either decision is `block`; otherwise it passes. How many requests are blocked?",
                    f"Only pairs where both decisions are `allow` pass. There are {len(flags) - a} such pairs, so {len(flags)} − {len(flags) - a} = {a} are blocked.", a, b, "OR-rule count + passing-pair enumeration",
                    "A block from either stage is enough to block a request.", "Count every pair except (allow, allow), or subtract passing pairs from the total.")
    if unit == UNITS[5]:
        tokens, length = rng.randrange(20, 31) + variant, 4 + variant
        stride = rng.randrange(1, length + 1)
        a = (tokens - length) // stride + 1
        b = sum(1 for start in range(0, tokens - length + 1, stride) if len(range(start, start + length)) == length)
        return Case(f"A pretraining token stream has {tokens} tokens. Training examples use contiguous windows of {length} tokens, starting at indices 0, {stride}, {2 * stride}, and so on; discard any incomplete final window. How many complete examples are produced?",
                    f"The last valid start is {tokens} − {length} = {tokens - length}. Thus floor(({tokens - length})/{stride}) + 1 = {a} windows.", a, b, "sliding-window floor formula + start enumeration",
                    "The first window starts at zero; one ending exactly at the stream boundary is complete.", "Count stride-spaced starts no greater than token count minus window length.")
    if unit == UNITS[6]:
        arrivals = sorted(rng.sample(range(1, 13), 3 + variant))
        holds = [13, *[rng.randrange(2, 6) for _ in arrivals]]
        requests = list(zip([0, *arrivals], holds, strict=True))
        release, wait = 0, 0
        for i, (arrival, hold) in enumerate(requests):
            grant = max(release, arrival)
            if i == len(requests) - 1: wait = grant - arrival
            release = grant + hold
        queue = deque(requests); simulated_release = 0; checked = 0
        while queue:
            arrival, hold = queue.popleft()
            grant = max(simulated_release, arrival)
            if not queue: checked = grant - arrival
            simulated_release = grant + hold
        return Case(f"Transactions request one exclusive mutex at times and for hold durations {requests}, as (arrival time, hold time). Requests queue FIFO; each holder releases at the end of its duration. How many time units does the final requester wait before acquiring the mutex?",
                    f"A request is granted at max(arrival, previous release). The final request arrives at {requests[-1][0]} and gets the lock {wait} time units later.", wait, checked, "FIFO release recurrence + queue grant simulation",
                    "A queued transaction's hold timer starts only after it acquires the mutex.", "Grant at the later of arrival and prior release; subtract the final arrival time.")
    if unit == UNITS[7]:
        codes = [rng.choice((200, 200, 301, 404, 500, 503)) for _ in range(10 + variant)]
        errors = sum(500 <= code <= 599 for code in codes)
        a = Fraction(errors, len(codes))
        bins = Counter(code // 100 for code in codes)
        b = Fraction(bins[5], len(codes))
        return Case(f"A service log contains HTTP status codes {codes}. What fraction of requests ended in a server error (status 500–599)? Give a decimal rounded to 2 places.",
                    f"There are {errors} server errors among {len(codes)} requests: {errors}/{len(codes)} = {a}, which rounds to {(Decimal(a.numerator) / Decimal(a.denominator)):.2f}.", a, b, "status-range tally + status-class histogram",
                    "A 4xx client error is not a 5xx server error.", "Count codes 500 through 599 inclusive, divide by all requests, then round to two places.")
    raise ValueError(unit)


def generate():
    items = []
    for unit in UNITS:
        for variant in range(3):
            case = build(unit, variant)
            places = 3 if unit == UNITS[3] else 2 if unit == UNITS[7] else 0
            value = Decimal(case.result.numerator) / Decimal(case.result.denominator) if isinstance(case.result, Fraction) else Decimal(case.result)
            answer = f"{value:.{places}f}" if places else str(case.result)
            if case.result != case.checked:
                raise ValueError(f"independent calculation disagrees for {unit}, variant {variant}")
            items.append({
                "id": f"g_{FAMILY}_{unit}_{variant + 1:02d}", "family": FAMILY, "format": "numeric",
                "question_text": case.prompt, "source_kind": "generated", "needs_figure": False,
                "checked_by": case.method, "key_receipt": {"method": case.method, "value": str(case.checked)},
                "solution": f"{case.work} The result is {answer}.",
                "hint": {"nudge": case.nudge, "step": case.step}, "tests": [{"skill": unit, "w": 1.0}],
                "difficulty_parts": {"concepts": 2, "length": 2, "insight": 2, "calculation": 2},
                "difficulty_raw": 8, "answer": answer, "answer_value": float(answer),
                "tolerance": 0.5 * 10 ** -places if places else 0,
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
