"""Probability questions; fractions are checked against finite outcome enumeration.

Difficulty rule: concepts, steps and insight are scored from the operations
required by each problem template. The calculation score starts at 1 and adds
one for at least 3 repeated terms, one for at least 6, and one when the largest
intermediate count is at least 100, capped at 4. Counts and term numbers come
from the actual parameters of each item, not from its assigned band.
"""
from fractions import Fraction as F
from itertools import product, permutations, combinations
from math import comb, factorial
import random

from bank.common import write_items

FAMILY = 'probability'
TOPICS = ('dice', 'coin', 'card', 'urn', 'bayes', 'independence', 'expectation', 'permutation', 'inclusion', 'geometric')
SKILLS = ('probability_axioms', 'binomial_distribution', 'probability_axioms', 'conditional_probability_bayes',
          'conditional_probability_bayes', 'probability_axioms', 'discrete_expectation_linearity',
          'permutations_combinations', 'inclusion_exclusion', 'geometric_negative_binomial')


# (distinct concepts, solution steps, insight): one profile per method.
METHODS = {
    'dice': (1, 2, 2), 'coin': (2, 2, 1), 'card': (2, 2, 1),
    'urn': (1, 1, 1), 'bayes': (2, 2, 2), 'independence': (1, 2, 1),
    'expectation': (2, 2, 2), 'permutation': (1, 2, 2),
    'inclusion': (2, 2, 1), 'geometric': (1, 2, 1),
}
HARD_METHODS = {
    'dice': (3, 3, 4), 'coin': (3, 3, 4), 'card': (3, 3, 4),
    'urn': (3, 4, 3), 'bayes': (3, 4, 3), 'independence': (3, 3, 4),
    'expectation': (3, 3, 4), 'permutation': (3, 3, 4),
    'inclusion': (3, 3, 4), 'geometric': (2, 4, 4),
}


def difficulty(topic, level, variant):
    """Score the template's method and the actual item's counting workload."""
    n = level + 2
    if level == 2:
        if topic in ('urn', 'bayes'):
            a, b = variant+3, 9 if topic == 'urn' else 8
            terms, magnitude = 4, a*(a-1)+b*(b-1)
        elif topic in ('expectation', 'permutation'):
            terms, magnitude = variant+4, factorial(variant+4)
        elif topic == 'inclusion':
            terms, magnitude = 7, 4*(variant+2)+2
        elif topic == 'geometric':
            terms, magnitude = variant+3, 2**(variant+3)
        elif topic == 'coin':
            terms, magnitude = variant+4, 2**(variant+4)
        elif topic == 'card':
            terms, magnitude = 3, comb((variant+3)*4, 2)
        else:
            terms, magnitude = 3, (variant+4)**3
        method = HARD_METHODS[topic]
    else:
        if topic == 'dice': terms, magnitude = n, (variant+4)**n
        elif topic == 'coin': terms, magnitude = n+variant, 2**(n+variant)
        elif topic == 'card': terms, magnitude = 2, comb((variant+2)*(n+2), 2)
        elif topic == 'urn': terms, magnitude = 1, variant+n+3
        elif topic == 'bayes': terms, magnitude = 2, variant+n+4
        elif topic == 'independence': terms, magnitude = n, (variant+4)**n
        elif topic == 'expectation': terms, magnitude = n, n*(variant+5)
        elif topic == 'permutation':
            terms, magnitude = n, factorial(n+variant+2)//factorial(variant+2)
        elif topic == 'inclusion': terms, magnitude = 2+level+1, 2*n+variant+7
        else:
            terms = n+4*level+variant
            magnitude = 2**terms
        method = METHODS[topic]
        if level == 1 and topic == 'bayes':
            method = (2, 3, 2)  # weighted likelihoods and normalization
        if level == 1 and topic == 'inclusion':
            method = (3, 3, 2)  # union, overlap and complement
    calculation = min(4, 1 + (terms >= 3) + (terms >= 6) + (magnitude >= 100))
    return dict(zip(('concepts', 'length', 'insight', 'calculation'), (*method, calculation)))


def hard_problem(topic, variant):
    """Multi-step items checked by enumerating the stated finite experiment."""
    if topic in ('urn', 'bayes'):
        a, b = variant+3, 9 if topic == 'urn' else 8
        outcomes = [(box, i, j) for box in (0, 1) for i in range(10) for j in range(10) if i != j]
        both = [x for x in outcomes if x[1] < (a if x[0] == 0 else b) and x[2] < (a if x[0] == 0 else b)]
        check = F(sum(x[0] == 0 for x in both), len(both))
        wa, wb = a*(a-1), b*(b-1)
        return (f'Two equally likely urns each hold 10 balls. Urn A contains {a} red balls; urn B contains {b}. Choose an urn, then draw two balls without replacement. Given both are red, what is the probability urn A was chosen?',
                F(wa,wa+wb), check, f'The two-red likelihoods are {wa}/90 and {wb}/90. Equal priors cancel, so the posterior is {wa}/({wa}+{wb}).')
    if topic == 'expectation':
        size = variant+4
        outcomes = list(permutations(range(size)))
        total = sum(sum(i == x for i,x in enumerate(row)) for row in outcomes)
        return (f'{size} distinct letters are randomly placed into {size} addressed envelopes, one per envelope. What is the expected number of letters in their matching envelopes?',
                F(1), F(total,len(outcomes)), f'Each letter matches with probability 1/{size}. Add the {size} indicator expectations to obtain 1.')
    if topic == 'permutation':
        size = variant+4
        outcomes = list(permutations(range(size)))
        count = sum(any(i == x for i,x in enumerate(row)) for row in outcomes)
        inclusion = sum((-1)**(k+1)*comb(size,k)*factorial(size-k) for k in range(1,size+1))
        return (f'{size} distinct letters are randomly placed into {size} addressed envelopes. How many assignments have at least one letter in its matching envelope?',
                F(inclusion), F(count), f'Apply inclusion-exclusion to the events that each letter matches: the alternating sum is {inclusion}.')
    if topic == 'inclusion':
        k = variant+2
        # Three overlapping ranges give explicit pair and triple intersections.
        sets = [set(range(0,2*k+2)), set(range(k,3*k+2)), set(range(2*k,4*k+2))]
        a,b,c=map(len,sets); ab=len(sets[0]&sets[1]); ac=len(sets[0]&sets[2]); bc=len(sets[1]&sets[2]); abc=len(sets[0]&sets[1]&sets[2])
        total=a+b+c-ab-ac-bc+abc
        return (f'Among workshop attendees, {a} use A, {b} use B and {c} use C. The pairwise overlaps AB, AC and BC are {ab}, {ac} and {bc}; {abc} use all three. How many use at least one tool?',
                F(total), F(len(set.union(*sets))), f'Add the three group sizes, subtract all three pairwise overlaps, then add the triple overlap: {total}.')
    if topic == 'geometric':
        prior, window = variant+2, variant+3
        outcomes=list(product((0,1),repeat=window))
        hits=sum(any(x) for x in outcomes)
        return (f'A fair coin has shown tails on its first {prior} tosses. Given that history, what is the probability the first head appears within the next {window} tosses?',
                1-F(1,2)**window, F(hits,len(outcomes)), f'The past tails do not change future tosses. Subtract the probability of {window} further tails from 1.')
    if topic == 'coin':
        trials, heads = variant+4, 2
        outcomes=list(product((0,1),repeat=trials))
        conditioned=[x for x in outcomes if any(x)]
        hits=sum(sum(x)==heads for x in conditioned)
        return (f'A fair coin is tossed {trials} times. Given that at least one head occurred, what is the probability that exactly {heads} heads occurred?',
                F(comb(trials,heads),2**trials-1), F(hits,len(conditioned)), f'Exactly {heads} heads has {comb(trials,heads)} sequences; the condition excludes only the all-tails sequence.')
    if topic == 'card':
        suits, ranks=variant+3, 4
        cards=list(product(range(suits),range(ranks)))
        pairs=list(combinations(cards,2))
        conditioned=[x for x in pairs if any(card[0]==0 for card in x)]
        hits=sum(a[0]==b[0] for a,b in conditioned)
        denom=comb(suits*ranks,2)-comb((suits-1)*ranks,2)
        return (f'A deck has {suits} suits with {ranks} cards in each suit. Two cards are drawn without replacement. Given that at least one is from suit A, what is the probability both are from the same suit?',
                F(comb(ranks,2),denom), F(hits,len(conditioned)), f'The condition leaves {denom} possible pairs; only the {comb(ranks,2)} pairs of two A cards satisfy both conditions.')
    if topic == 'independence':
        sides=variant+4; trials=3
        outcomes=list(product(range(1,sides+1),repeat=trials))
        conditioned=[x for x in outcomes if any(v<=2 for v in x)]
        hits=sum(sum(v<=2 for v in x)==1 for x in conditioned)
        count=trials*2*(sides-2)**(trials-1); denom=sides**trials-(sides-2)**trials
        return (f'A fair {sides}-sided die is rolled three times. Given at least one roll is at most 2, what is the probability exactly one roll is at most 2?',
                F(count,denom), F(hits,len(conditioned)), f'There are {count} ordered outcomes with exactly one success and {denom} with at least one; divide.')
    sides=variant+4; target=sides+2
    outcomes=list(product(range(1,sides+1),repeat=3))
    conditioned=[x for x in outcomes if sum(x)==target]
    hits=sum(any(v==1 for v in x) for x in conditioned)
    # Count sum-constrained outcomes with and without a 1 by dynamic convolution.
    def count(allowed):
        counts={0:1}
        for _ in range(3):
            nxt={}
            for total,ways in counts.items():
                for face in allowed: nxt[total+face]=nxt.get(total+face,0)+ways
            counts=nxt
        return counts.get(target,0)
    total=count(range(1,sides+1)); no_ones=count(range(2,sides+1))
    return (f'Three fair {sides}-sided dice are rolled. Given their sum is {target}, what is the probability at least one die shows 1?',
            F(total-no_ones,total), F(hits,len(conditioned)), f'Among {total} ordered outcomes with the stated sum, {no_ones} contain no 1; subtract and divide by {total}.')


def problem(topic, level, variant):
    """Return stem, exact formula, independently enumerated answer and explanation."""
    if level == 2:
        return hard_problem(topic, variant)
    n = level + 2
    if topic == 'dice':
        sides = variant + 4
        target = n + variant + 2
        outcomes = list(product(range(1, sides + 1), repeat=n))
        hits = sum(sum(x) == target for x in outcomes)
        # Coefficient of x^(target-n) in (1+x+...+x^(sides-1))^n.
        count = sum((-1)**j * comb(n, j) * comb(target - sides*j - 1, n-1)
                    for j in range(n+1) if target - sides*j - 1 >= n-1)
        return (f'{n} fair {sides}-sided dice, numbered 1 to {sides}, are rolled. What is the probability their sum is {target}?',
                F(count, sides**n), F(hits, len(outcomes)), f'There are {count} matching ordered outcomes out of {sides**n}.')
    if topic == 'coin':
        trials = n + variant
        heads = level + 1
        hits = sum(sum(x) == heads for x in product((0, 1), repeat=trials))
        count = comb(trials, heads)
        return (f'A fair coin is tossed {trials} times. What is the probability of exactly {heads} heads?',
                F(count, 2**trials), F(hits, 2**trials), f'Choose the {heads} head positions: {count} of {2**trials} equally likely sequences.')
    if topic == 'card':
        suits = variant + 2
        ranks = n + 2
        cards = list(product(range(suits), range(ranks)))
        count = suits * comb(ranks, 2)
        hits = sum(a[0] == b[0] for a, b in combinations(cards, 2))
        return (f'A custom deck has {suits} suits and {ranks} distinct cards per suit. Two cards are drawn without replacement. What is the probability they have the same suit?',
                F(count, comb(len(cards), 2)), F(hits, comb(len(cards), 2)), f'There are {count} same-suit pairs among {comb(len(cards), 2)} pairs.')
    if topic == 'urn':
        red, blue = variant + 2, n + 2
        balls = list(range(red + blue))
        outcomes = list(permutations(balls, 2))
        conditioned = [x for x in outcomes if x[0] < red]
        hits = sum(x[1] < red for x in conditioned)
        return (f'An urn contains {red} red and {blue} blue balls. Two are drawn without replacement. Given the first is red, what is the probability the second is red?',
                F(red-1, red+blue-1), F(hits, len(conditioned)), f'After a red ball is removed, {red-1} of the {red+blue-1} remaining balls are red.')
    if topic == 'bayes':
        a, b = variant + 2, n + 2
        # Two equally likely boxes, with total 10 balls in each.
        outcomes = [(box, ball) for box in range(2) for ball in range(10)]
        if level == 1:
            outcomes = [(box, ball) for box in (0, 1, 1) for ball in range(10)]
        red = [x for x in outcomes if x[1] < (a if x[0] == 0 else b)]
        hits = sum(x[0] == 0 for x in red)
        if level == 1:
            return (f'Box A is chosen with probability 1/3 and box B with probability 2/3. Each has 10 balls; A has {a} red and B has {b}. Given one red draw, what is the probability A was chosen?',
                    F(a, a+2*b), F(hits, len(red)), f'The weighted red counts are {a} and {2*b}; normalize to {a}/({a}+{2*b}).')
        return (f'Choose box A or B with equal probability, then draw one ball. Each box has 10 balls; A has {a} red balls and B has {b}. Given a red ball, what is the probability box A was chosen?',
                F(a, a+b), F(hits, len(red)), f'Among the equally weighted red outcomes, {a} come from A and {b} from B.')
    if topic == 'independence':
        sides = variant + 4
        trials = n
        outcomes = list(product(range(1, sides+1), repeat=trials))
        hits = sum(all(v <= 2 for v in x) for x in outcomes)
        return (f'A fair {sides}-sided die is rolled {trials} times. What is the probability every roll is at most 2?',
                F(2, sides)**trials, F(hits, len(outcomes)), f'Each roll succeeds with probability 2/{sides}; multiply across {trials} independent rolls.')
    if topic == 'expectation':
        sides = variant + 4
        outcomes = list(product(range(1, sides+1), repeat=n))
        enumerated = F(sum(sum(x) for x in outcomes), len(outcomes))
        return (f'Roll {n} independent fair {sides}-sided dice numbered 1 to {sides}. What is the expected sum?',
                F(n*(sides+1), 2), enumerated, f'One die has mean ({sides}+1)/2; linearity gives {n} times that mean.')
    if topic == 'permutation':
        size = n + variant + 2
        places = n
        count = factorial(size)//factorial(size-places)
        enumerated = sum(1 for _ in permutations(range(size), places))
        return (f'From {size} distinct applicants, how many ordered selections fill {places} distinct positions, with no applicant repeated?',
                F(count), F(enumerated), f'Multiply the decreasing choices: {size}!/({size}-{places})! = {count}.')
    if topic == 'inclusion':
        a, b, overlap = n + variant + 3, n + 4, level + 1
        first = set(range(a)); second = set(range(a-overlap, a-overlap+b))
        if level == 1:
            total = a+b-overlap+variant+3
            return (f'Among {total} people, {a} use A, {b} use B, and {overlap} use both. How many use neither?',
                    F(total-(a+b-overlap)), F(len(set(range(total))-(first | second))),
                    f'First find {a}+{b}-{overlap} using at least one tool, then subtract from {total}.')
        return (f'In a group, {a} people use tool A, {b} use tool B, and {overlap} use both. How many use at least one of the tools?',
                F(a+b-overlap), F(len(first | second)), f'Add {a} and {b}, then subtract the {overlap} counted twice.')
    trials = n + 4*level + variant
    outcomes = list(product((0, 1), repeat=trials))
    hits = sum(not any(x[:-1]) and x[-1] == 1 for x in outcomes)
    return (f'A fair coin is tossed until the first head. What is the probability that the first head appears on toss {trials}?',
            F(1, 2)**trials, F(hits, len(outcomes)), f'The first {trials-1} tosses must be tails and the last heads, giving (1/2)^{trials}.')


def distractors(topic, level, variant):
    n = level + 2
    if topic == 'dice':
        sides, target = variant + 4, n + variant + 2
        outcomes = list(product(range(1, sides+1), repeat=n))
        exact = sum(sum(x) == target for x in outcomes)
        return [(F(sum(sum(x) <= target for x in outcomes), len(outcomes)), 'Counts sums at most the target instead of exactly the target.'),
                (F(sum(sum(x) >= target for x in outcomes), len(outcomes)), 'Counts sums at least the target instead of exactly the target.'),
                (F(1, len(outcomes)), 'Counts only one ordered outcome and misses the other combinations.'),
                (F(exact, sides**(n-1)), 'Uses the outcome count for one fewer die in the denominator.')]
    if topic == 'coin':
        trials, heads = n+variant, level+1
        return [(F(1,2**trials), 'Counts one particular ordering of heads instead of all orderings.'),
                (1-F(comb(trials,heads),2**trials), 'Finds the complement instead of exactly the requested number of heads.'),
                (F(sum(comb(trials,k) for k in range(heads+1)),2**trials), 'Counts at most the requested number of heads.'),
                (F(comb(trials,heads-1),2**trials), 'Counts one fewer head than requested.')]
    if topic == 'card':
        suits, ranks = variant+2, n+2
        value = F(ranks-1, suits*ranks-1)
        return [(F(1,suits), 'Treats the draw as if the first card were replaced.'),
                (1-value, 'Finds the probability of different suits.'),
                (F(suits-1,suits*ranks-1), 'Matches ranks instead of suits.'),
                (F(ranks,suits*ranks-1), 'Includes the removed card among possible matching cards.')]
    if topic == 'urn':
        red, blue = variant+2, n+2
        return [(F(red,red+blue), 'Treats the first ball as replaced.'),
                (F(blue,red+blue-1), 'Finds the chance of blue instead of red on the second draw.'),
                (F(red-1,red+blue), 'Removes a red ball from the numerator but not the total.'),
                (F(red,red+blue-1), 'Reduces the total but forgets to remove the red ball.')]
    if topic == 'bayes':
        a,b=variant+2,n+2
        if level == 1:
            return [(F(a, a+b), 'Treats the two boxes as equally likely.'),
                    (F(2*b, a+2*b), 'Finds the posterior of B rather than A.'),
                    (F(a,10), 'Uses P(red | A) instead of P(A | red).'),
                    (F(1,3), 'Uses the prior without updating for the red draw.')]
        return [(F(a,10), 'Uses P(red | A) instead of P(A | red).'),
                (F(b,a+b), 'Finds P(B | red) instead of P(A | red).'),
                (F(a+b,20), 'Reports the overall probability of red rather than the conditional probability.'),
                (F(1,2), 'Keeps the prior probability and ignores the red observation.')]
    if topic == 'independence':
        sides=variant+4
        return [(F(2,sides), 'Uses the probability of just one successful roll.'),
                (1-F(2,sides)**n, 'Finds the complement of every roll succeeding.'),
                (F(n*2,sides), 'Adds the probabilities of independent events instead of multiplying.'),
                (F(2,sides)**(n-1), 'Omits one roll from the product.')]
    if topic == 'expectation':
        sides=variant+4
        return [(F(sides+1,2), 'Uses the mean of one die rather than the sum of all dice.'),
                (F(n*sides,2), 'Uses sides/2 rather than (sides+1)/2 as the mean of one die.'),
                (F(n*(sides-1),2), 'Uses the mean of a die numbered from 0 to sides-1.'),
                (F(n*(sides+2),2), 'Includes a non-existent extra die face in the average.')]
    if topic == 'permutation':
        size,places=n+variant+2,n
        return [(F(comb(size,places)), 'Treats ordered positions as an unordered selection.'),
                (F(size**places), 'Allows the same applicant to be selected more than once.'),
                (F(factorial(size)), 'Orders every applicant instead of filling only the specified positions.'),
                (F(factorial(size-1)//factorial(size-places)), 'Forgets the first position in the product of choices.')]
    if topic == 'inclusion':
        a,b,overlap=n+variant+3,n+4,level+1
        if level == 1:
            total=a+b-overlap+variant+3
            return [(F(a+b-overlap), 'Counts the people using at least one tool instead of neither.'),
                    (F(total-a-b), 'Subtracts both groups without restoring the overlap.'),
                    (F(total-a-b-overlap), 'Subtracts the overlap instead of adding it back.'),
                    (F(total-a), 'Counts everyone who does not use A, including B-only users.')]
        return [(F(a+b), 'Adds the groups without removing the overlap counted twice.'),
                (F(a+b-2*overlap), 'Subtracts the overlap twice instead of once.'),
                (F(a-overlap), 'Counts only people using A but not B.'),
                (F(b-overlap), 'Counts only people using B but not A.')]
    trials=n+4*level+variant
    value=F(1,2)**trials
    return [(1-value, 'Finds the complement of first success on the stated toss.'),
            (F(1,2)**(trials-1), 'Forgets that the final toss must be heads.'),
            (F(trials,2**trials), 'Counts sequences with one head anywhere instead of at the stated toss.'),
            (F(1,2), 'Uses the probability of heads on one toss without requiring earlier tails.')]


def hard_distractors(topic, variant):
    if topic in ('urn', 'bayes'):
        a,b=variant+3,9 if topic == 'urn' else 8
        return [(F(a*(a-1),90), 'Uses P(two red | A) instead of P(A | two red).'),
                (F(b*(b-1),a*(a-1)+b*(b-1)), 'Finds the posterior probability of B rather than A.'),
                (F(a*a,a*a+b*b), 'Treats the draws as if each ball were replaced.'),
                (F(1,2), 'Uses the prior without updating for the draws.')]
    if topic == 'expectation':
        size=variant+4; permutations_list=list(permutations(range(size)))
        at_least=sum(any(i==v for i,v in enumerate(row)) for row in permutations_list)
        return [(F(at_least,len(permutations_list)), 'Finds the probability of at least one match instead of the expected count.'),
                (F(1,size), 'Counts the match probability of one letter instead of summing all indicators.'),
                (F(size-1), 'Finds the expected number of non-matches instead of matches.'),
                (F(size), 'Treats every letter as certain to match.')]
    if topic == 'permutation':
        size=variant+4; rows=list(permutations(range(size)))
        none=sum(not any(i==v for i,v in enumerate(row)) for row in rows)
        one=sum(sum(i==v for i,v in enumerate(row))==1 for row in rows)
        return [(F(none), 'Counts assignments with no matches instead of at least one.'),
                (F(one), 'Counts exactly one match instead of at least one.'),
                (F(factorial(size)), 'Counts every assignment, including those with no matches.'),
                (F(factorial(size-1)), 'Counts only assignments where one specified letter matches.')]
    if topic == 'inclusion':
        k=variant+2; sets=[set(range(0,2*k+2)),set(range(k,3*k+2)),set(range(2*k,4*k+2))]
        a,b,c=map(len,sets); ab=len(sets[0]&sets[1]); ac=len(sets[0]&sets[2]); bc=len(sets[1]&sets[2]); abc=len(sets[0]&sets[1]&sets[2])
        return [(F(a+b+c), 'Adds all three groups without subtracting overlaps.'),
                (F(a+b+c-ab-ac-bc), 'Subtracts all pairwise overlaps but forgets to add the triple overlap back.'),
                (F(a+b+c-ab-bc), 'Forgets to subtract the A-C overlap.'),
                (F(a+b+c-ab-ac-bc-abc), 'Subtracts the triple overlap instead of adding it back.')]
    if topic == 'geometric':
        prior,window=variant+2,variant+3; value=1-F(1,2)**window
        return [(1-value, 'Finds the probability of no head in the window instead of at least one.'),
                (F(1,2)**prior*value, 'Includes the probability of the already observed history instead of conditioning on it.'),
                (F(1,2)**window, 'Counts only the sequence with all heads, not at least one head.'),
                (F(1,2)**(window+1), 'Finds first head after an extra tail rather than within the window.')]
    if topic == 'coin':
        trials=variant+4; total=2**trials-1; count=comb(trials,2)
        return [(F(count,2**trials), 'Uses the unconditional sample space and includes the excluded all-tails sequence.'),
                (1-F(count,total), 'Finds the complement within the conditioned sample space.'),
                (F(1,total), 'Counts only one ordering of the two heads.'),
                (F(comb(trials,1),total), 'Counts exactly one head instead of exactly two.')]
    if topic == 'card':
        suits,ranks=variant+3,4; denom=comb(suits*ranks,2)-comb((suits-1)*ranks,2); value=F(comb(ranks,2),denom)
        return [(F(1,2*suits-1), 'Treats the cards as drawn with replacement before conditioning.'),
                (1-value, 'Finds different suits given the condition.'),
                (F(comb(ranks,2),comb(suits*ranks,2)), 'Finds two A cards without conditioning on at least one A.'),
                (F(ranks-1,suits*ranks-1), 'Finds same suits without conditioning on at least one A.')]
    if topic == 'independence':
        sides=variant+4; count=3*2*(sides-2)**2; denom=sides**3-(sides-2)**3
        return [(F(count,sides**3), 'Finds exactly one success without conditioning on at least one.'),
                (1-F(count,denom), 'Finds the complement within the conditioned outcomes.'),
                (F(2,sides), 'Uses the success probability for one roll rather than the conditional probability.'),
                (F(2*(sides-2)**2,denom), 'Counts a success in only one specified position.')]
    sides=variant+4; target=sides+2
    outcomes=[x for x in product(range(1,sides+1),repeat=3) if sum(x)==target]
    hits=sum(any(v==1 for v in x) for x in outcomes)
    return [(1-F(hits,len(outcomes)), 'Finds the conditional probability of no 1 rather than at least one 1.'),
            (F(hits,sides**3), 'Finds the joint probability without conditioning on the sum.'),
            (F(sum(x[0]==1 for x in outcomes),len(outcomes)), 'Counts a 1 on only the first die.'),
            (F(sum(sum(v==1 for v in x)==1 for x in outcomes),len(outcomes)), 'Counts exactly one 1 rather than at least one.')]


def generate(seed=0):
    rng = random.Random(seed)
    rows = []
    key_positions = []
    for ti, topic in enumerate(TOPICS):
        for level in range(3):
            for variant in range(5):
                stem, value, check, solution = problem(topic, level, variant)
                if value != check:
                    continue
                parts = difficulty(topic, level, variant)
                item = dict(id=f'g_probability_{len(rows)+1:04}', family=FAMILY, question_text=stem,
                            solution=solution, tests=[{'skill': SKILLS[ti], 'w': 1.0}],
                            difficulty_parts=parts, difficulty_raw=sum(parts.values()), checked_by='fractions+enumeration')
                choices = [(value, '')]
                if len(rows) % 2 == 0:
                    candidates = hard_distractors(topic, variant) if level == 2 else distractors(topic, level, variant)
                    for candidate in candidates:
                        if candidate[0] not in [v for v, _ in choices]:
                            choices.append(candidate)
                        if len(choices) == 4:
                            break
                if len(choices) < 4:
                    item['question_text'] += ' Give an exact value.'
                    item.update(format='numeric', answer=str(value), answer_value=float(value), tolerance=0)
                else:
                    rng.shuffle(choices)
                    correct = next(i for i, (_, why) in enumerate(choices) if not why)
                    if not key_positions:
                        key_positions = list(range(4))
                        rng.shuffle(key_positions)
                    target = key_positions.pop()
                    choices[correct], choices[target] = choices[target], choices[correct]
                    item.update(format='mcq', options=[str(v) for v, _ in choices],
                                answer='ABCD'[next(i for i, (_, why) in enumerate(choices) if not why)],
                                distractor_reasons=[why for _, why in choices])
                rows.append(item)
    return rows


if __name__ == '__main__':
    print(write_items(FAMILY, generate()))
