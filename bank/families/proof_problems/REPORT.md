# Proof problems report

30 numeric items: two per template: records, bins, ballot, derangements, ruin, toss, coupon, chain, catalan, caps, stopping, game2, game3, bargain, symmetry.

Keys use exact fractions and are checked against exhaustive enumeration, exact first-step equations, or game payoff intersections. Difficulty follows gen.py; raw counts: {9: 10, 10: 10, 11: 5, 12: 5}.

check_spread is not required for this proof-problem family; it is not claimed to pass.

## Samples

### g_proof_problems_0001

A uniformly random ordering of 4 distinct numbers is revealed from left to right. A record is a number larger than every earlier number (the first is a record). Find the expected number of records and justify your method.

Answer: 25/12

Let I_i indicate that position i is a record. Among the first i distinct numbers, each position is equally likely to hold the maximum, so E[I_i]=1/i. Linearity, without any independence assumption, gives E[sum I_i]=sum_(i=1)^4 1/i = 25/12.

Rubric:

- Introduce an indicator for each position: 2 marks
- Use symmetry to find its probability: 3 marks
- Apply linearity without assuming independence: 3 marks
- Evaluate the sum: 2 marks

### g_proof_problems_0011

A fair coin is tossed until the consecutive pattern HTH first appears. Find the expected number of tosses, starting with no partial match, and show the first-step equations.

Answer: 10

Let E0, E1, E2 be the remaining expectations when the longest matched prefix has length 0, 1, 2. Conditioning on the next toss gives E0=1+(E1+E0)/2, E1=1+(E1+E2)/2, E2=1+E0/2; completing the pattern contributes zero remaining tosses. Solving these equations gives E0=10.

Rubric:

- Set up the relevant states or counting cases: 3 marks
- Justify the recurrence or strategic comparison: 3 marks
- Solve the equations or count the cases: 2 marks
- Evaluate the requested answer: 2 marks

### g_proof_problems_0025

In a zero-sum game, the row player maximizes and the column player minimizes the row payoff. The payoff matrix is [[2, 0, 1], [0, 2, 1]]. Find the value and give optimal mixed strategies for both players; enter the value as the numeric answer.

Answer: 1

If the row player uses the first row with probability p, each column gives an affine expected payoff. Equalizing the first two gives p=1/2 and payoff 1; checking every column shows this guarantees 1. The column mixture (1/2, 1/2, 0) gives each row payoff 1, so it caps the row player at 1. The matching lower and upper bounds prove the value and optimality.

Rubric:

- Write expected payoff against each column: 3 marks
- Find and check a guaranteeing row mixture: 3 marks
- Give a matching column mixture and upper bound: 3 marks
- State the value: 1 marks

## Verification

`kb/.venv/Scripts/python.exe -m pytest -q bank/families/proof_problems bank/test_common.py -p no:cacheprovider`: 9 passed in 0.10s.

`kb/.venv/Scripts/python.exe -m pytest -q bank -p no:cacheprovider`: 1 failed, 71 passed in 1.60s. `bank/mocks/test_mocks.py::test_gate_mocks` raises `FileNotFoundError` for `work/gate/ratings.jsonl`, which is missing from this worktree. This input is outside the permitted task paths.

Commit: `bank: broaden proof problems (tech-1)`.
