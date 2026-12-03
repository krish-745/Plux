"""Discrete mathematics items. Each band has two practice families and one fresh-check family."""

from fractions import Fraction as F
from math import comb, factorial, gcd, lcm, perm

from .items import choice as mcq
from .items import numeric as num
from .items import select as msq


def binomial_theorem(i):
    n, a = 5 + i, 2 + i
    return (
        (num("coefficient-position", f"Find the coefficient of x^2 in (1+x)^{n}.", comb(n, 2)),
         num("evaluate-coefficient-sum", f"Add all the coefficients of (x+{a})^{n}.", (a + 1)**n),
         num("signed-linear-coefficient", f"Find the coefficient of x in (1-x)^{n}.", -n)),
        (num("scaled-factor-coefficient", f"Find the coefficient of x^3 in ({a}+2x)^{n}.", comb(n, 3)*8*a**(n-3)),
         num("alternating-signed-coefficient", f"Find the coefficient of x^3 in (1-{a}x)^{n}.", -comb(n, 3)*a**3),
         num("sum-of-even-coefficients", f"Add the coefficients of the even powers of x in (1+x)^{n}.", 2**(n-1))),
        (num("constant-term-laurent", f"Find the constant term in (x+{a}/x)^{2*n}.", comb(2*n,n)*a**n),
         num("product-overlapping-terms", f"Find the coefficient of x^3 in (1+x)^{n}(1-x)^{n+1}.", n),
         mcq("weighted-coefficient-sum", f"If c_k is the coefficient of x^k in (1+{a}x)^{n}, find the sum of k*c_k over all k.", n*a*(1+a)**(n-1), [(1+a)**n, n*(1+a)**(n-1), n*a*(1+a)**n], i)),
    )


def conditional_probability_bayes(i):
    a, b, c = 2+i, 6+i, 12+i
    return (
        (mcq("table-condition", f"Among {c} blue tickets, {a} win. What is P(win given blue)?", F(a,c), [F(1,c), F(c-a,c), F(a,c+a)], i),
         num("joint-over-marginal", f"P(A and B)={(a/20):.2f} and P(B)={(b/10):.1f}. Give P(A given B) as a decimal.", F(a,2*b)),
         mcq("condition-defines-denominator", f"Of {c} late trains, {a} are express. Which group is the denominator for P(express given late)?", f"All {c} late trains", [f"The {a} late express trains",f"The {c-a} late non-express trains","All express trains, late or on time"], i)),
        (num("two-source-posterior", f"Printer A makes {b} items with {a} defects. Printer B makes {c} items with one defect. A randomly drawn item is defective. Give P(it came from A) as a decimal.", F(a,a+1)),
         num("conditional-without-replacement", f"An urn has {a} red and {b} blue balls. The first of two draws without replacement was red. Give P(the second is blue) as a decimal.", F(b,a+b-1)),
         num("reverse-condition-from-joint", f"P(A)={b/10:.1f}, P(B)={a/10:.1f}, and P(B given A)=0.25. Give P(A given B) as a decimal.", F(b,4*a))),
        (num("negative-test-posterior", f"A condition is present in {a} of every 20 cases. The test misses half the cases with the condition and falsely flags one tenth of cases without it. Give P(condition given a negative result) as a decimal.", F(5*a,5*a+9*(20-a))),
         num("three-source-mixture", f"A supplier is chosen uniformly among A, B, C. Failure rates are {a}%, {b}%, and {c}%. A failure occurred. Give the posterior probability of supplier B as a decimal.", F(b,a+b+c)),
         num("at-least-one-success-conditioning", f"Two independent trials each succeed with probability 0.{a}. Given at least one success, give the probability of two successes as a decimal.", F(a,20-a))),
    )


def connectives_truth_tables(i):
    p, q = ((0,0),(0,1),(1,0))[i]
    return (
        (num("evaluate-and", f"For p={p} and q={q}, evaluate p AND q. Use 1 for true and 0 for false.", p & q),
         num("evaluate-or", f"For p={p} and q={q}, evaluate p OR q. Use 1 for true and 0 for false.", p | q),
         num("evaluate-negated-variable", f"In a truth table with p={p} and q={q}, evaluate NOT q. Use 1 for true and 0 for false.", 1-q)),
        (num("nested-connectives", f"With p={p}, q={q}, and r=1, evaluate (NOT p OR q) AND r. Use 1 or 0.", (1-p)|q),
         num("material-implication", f"With p={p} and q={q}, evaluate the material implication p → q. Use 1 or 0.", (1-p)|q),
         num("exclusive-or-from-inputs", f"With p={p} and q={q}, evaluate (p OR q) AND NOT(p AND q). Use 1 or 0.", p^q)),
        (num("truth-table-row-count", f"Across all assignments to {3+i} variables, on how many rows is (p XOR q) AND r true? Unused variables are free.", 2**i*2),
         num("nested-implications-count", f"Across all assignments to {3+i} variables, count the rows where (p → q) AND (q → r) is true. Unused variables are free.", 4*2**i),
         num("recover-one-input", f"Set p={1-p} and r={q}. If (p XOR q) XOR r evaluates to 1, what is q? Use 1 or 0.", 1^(1-p)^q)),
    )


def cyclic_groups(i):
    n, a = ((12, 8), (18, 12), (20, 15))[i]
    return (
        (num("order-of-standard-generator", f"What is the order of the element 1 in the additive group Z/{n}Z?", n),
         num("one-step-in-cyclic-group", f"In the additive group Z/{n}Z, what least nonnegative residue comes after {n-1} when stepping by 1?", 0),
         num("order-of-identity", f"In the additive cyclic group Z/{n}Z, what is the order of the identity element?", 1)),
        (num("order-from-gcd", f"What is the order of the element {a} in the additive group Z/{n}Z?", n//gcd(n,a)),
         num("subgroup-size-from-generator", f"In Z/{n}Z under addition, how many residues belong to the subgroup generated by {a-2}?", n//gcd(n,a-2)),
         num("index-of-generated-subgroup", f"What is the index of the subgroup generated by {a} in the additive group Z/{n}Z?", gcd(n,a))),
        (num("count-generators", f"How many elements generate the entire additive group Z/{n}Z?", sum(gcd(t,n)==1 for t in range(n))),
         num("join-of-subgroups", f"How many residues are in the smallest additive subgroup of Z/{n}Z containing both {a} and {a-2}?", n//gcd(n,gcd(a,a-2))),
         num("elements-of-exact-order", f"How many elements of Z/{n}Z under addition have order exactly {n//gcd(n,a)}?", sum(n//gcd(t,n)==n//gcd(n,a) for t in range(n)))),
    )


def divisibility_gcd(i):
    m = 3+i
    a, b = 12*m, 18*m
    return (
        (num("read-a-remainder", f"What remainder is left when {a+2} is divided by {m}?", 2),
         num("quotient-of-exact-division", f"How many copies of {m} sum to {b}?", 18),
         num("smallest-common-divisor-above-one", f"What is the smallest common divisor greater than 1 of {a} and {b}?", 2)),
        (num("euclidean-gcd", f"Compute gcd({a}, {b}).", gcd(a,b)),
         num("least-common-multiple", f"Compute lcm({a}, {b}).", lcm(a,b)),
         num("remainder-gcd-invariance", f"Compute gcd({b+a}, {b}).", gcd(a,b))),
        (num("bezout-smallest-positive", f"What is the smallest positive integer of the form {a}x+{b}y for integers x,y?", gcd(a,b)),
         num("count-common-multiples", f"How many positive integers at most {100*m} are divisible by both {a} and {b}?", 100*m//lcm(a,b)),
         num("recover-missing-multiple", f"Two positive integers are {a} and x. Their gcd is {6*m} and lcm is {36*m}. Find x.", b)),
    )


def functions_discrete(i):
    a, b = 2+i, 5+i
    return (
        (num("evaluate-linear-map", f"For f(x)={a}x+1, compute f({b}).", a*b+1),
         num("image-cardinality", f"How many different values does f(x)=x mod {a} take on the integers 0 through {2*a-1}?", a),
         num("single-fibre-size", f"On the integers 1 through {2*b}, how many inputs map to 0 under f(x)=x mod 2?", b)),
        (num("compose-two-functions", f"If f(x)={a}x+1 and g(x)=x-{b}, compute f(g({2*b})).", a*b+1),
         num("inverse-value", f"The map f(x)={a}x+{b} is a bijection on the real numbers. Find f^(-1)({a*b+b}).", b),
         num("count-injections", f"How many injections exist from a labelled {a}-element set into a labelled {b}-element set?", perm(b,a))),
        (num("count-surjections-to-two", f"How many functions from a labelled {b}-element set onto a labelled 2-element set are surjective?", 2**b-2),
         num("permutation-fixed-value", f"How many bijections of a labelled {b}-element set satisfy f(1)=1 and f(2)=2?", factorial(b-2)),
         num("fixed-point-of-composition", f"Let f(x)={a}x+{(2*a-1)*b} and g(x)=2x. Find the real fixed point of f(g(x)).", -b)),
    )


def generating_functions(i):
    a, n = 2+i, 4+i
    return (
        (num("read-polynomial-coefficient", f"What is [x^2] of 1+{n}x+{a}x^2?", a),
         num("one-shift", f"For F(x)=1+{a}x+{n}x^2, what is [x^3] of xF(x)?", n),
         num("coefficientwise-addition", f"What is [x] of (1+{a}x)+(1+{n}x^2)?", a)),
        (num("convolution-of-polynomials", f"What is [x^2] of (1+{a}x+2x^2)(1+{n}x)?", 2+a*n),
         num("geometric-series-coefficient", f"In the ordinary power series about 0 for 1/(1-{a}x), what is [x^3]?", a**3),
         num("multiply-by-a-binomial", f"If F(x)=sum of x^k over k≥0, what is [x^{n}] in (1-x)F(x)?", 0)),
        (num("restricted-integer-solutions", f"Use the coefficient of x^{n} in (1+x+x^2)(1-x)^(-2) to count nonnegative triples with x1≤2 and sum {n}. What is the count?", 3*n),
         num("squared-geometric-series", f"What is [x^{n}] of 1/(1-{a}x)^2 as a formal power series?", (n+1)*a**n),
         num("recover-by-differencing", f"Let F(x) have coefficient a_k=(k+1)^2 for every k≥0. Find [x^{n}] of (1-x)^2 F(x).", 2)),
    )


def graph_terminology(i):
    n = 5+i
    return (
        (mcq("path-edge-count", f"A simple path visits {n} distinct vertices. How many edges does it traverse?", n-1, [n,n+1,comb(n,2)], i),
         num("cycle-edge-count", f"A simple cycle contains {n} vertices. How many edges does it contain?", n),
         num("isolated-vertex-degree", f"In a graph on {n} vertices, vertex v touches no edge. What is its degree?", 0)),
        (num("complete-graph-edge-count", f"How many edges are in the simple undirected complete graph K_{n}?", comb(n,2)),
         num("component-count", f"A graph is the disjoint union of a path on {n} vertices and two isolated vertices. How many connected components are there?", 3),
         num("degree-sum", f"An undirected graph has {2*n} edges. What is the sum of all vertex degrees?", 4*n)),
        (num("complement-of-cycle", f"The complement of a simple cycle on {n} vertices uses the same vertex set. What is the degree of a vertex in the complement?", n-3),
         num("complete-bipartite-edge-count", f"How many edges are in the simple complete bipartite graph K_(3,{n})?", 3*n),
         num("bridge-count-across-components", f"A graph consists of an {n}-cycle, a triangle, and a single edge joining one vertex of each cycle. How many bridges does the graph have?", 1)),
    )


def groups(i):
    n = 5+i
    return (
        (num("additive-identity", f"What is the least nonnegative representative of the identity under addition modulo {n}?", 0),
         num("additive-inverse", f"What is the least nonnegative additive inverse of 2 modulo {n}?", n-2),
         mcq("unique-group-identity", f"In a group of order {n}, how many identity elements exist?", 1, [0,2,n], i)),
        (num("solve-additive-group-equation", f"In Z/{n}Z, find the least nonnegative solution of x+3=1.", n-2),
         mcq("inverse-of-a-product", f"In a group of order {n}, what expression is always the inverse of ab?", "b⁻¹a⁻¹", ["ab","a⁻¹b⁻¹","ba"], i),
         num("order-divides-group-size", f"A group has order {n}! and contains a subgroup of order {(n-1)}!. What is the index of the subgroup?", n)),
        (num("proper-subgroup-quotient", f"In the additive group modulo {2*n}, take the subgroup of even residues. How many cosets does it have?", 2),
         num("conjugation-preserves-order", f"If a has order {n} in a group and g is any element, what is the order of gag⁻¹?", n),
         num("order-in-direct-product", f"In a direct product, element a has order {n} and b has order {n+2}. What is the order of (a,b)?", lcm(n,n+2))),
    )


def inclusion_exclusion(i):
    a, b, c = 8+i, 12+i, 3+i
    return (
        (num("two-set-union", f"Sets A and B have sizes {a} and {b}, and their intersection has size {c}. Find |A∪B|.", a+b-c),
         num("only-one-named-set", f"Of {a} learners in A, {c} also belong to B. How many belong to A only?", a-c),
         num("intersection-from-union", f"Two sets have sizes {a} and {b}, and their union has size {a+b-c}. Find the size of their intersection.", c)),
        (num("neither-group", f"Among {a+b+4} respondents, {a} chose A, {b} chose B and {c} chose both. How many chose neither?", 4+c),
         num("exactly-one-membership", f"Sets A and B have sizes {a} and {b}; {c} elements are shared. How many elements are in exactly one set?", a+b-2*c),
         num("count-divisible-either", f"From 1 through {12*(i+2)}, count numbers divisible by 4 or 6.", 4*(i+2))),
        (num("three-set-union", f"Three sets have sizes {a}, {b}, and {a+1}. Their pairwise intersections have sizes {c}, 2, and 2, with triple intersection size 1. Find the union size.", 2*a+b-c-2),
         num("exactly-two-of-three", f"The three pairwise intersections have sizes {c}, {c+1}, and {c+3}. Exactly two elements lie in all three sets. How many elements lie in exactly two sets?", 3*c-2),
         num("surjection-two-forbidden-images", f"How many length-{i+4} strings over A,B,C contain both A and B at least once? C is optional.", 3**(i+4)-2*2**(i+4)+1)),
    )


def linear_homogeneous_recurrences(i):
    a, n = 2+i, 4+i
    return (
        (num("first-order-next-term", f"Given u_0=2 and u_n={a}u_(n-1), find u_1.", 2*a),
         num("second-order-first-step", f"Given u_0=1, u_1={a} and u_n=u_(n-1)+u_(n-2), find u_2.", a+1),
         num("constant-sequence-recurrence", f"Given u_0={n} and u_n=u_(n-1), find u_3.", n)),
        (num("iterate-first-order", f"Given u_0={n} and u_k={a}u_(k-1), find u_4.", n*a**4),
         num("root-product", f"For u_k={a+3}u_(k-1)-{3*a}u_(k-2), find the product of the characteristic roots, counted with multiplicity.", 3*a),
         num("missing-initial-condition", f"Given u_1={a} and u_2={3*a} in u_n=u_(n-1)+2u_(n-2), find u_0.", a)),
        (num("distinct-root-initial-values", f"Solve u_k={a+1}u_(k-1)-{a}u_(k-2) with u_0=2 and u_1={a+1}. Find u_{n}.", 1+a**n),
         num("repeated-root-initial-values", f"For u_k={2*a}u_(k-1)-{a*a}u_(k-2), u_0=1 and u_1={2*a}. Find u_{n}.", (1+n)*a**n),
         num("alternating-root-coefficient", f"Let u_k={a-1}u_(k-1)+{a}u_(k-2), u_0=3 and u_1={2*a-1}. In u_k=A{a}^k+B(-1)^k, find B.", 1)),
    )


def logical_equivalence(i):
    p,q = ((0,0),(0,1),(1,0))[i]
    return (
        (num("double-negation", f"If p={p} and q={q}, what is NOT(NOT p)? Use 1 or 0.", p),
         num("identity-law", f"If p={p} and q={q}, what is p AND true? Use 1 or 0.", p),
         num("excluded-middle", f"If p={p} and q={q}, evaluate p OR NOT p. Use 1 or 0.", 1)),
        (mcq("de-morgan-or", f"With p,q,r independent variables, which formula is equivalent to NOT(p OR q OR {'r' if i==0 else 'NOT r' if i==1 else 'false'})?",
             ["NOT p AND NOT q AND NOT r","NOT p AND NOT q AND r","NOT p AND NOT q"][i],
             ["p AND q AND r","NOT p OR NOT q","p OR q"], i),
         mcq("eliminate-implication", f"Treat p as '{['lamp is on','file exists','sensor fires'][i]}', and q as an independent proposition. Which formula is equivalent to p → q?",
             "NOT p OR q", ["p OR q", "p AND q", "p OR NOT q"], i),
         num("truth-count-of-biconditional", f"Among all assignments of {3+i} independent variables, how many satisfy p ↔ q for the first two variables?", 2**(2+i))),
        (num("test-equivalence-by-mismatch", f"Across {3+i} independent Boolean variables, how many rows differ between p → q and q → p? Ignore all other variables.", 2**(2+i)),
         mcq("factor-common-literal", f"Which is equivalent to (p AND {'q' if i!=1 else 'NOT q'}) OR (p AND {'r' if i!=2 else 'NOT r'})?",
             ["p AND (q OR r)","p AND (NOT q OR r)","p AND (q OR NOT r)"][i],
             ["(p AND q) AND r", "p OR q OR r", "NOT p AND q"], i),
         num("satisfiability-of-equivalence-chain", f"How many assignments to {3+i} variables satisfy (p ↔ q) AND (q ↔ r)? Extra variables are unconstrained.", 2**(1+i))),
    )


def modelling_with_recurrences(i):
    a = 2+i
    return (
        (mcq("linear-growth-next-period", f"A shelf starts with {a} books and gains 5 per day. Under B_(t+1)=B_t+5, how many books are there on day 1?", a+5, [a, 5*a, a+10], i),
         num("repeated-multiplication", f"A population starts at {a} cells and doubles each hour without losses. Find its size after 3 hours.", a*8),
         num("translate-net-change", f"A counter gains {a+3} and loses {a} each turn. In C_(t+1)=C_t+d, find d.", 3)),
        (num("affine-savings-recurrence", f"An account starts at {a}. Each period first doubles the balance, then deposits 1. Find the balance after two periods.", 4*a+3),
         num("count-tile-constructions", f"A board of length {4+i} is tiled with pieces of length 1 or 2. A length-1 piece has one colour and a length-2 piece has {a} colours. Count the tilings.", sum(comb(4+i-k,k)*a**k for k in range((4+i)//2+1))),
         num("infer-multiplier-and-offset", f"A process follows x_(t+1)=a*x_t+b. The first three values are {a}, {a+2}, {a+8}. Find a.", 3)),
        (num("binary-strings-forbidden-neighbours", f"How many binary strings of length {6+i} contain no consecutive 1s?", sum(comb(7+i-k,k) for k in range((7+i)//2+1))),
         num("count-restricted-step-walks", f"Starting from 0, count ordered sequences of steps of length 1 or 3 that reach exactly {7+i}.", sum(comb(7+i-2*k,k) for k in range((7+i)//3+1))),
         num("decaying-balance-update", f"A reservoir starts with {8*a} litres. Each hour it loses half its water and then receives {a} litres. How many litres are present after three hours?", F(11*a,4))),
    )


def modular_arithmetic_ops(i):
    n, a = ((7,3),(8,3),(11,4))[i]
    return (
        (num("reduce-positive-residue", f"Find the least nonnegative residue of {2*n+a} modulo {n}.", a),
         num("reduce-negative-residue", f"Find the least nonnegative residue of -{a} modulo {n}.", n-a),
         num("add-residue-classes", f"In arithmetic modulo {n}, find the least nonnegative representative of ({n-1})+{a}.", a-1)),
        (num("multiply-residue-classes", f"Find the least nonnegative residue of ({n+2})({n+a}) modulo {n}.", 2*a%n),
         num("invert-unit", f"Find the multiplicative inverse of {a} modulo {n}, as the least nonnegative residue.", pow(a,-1,n)),
         num("solve-unit-congruence", f"Find the least nonnegative x satisfying {a}x ≡ {n-1} modulo {n}.", (n-1)*pow(a,-1,n)%n)),
        (num("repeated-squaring", f"Compute {a}^{17+i} modulo {n}. Give the least nonnegative residue.", pow(a,17+i,n)),
         num("two-congruence-system", f"Find the smallest nonnegative x with x ≡ 1 (mod {n}) and x ≡ 2 (mod {n+1}).", n*n+1),
         num("count-nonunit-solutions", f"How many solutions x in 0 through {2*n-1} satisfy 2x ≡ {2*a} modulo {2*n}?", 2)),
    )


def permutations_combinations(i):
    n, r = 6+i, 2+i
    return (
        (num("choose-unordered-pair", f"From {n} different books, how many unordered pairs can be chosen?", comb(n,2)),
         num("arrange-three-distinct", f"Three of {n} distinct flags fill three labelled slots without repetition. How many arrangements are possible?", perm(n,3)),
         num("complementary-selection", f"How many ways are there to select all but one of {n} distinct objects?", n)),
        (num("choose-labelled-roles", f"A club of {n} members chooses a chair and a secretary and then {r} ordinary committee members. How many ways?", n*(n-1)*comb(n-2,r)),
         num("fix-one-position", f"Arrange {n} distinct cards in a row with a specified card first. How many arrangements?", factorial(n-1)),
         num("unordered-pairs-of-pairs", f"From {n} people, choose two disjoint unordered pairs with no order between the pairs. How many selections?", 3*comb(n,4))),
        (num("duplicate-letter-arrangements", f"How many distinct strings contain {r} copies of A, two copies of B, and two copies of C?", factorial(r+4)//(factorial(r)*4)),
         num("adjacency-complement", f"Arrange {n} distinct objects in a line with two specified objects never adjacent. How many arrangements?", factorial(n)-2*factorial(n-1)),
         num("committee-disjoint-teams", f"From {n} volunteers choose two teams of different sizes, one with 2 people and one with 3. No person belongs to both. How many choices?", comb(n,2)*comb(n-2,3))),
    )


def pigeonhole_principle(i):
    n, a = 5+i, 3+i
    return (
        (num("one-over-bin-count", f"How many objects are sufficient to force two into one of {n} boxes?", n+1),
         num("max-without-collision", f"With {n} labels and no label repeated, what is the largest possible number of labelled items?", n),
         num("two-people-same-category", f"There are {a} possible badges. What is the least number of people needed to guarantee two have the same badge?", a+1)),
        (num("force-threshold-in-box", f"What is the least number of objects needed to guarantee some one of {n} boxes holds at least {a}?", n*(a-1)+1),
         num("lower-bound-on-largest-bin", f"Distribute {n*a-1} objects among {n} bins. What largest bin size is guaranteed at minimum?", a),
         num("unequal-capacities", f"With bins of capacities {a}, {a+1}, and {a+2}, what minimum number of objects forces some capacity to be exceeded?", 3*a+4)),
        (num("residue-class-pair", f"What is the smallest size of a set of integers that guarantees two differ by a multiple of {n}?", n+1),
         num("grid-partition", f"An equilateral triangle is divided into {n*n} congruent smaller triangles. What minimum number of points guarantees two in the same small triangle? Assign boundary points to one cell.", n*n+1),
         num("pairing-by-complement", f"What is the fewest distinct integers chosen from 1 through {2*n} that force a pair summing to {2*n+1}?", n+1)),
    )


def probability_axioms(i):
    a, b = 2+i, 5+i
    return (
        (mcq("complement-probability", f"If an event has probability 0.{a}, what probability does its complement have?", F(10-a,10), [F(a,10), F(1,10), 1], i),
         num("probability-empty-event", f"A sample space has {b} outcomes. What is the probability of the empty event?", 0),
         num("uniform-single-outcome", f"Choose uniformly among {b} outcomes. Give the probability of a specified one as a decimal.", F(1,b))),
        (num("disjoint-union", f"Two disjoint events have probabilities 0.{a} and 0.1. Give the probability of their union as a decimal.", F(a+1,10)),
         num("intersecting-event-union", f"P(A)=0.{a}, P(B)=0.{b}, and P(A and B)=0.2. Give P(A or B) as a decimal.", F(a+b-2,10)),
         num("normalize-weighted-outcomes", f"Three outcomes have probability weights 1, 2, and {a}. Give the probability of the third as a decimal.", F(a,3+a))),
        (num("maximum-possible-intersection", f"Given P(A)=0.{a} and P(B)=0.{b}, give the maximum possible P(A and B) as a decimal.", F(a,10)),
         num("union-lower-bound-on-overlap", f"Given P(A)=0.{b} and P(B)=0.{b+1}, give the minimum possible P(A and B) as a decimal.", F(2*b+1-10,10)),
         num("mixture-event-probability", f"A fair coin selects box A or B. A has {a} winning tickets out of 10 and B has {b} out of 20. One uniform ticket is drawn. Give the win probability as a decimal.", F(2*a+b,40))),
    )


def semigroups_monoids(i):
    n = 5+i
    return (
        (mcq("classify-integer-addition", f"On residues modulo {n}, which property does addition have?", "Associative with identity 0", ["Associative with identity 1", "Non-associative", "Not closed"], i),
         num("multiplicative-monoid-identity", f"Under multiplication modulo {n}, what is the least nonnegative representative of the identity?", 1),
         num("concatenation-identity-length", f"In the monoid of finite strings over an alphabet of size {n}, what is the length of the identity string?", 0)),
        (num("left-projection-identity-count", f"On a set S of {n} elements define x*y=x. How many two-sided identities does this semigroup have?", 0),
         mcq("classify-truncated-addition", f"On {{0,…,{n}}} define x*y=min({n},x+y). What is the two-sided identity?", "0", [str(n),"1","None exists"], i),
         num("concatenation-length", f"In a string monoid, concatenate words of lengths {n}, {n-2}, and 1. Find the result length.", 2*n-1)),
        (num("idempotents-of-max-monoid", f"On {{0,…,{n}}} define x*y=max(x,y). How many elements satisfy x*x=x?", n+1),
         num("units-of-full-transformation-monoid", f"In the monoid of all functions from a labelled {n}-element set to itself under composition, how many elements are invertible?", factorial(n)),
         num("submonoid-generated-by-idempotent", f"In a monoid with {n} elements, e differs from the identity and e*e=e. How many elements are in the submonoid generated by e?", 2)),
    )


def set_operations(i):
    n = 3+i
    a, b = set(range(1,n+1)), set(range(n-1,2*n))
    return (
        (num("union-cardinality-from-lists", f"Find |A∪B| for A={sorted(a)} and B={sorted(b)}.", len(a|b)),
         num("intersection-cardinality-from-lists", f"Find |A∩B| for A={sorted(a)} and B={sorted(b)}.", len(a&b)),
         num("set-difference-cardinality", f"For A={sorted(a)} and B={sorted(b)}, how many elements belong to A minus B?", len(a-b))),
        (num("symmetric-difference", f"For A={sorted(a)} and B={sorted(b)}, find the size of A△B.", len(a^b)),
         num("complement-in-universe", f"The universal set is {{1,…,{2*n+1}}} and A={sorted(a)}. Find the size of the complement of A.", n+1),
         num("cartesian-product-size", f"Sets A and B contain {n} and {n+1} elements. How many ordered pairs are in A×B?", n*(n+1))),
        (num("complement-of-union-on-interval", f"Let U={{1,…,{2*n+1}}}, A be the even members of U, and B={{1,…,{n}}}. How many elements are in U minus (A∪B)?", sum(x%2==1 for x in range(n+1,2*n+2))),
         num("difference-of-powersets", f"Given B⊂A with |A|={n+2} and |B|={n}, how many subsets of A are not subsets of B?", 2**(n+2)-2**n),
         mcq("cartesian-diagonal-exclusion", f"Let A={{1,…,{n+1}}} and B={{2,…,{n+2}}}. How many ordered pairs in A×B have distinct coordinates?", (n+1)**2-n, [(n+1)**2, n*n, (n+1)**2-(n+1)], i)),
    )


def sum_product_rules(i):
    a, b = 3+i, 5+i
    return (
        (num("disjoint-menu-alternatives", f"A customer picks exactly one item: one of {a} soups or one of {b} salads. How many choices?", a+b),
         num("independent-menu-stages", f"Pick one of {a} soups and one of {b} salads. How many meals are possible?", a*b),
         num("three-independent-stages", f"Choose one of {a} entrances, one of {b} halls, and one of two exits independently. How many routes?", 2*a*b)),
        (num("one-forbidden-pair", f"Pair one of {a} starters with one of {b} mains. Exactly one pair is unavailable. How many pairs can be chosen?", a*b-1),
         num("different-branch-lengths", f"Choose either a plain badge (one of {a} colours) or a decorated badge (one of {b} colours and two shapes). How many choices?", a+2*b),
         num("dependent-choice-without-repeat", f"Choose two ordered speakers from {b} people, with no repeat. How many ways?", b*(b-1))),
        (num("cases-by-first-symbol", f"An identifier has 3 symbols from a {b}-symbol alphabet. If it starts with A, the last two must differ. Otherwise repetitions are unrestricted. How many identifiers?", b*(b-1)+(b-1)*b*b),
         num("complementary-exclusion-across-stages", f"Three independent positions each have {a} possible symbols including A. How many strings contain at least one A?", a**3-(a-1)**3),
         num("conditional-bundle-count", f"There are {a} standard kits with {b} attachment choices each, and 2 special kits compatible only with 3 attachments each. For every kit-attachment combination choose one of 4 colours. How many bundles?", 4*(a*b+6))),
    )
