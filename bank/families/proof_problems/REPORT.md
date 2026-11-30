# Proof problems report

30 numeric items; five each: records, runs, bins, ballot, derangements, ruin.

Answers use exact fractions and are checked against exhaustive enumeration or an exact absorbing Markov chain solve. Difficulty scores follow the rule in gen.py; raw counts: {8: 4, 9: 6, 10: 6, 11: 7, 12: 5, 13: 2}.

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

### g_proof_problems_0016

Consider sequences of 4 up steps and 4 down steps, starting at height zero. How many never go below zero? Explain the counting argument.

Answer: 14

There are C(8,4) unrestricted sequences. Reflect the initial segment through the first visit to height -1: this bijects bad sequences with sequences having 5 up steps and 3 down steps. Thus subtract C(8,5) from C(8,4), giving 14.

Rubric:
- Count unrestricted sequences: 2 marks
- Describe reflection at the first negative height: 3 marks
- Explain the bijection and count bad paths: 3 marks
- Subtract and evaluate: 2 marks

### g_proof_problems_0026

A player starts with 2 tokens and repeatedly wins or loses one token with equal probability. Play stops at 0 or 4 tokens. What is the probability of reaching 4 before 0? Justify it using first-step equations.

Answer: 1/2

Let p_i be the probability of reaching 4 first from i tokens. The boundary values are p_0=0 and p_4=1; conditioning on the next play gives p_i=(p_(i-1)+p_(i+1))/2. Hence successive differences are constant, so p_i=i/4 and p_2=1/2.

Rubric:
- Define the state probabilities and boundary values: 3 marks
- Write the first-step recurrence: 3 marks
- Solve the constant-difference recurrence: 2 marks
- Evaluate at the starting state: 2 marks

## Verification

`kb/.venv/Scripts/python.exe -m pytest -q bank/families/proof_problems bank/test_common.py -p no:cacheprovider`

`8 passed in 0.88s`

Commit: `bank: add proof problems (tech-1)`.
