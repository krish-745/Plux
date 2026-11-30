"""Written problems with exact keys and independent finite checks.

Difficulty rule: concepts, length and insight reflect the method; calculation
adds one point for six or more cases and one for eight or more cases.
"""
from fractions import Fraction as F
from itertools import permutations, product
from math import comb, factorial

from bank.common import write_items

FAMILY = 'proof_problems'
TOPICS = ('records', 'runs', 'bins', 'ballot', 'derangements', 'ruin')


def solve_chain(n):
    """Solve the absorbing walk's first-step equations by exact elimination."""
    a = [[F(i == j) - F(abs(i-j) == 1, 2) for j in range(1, n)] + [F(i == n-1, 2)] for i in range(1, n)]
    for col in range(n-1):
        pivot = a[col][col]
        a[col] = [x / pivot for x in a[col]]
        for row in range(n-1):
            if row != col:
                factor = a[row][col]
                a[row] = [x - factor*y for x, y in zip(a[row], a[col])]
    return a[1][-1]


def problem(topic, variant):
    n = variant + 4
    if topic == 'records':
        value = sum((F(1, i) for i in range(1, n+1)), F())
        rows = list(permutations(range(n)))
        check = F(sum(sum(all(row[j] < row[i] for j in range(i)) for i in range(n)) for row in rows), len(rows))
        stem = f'A uniformly random ordering of {n} distinct numbers is revealed from left to right. A record is a number larger than every earlier number (the first is a record). Find the expected number of records and justify your method.'
        solution = f'Let I_i indicate that position i is a record. Among the first i distinct numbers, each position is equally likely to hold the maximum, so E[I_i]=1/i. Linearity, without any independence assumption, gives E[sum I_i]=sum_(i=1)^{n} 1/i = {value}.'
        rubric = [('Introduce an indicator for each position', 2), ('Use symmetry to find its probability', 3), ('Apply linearity without assuming independence', 3), ('Evaluate the sum', 2)]
        skill = 'discrete_expectation_linearity'
    elif topic == 'runs':
        value = F(1) + F(n-1, 2)
        rows = list(product((0, 1), repeat=n))
        check = F(sum(1 + sum(row[i] != row[i-1] for i in range(1, n)) for row in rows), len(rows))
        stem = f'Toss a fair coin {n} times. A run is a maximal consecutive block of identical results, so HTTH has three runs. Find the expected number of runs, explaining your reasoning.'
        solution = f'The first toss begins one run. For each later position let I_i indicate a change from the previous result; its probability is 1/2. Every change begins exactly one new run, hence the run count is 1+sum I_i and its expectation is 1+({n}-1)/2 = {value}.'
        rubric = [('Identify the first run', 2), ('Relate later runs to changes', 3), ('Find each change probability', 2), ('Apply linearity and evaluate', 3)]
        skill = 'discrete_expectation_linearity'
    elif topic == 'bins':
        balls, bins = n, 3
        value = bins * F(bins-1, bins)**balls
        rows = list(product(range(bins), repeat=balls))
        check = F(sum(sum(b not in row for b in range(bins)) for row in rows), len(rows))
        stem = f'Place {balls} distinct balls independently and uniformly into {bins} labeled bins. Find the expected number of empty bins, with a written argument.'
        solution = f'For each bin use an indicator of being empty. Each ball misses a fixed bin with probability 2/3 independently, so the indicator has expectation (2/3)^{balls}. Summing the {bins} indicators by linearity yields {bins}(2/3)^{balls} = {value}.'
        rubric = [('Define one empty-bin indicator per bin', 2), ('Compute a fixed bin empty probability', 3), ('Sum indicator expectations', 3), ('Evaluate the result', 2)]
        skill = 'discrete_expectation_linearity'
    elif topic == 'ballot':
        value = F(comb(2*n, n) - comb(2*n, n+1))
        rows = product((1, -1), repeat=2*n)
        check = F(sum(sum(row) == 0 and all(sum(row[:i]) >= 0 for i in range(1, 2*n+1)) for row in rows))
        stem = f'Consider sequences of {n} up steps and {n} down steps, starting at height zero. How many never go below zero? Explain the counting argument.'
        solution = f'There are C({2*n},{n}) unrestricted sequences. Reflect the initial segment through the first visit to height -1: this bijects bad sequences with sequences having {n+1} up steps and {n-1} down steps. Thus subtract C({2*n},{n+1}) from C({2*n},{n}), giving {value}.'
        rubric = [('Count unrestricted sequences', 2), ('Describe reflection at the first negative height', 3), ('Explain the bijection and count bad paths', 3), ('Subtract and evaluate', 2)]
        skill = 'permutations_combinations'
    elif topic == 'derangements':
        d0, d1 = 1, 0
        for k in range(2, n+1):
            d0, d1 = d1, (k-1)*(d1+d0)
        value = F(d1)
        check = F(sum(all(i != x for i, x in enumerate(row)) for row in permutations(range(n))))
        stem = f'{n} distinct labeled cards are placed one per labeled slot uniformly among all assignments. How many assignments put no card in its own slot? Derive a recurrence and evaluate it.'
        solution = f'Write D_k for the count, with D_0=1 and D_1=0. Card 1 goes to one of k-1 other slots. If the displaced card goes to slot 1, the other k-2 cards form a derangement; otherwise merging the two roles gives a derangement of k-1 objects. Thus D_k=(k-1)(D_(k-2)+D_(k-1)). Iterating to k={n} gives {value}.'
        rubric = [('Set up the derangement count and base cases', 2), ('Choose the destination of the first card', 2), ('Separate the two cases and justify the recurrence', 4), ('Evaluate the recurrence', 2)]
        skill = 'permutations_combinations'
    else:
        n = variant + 4
        value = F(2, n)
        check = solve_chain(n)
        stem = f'A player starts with 2 tokens and repeatedly wins or loses one token with equal probability. Play stops at 0 or {n} tokens. What is the probability of reaching {n} before 0? Justify it using first-step equations.'
        solution = f'Let p_i be the probability of reaching {n} first from i tokens. The boundary values are p_0=0 and p_{n}=1; conditioning on the next play gives p_i=(p_(i-1)+p_(i+1))/2. Hence successive differences are constant, so p_i=i/{n} and p_2={value}.'
        rubric = [('Define the state probabilities and boundary values', 3), ('Write the first-step recurrence', 3), ('Solve the constant-difference recurrence', 2), ('Evaluate at the starting state', 2)]
        skill = 'conditional_probability_bayes'
    return stem, value, check, solution, rubric, skill, n


def generate(seed=0):
    rows = []
    for topic in TOPICS:
        for variant in range(5):
            stem, value, check, solution, rubric, skill, n = problem(topic, variant)
            if value != check:
                continue
            concepts, length, insight = {'records': (2, 3, 3), 'runs': (2, 2, 3), 'bins': (2, 3, 2), 'ballot': (3, 3, 4), 'derangements': (3, 3, 4), 'ruin': (3, 3, 3)}[topic]
            parts = dict(concepts=concepts, length=length, insight=insight, calculation=1 + (n >= 6) + (n >= 8))
            rows.append(dict(id=f'g_{FAMILY}_{len(rows)+1:04}', family=FAMILY, format='numeric', question_text=stem,
                             answer=str(value), answer_value=float(value), tolerance=0 if value.denominator == 1 else 0.0005,
                             solution=solution, rubric=[{'step': step, 'marks': marks} for step, marks in rubric],
                             tests=[{'skill': skill, 'w': 1.0}], difficulty_parts=parts, difficulty_raw=sum(parts.values()),
                             checked_by='fractions+exact Markov solve' if topic == 'ruin' else 'fractions+enumeration'))
    return rows


if __name__ == '__main__':
    print(write_items(FAMILY, generate()))
