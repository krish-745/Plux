"""Written problems with exact keys and independent finite checks.

Difficulty rule: concepts, length and insight reflect the method; calculation
adds one point when the template size is at least five, and another at six.
"""
from fractions import Fraction as F
from itertools import permutations, product
from math import comb, factorial

from bank.common import write_items

FAMILY = 'proof_problems'
TOPICS = ('records', 'bins', 'ballot', 'derangements', 'ruin', 'toss', 'coupon', 'chain', 'catalan', 'caps', 'stopping', 'game2', 'game3', 'bargain', 'symmetry')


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
        value = F(2 * comb(2*n+2, n), 2*n+2)
        rows = product((1, -1), repeat=2*n+2)
        check = F(sum(sum(row) == 2 and all(sum(row[:i]) > 0 for i in range(1, 2*n+3)) for row in rows))
        stem = f'Candidate A receives {n+2} votes and B receives {n}. How many vote orders have A strictly ahead after every vote? Explain the count.'
        solution = f'The first vote must be A. Remove it; the remaining path has {n+1} up and {n} down steps and must stay nonnegative. There are C({2*n+1},{n}) such unrestricted paths. Reflecting through the first step below zero bijects bad paths with paths having {n+2} up and {n-1} down steps. Subtract C({2*n+1},{n-1}) to get {value}.'
        rubric = [('Identify the forced first vote', 2), ('Convert the remaining votes to a nonnegative path', 3), ('Use reflection to count bad paths', 3), ('Subtract and evaluate', 2)]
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
    elif topic == 'ruin':
        value = F(2*(n-2))
        transitions = [{j-1:F(1,2) for j in (i-1,i+1) if 1 <= j < n} for i in range(1,n)]
        check = equations(transitions, [1]*(n-1))[1]
        stem = f'A player starts with 2 tokens and repeatedly wins or loses one token with equal probability. Play stops at 0 or {n} tokens. Find the expected number of plays before stopping, using first-step equations.'
        solution = f'Let e_i be the expected remaining plays from i. The boundaries are e_0=e_{n}=0, and conditioning on the next play gives e_i=1+(e_(i-1)+e_(i+1))/2. The second difference is -2, so the boundary solution is e_i=i({n}-i). Thus e_2={value} plays.'
        rubric = [('Define the state expectations and boundary values', 3), ('Write the first-step recurrence', 3), ('Solve the second-difference recurrence', 2), ('Evaluate at the starting state', 2)]
        skill = 'conditional_probability_bayes'
    else:
        return extra_problem(topic, variant)
    return stem, value, check, solution, rubric, skill, n


def equations(transitions, reward):
    """Exact first-step system; transitions omit absorbing states."""
    size = len(transitions)
    a = [[F(i == j) - transitions[i].get(j, F()) for j in range(size)] + [F(reward[i])] for i in range(size)]
    for col in range(size):
        pivot = a[col][col]
        a[col] = [x / pivot for x in a[col]]
        for row in range(size):
            if row != col:
                factor = a[row][col]
                a[row] = [x - factor*y for x, y in zip(a[row], a[col])]
    return [row[-1] for row in a]


def game_check(matrix):
    # A concave minimum of affine payoffs reaches its maximum at an endpoint or intersection.
    candidates = {F(0), F(1)}
    for j in range(len(matrix[0])):
        for k in range(j):
            b = matrix[1][j] - matrix[1][k]
            slope = (matrix[0][j] - matrix[1][j]) - (matrix[0][k] - matrix[1][k])
            if slope:
                p = -F(b, slope)
                if 0 <= p <= 1:
                    candidates.add(p)
    return max(min(p*matrix[0][j] + (1-p)*matrix[1][j] for j in range(len(matrix[0]))) for p in candidates)


def extra_problem(topic, variant):
    n = 4 + variant
    skill = 'permutations_combinations'
    rubric = [('Set up the relevant states or counting cases', 3), ('Justify the recurrence or strategic comparison', 3), ('Solve the equations or count the cases', 2), ('Evaluate the requested answer', 2)]
    if topic == 'toss':
        pattern = ('HTH', 'HHT')[variant]
        borders = [k for k in range(1, 4) if pattern[:k] == pattern[-k:]]
        value = F(sum(2**k for k in borders))
        trans = []
        for i in range(3):
            row = {}
            for c in 'HT':
                word = pattern[:i] + c
                if word == pattern:
                    continue
                j = max(k for k in range(3) if word.endswith(pattern[:k]))
                row[j] = row.get(j, F()) + F(1, 2)
            trans.append(row)
        check = equations(trans, [1]*3)[0]
        if variant == 0:
            work = 'E0=1+(E1+E0)/2, E1=1+(E1+E2)/2, E2=1+E0/2'
        else:
            work = 'E0=1+(E1+E0)/2, E1=1+(E2+E0)/2, E2=1+E2/2'
        stem = f'A fair coin is tossed until the consecutive pattern {pattern} first appears. Find the expected number of tosses, starting with no partial match, and show the first-step equations.'
        solution = f'Let E0, E1, E2 be the remaining expectations when the longest matched prefix has length 0, 1, 2. Conditioning on the next toss gives {work}; completing the pattern contributes zero remaining tosses. Solving these equations gives E0={value}.'
        skill = 'conditional_probability_bayes'
    elif topic == 'coupon':
        value = sum((F(n, n-k) for k in range(n)), F())
        trans = [{k: F(k, n), **({k+1: F(n-k, n)} if k+1 < n else {})} for k in range(n)]
        check = equations(trans, [1]*n)[0]
        stem = f'Each draw independently returns one of {n} equally likely labels. Find the expected number of draws needed to see every label, and explain your stages.'
        solution = f'After k distinct labels have appeared, a new label arrives with probability ({n}-k)/{n}. Its waiting time has mean {n}/({n}-k) by first-step analysis. Summing these {n} stage expectations by linearity yields {value} draws.'
        skill = 'discrete_expectation_linearity'
    elif topic == 'chain':
        p = (F(1,2), F(1,3))[variant]
        value = F(2)/(1-p)
        check = equations([{1:F(1,2), 2:F(1,2)}, {0:p}, {0:p}], [1,1,1])[0]
        stem = f'A process has transient states A, B, C and absorbing state D. From A it moves to B or C equally likely. From either B or C it moves to A with probability {p} and otherwise to D. Starting at A, find the expected number of transitions until D, showing your equations.'
        solution = f'Let a,b,c be expected remaining transitions. Then a=1+(b+c)/2, b=1+{p}a, and c=1+{p}a. Substitution yields a=2+{p}a, hence a={value}. The omitted transition probabilities go to D, whose remaining time is zero.'
        skill = 'conditional_probability_bayes'
    elif topic == 'catalan':
        value = F(comb(2*n,n), n+1)
        check = F(sum(sum(row)==0 and all(sum(row[:i])>=0 for i in range(1,2*n+1)) for row in product((1,-1), repeat=2*n)))
        stem = f'On a square grid, count paths from (0,0) to ({n},{n}) using only right and up steps that never go above the diagonal. Give a counting proof.'
        solution = f'Encode right as +1 and up as -1. There are C({2*n},{n}) paths in total. Reflect the prefix through the first step above the diagonal; this bijects invalid paths with paths having {n+1} steps of one kind and {n-1} of the other. The difference C({2*n},{n})-C({2*n},{n+1}) is {value}.'
    elif topic == 'caps':
        total, cap = 5+variant, 2
        value = F(sum((-1)**j * comb(3,j)*comb(total-j*(cap+1)+2,2) for j in range(3+1) if total-j*(cap+1)>=0))
        check = F(sum(sum(row)==total for row in product(range(cap+1), repeat=3)))
        stem = f'How many ordered triples of nonnegative integers sum to {total} if each entry is at most {cap}? Show an inclusion-exclusion argument.'
        solution = f'Without caps stars and bars gives C({total+2},2). For any chosen j entries exceeding {cap}, subtract {cap+1} from each; the remaining count is C({total}-(3j)+2,2), when nonnegative. Inclusion-exclusion sums (-1)^j C(3,j) times these counts, giving {value}.'
    elif topic == 'stopping':
        upper, start = 4+variant, 2
        value = F(start, upper)
        check = solve_chain(upper)
        stem = f'A fair random walk starts at {start} and moves one step up or down each turn, stopping on hitting 0 or {upper}. Use a stopped-martingale argument to find the probability of hitting {upper} first.'
        solution = f'The stopped position is bounded between 0 and {upper}; the walk hits an endpoint almost surely, so bounded optional stopping gives E[X_T]=E[X_0]={start}. If p is the upper-hitting probability then E[X_T]={upper}p+0(1-p), hence p={value}.'
        rubric = [('Identify the stopped martingale', 2), ('Justify stopping using boundedness and almost sure absorption', 3), ('Express the terminal expectation', 3), ('Solve for the probability', 2)]
        skill = 'conditional_probability_bayes'
    elif topic in ('game2', 'game3'):
        scale = variant+1
        matrix = [[3*scale,0],[0,scale]] if topic == 'game2' else [[2*scale,0,scale],[0,2*scale,scale]]
        value = F(3*scale,4) if topic == 'game2' else F(scale)
        check = game_check(matrix)
        p = F(1,4) if topic == 'game2' else F(1,2)
        q = '(1/4, 3/4)' if topic == 'game2' else '(1/2, 1/2, 0)'
        stem = f'In a zero-sum game, the row player maximizes and the column player minimizes the row payoff. The payoff matrix is {matrix}. Find the value and give optimal mixed strategies for both players; enter the value as the numeric answer.'
        solution = f'If the row player uses the first row with probability p, each column gives an affine expected payoff. Equalizing the first two gives p={p} and payoff {value}; checking every column shows this guarantees {value}. The column mixture {q} gives each row payoff {value}, so it caps the row player at {value}. The matching lower and upper bounds prove the value and optimality.'
        rubric = [('Write expected payoff against each column', 3), ('Find and check a guaranteeing row mixture', 3), ('Give a matching column mixture and upper bound', 3), ('State the value', 1)]
        skill = 'permutations_combinations'
    elif topic == 'bargain':
        total = 5+variant
        value = F(total-1)
        check = F(max(total-offer for offer in range(total+1) if offer >= 1))
        stem = f'One player proposes an integer split of {total} tokens, keeping some and offering the rest to a second player. The second player accepts or rejects; rejection gives both zero. The second player accepts exactly when offered at least 1 token. What is the first player?s payoff under optimal play? Explain by backward induction.'
        solution = f'At the response stage any offer of at least 1 is accepted and 0 is rejected. The proposer therefore compares accepted offers and keeps the most by offering exactly 1, obtaining {total}-1={value}; rejection would give 0.'
        rubric = [('Identify the response to each offer', 3), ('Determine which offers can be accepted', 2), ('Optimize the proposer?s retained tokens', 3), ('Compare with rejection and state the payoff', 2)]
    elif topic == 'symmetry':
        aces, kings = 2+variant, 3
        value = F(aces, aces+kings)
        rows = list(permutations(range(aces+kings)))
        check = F(sum(row[0] < aces for row in rows), len(rows))
        stem = f'A uniformly shuffled deck has {aces} distinct ace cards, {kings} distinct king cards, and 4 other distinct cards. What is the probability the first ace appears before the first king? Justify the symmetry.'
        solution = f'Ignore the other cards: they cannot affect which of the special cards appears first. Every one of the {aces+kings} ace-or-king cards is equally likely to be first among those cards. Since {aces} are aces, the probability is {aces}/{aces+kings}={value}.'
        skill = 'conditional_probability_bayes'
    else:
        raise ValueError(topic)
    return stem, value, check, solution, rubric, skill, n


def generate(seed=0):
    rows = []
    for topic in TOPICS:
        for variant in range(2):
            stem, value, check, solution, rubric, skill, n = problem(topic, variant)
            if value != check:
                continue
            concepts, length, insight = ((3, 3, 4) if topic in ('ballot', 'derangements', 'catalan', 'caps', 'game3') else (2, 3, 3))
            parts = dict(concepts=concepts, length=length, insight=insight, calculation=1 + (n >= 5) + (n >= 6))
            rows.append(dict(id=f'g_{FAMILY}_{len(rows)+1:04}', family=FAMILY, format='numeric', question_text=stem,
                             answer=str(value), answer_value=float(value), tolerance=0 if value.denominator == 1 else 0.0005,
                             solution=solution, rubric=[{'step': step, 'marks': marks} for step, marks in rubric],
                             tests=[{'skill': skill, 'w': 1.0}], difficulty_parts=parts, difficulty_raw=sum(parts.values()),
                             checked_by=('fractions+exact Markov solve' if topic in ('ruin', 'toss', 'coupon', 'chain', 'stopping') else 'fractions+independent enumeration')))
    return rows


if __name__ == '__main__':
    print(write_items(FAMILY, generate()))
