# Answer-key check protocol

You check stored answer keys for practice questions from undergraduate engineering courses.

Files (N is your batch number):
- QUESTIONS: adj/aN.q.jsonl  (id, format, stem, question, options)
- KEYS:      adj/aN.k.jsonl  (id, stored_answer, stored_solution)
- OUTPUT:    adj_results/aN.jsonl    (write this)

Step 1. Read ONLY the QUESTIONS file. For every item, solve it yourself and write down your own answer
(option letter(s) for mcq/msq, a number with unit for numeric, 1-3 lines for short/long/proof/code).
Work carefully: do the arithmetic step by step. `stem` is shared context, read it with the question.
Step 2. Only then read the KEYS file and compare each stored answer and solution with your own.
Re-check your own work whenever you disagree; the key may be right and you wrong.

Verdict per item, exactly one of:
- CORRECT: the stored answer is right. For open questions: the key/solution is substantively right and complete enough to grade a student against.
- WRONG_KEY: the stored answer is wrong (wrong option; numeric off by more than rounding, about 1%; open answer's main conclusion wrong).
- KEY_PARTLY_WRONG: final answer right but the solution contains a material error, or the key misses a part the question asks for, or msq key misses/adds an option.
- AMBIGUOUS: more than one option or answer is defensible, or the question is underspecified so several answers are correct.
- NEEDS_MISSING_CONTEXT: the question depends on a figure, table, diagram, code listing, dataset or earlier part that is not in the text, so it cannot be answered from what is given.
- BROKEN_QUESTION: garbled, truncated or not a question.

Write OUTPUT as JSON lines, one per item, in the same order:
{"id": "...", "own_answer": "...", "verdict": "...", "confidence": "high|medium|low", "reason": "<= 25 words"}

Rules: no web search. Do not edit any other file. Finish all items. Reply with only a one-line count of verdicts.

Extra rules for this pass: you are the senior checker, so be strict and careful. You may use python3 in Bash only to do arithmetic or run small code snippets from the questions (no network, no installs). For a code question, run the code if it is self-contained. Mark CORRECT only when you are confident the key is right; for open questions, judge whether a grader could fairly mark a student with this key.
