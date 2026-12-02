# Briefs for the rows that need a person

Three suites need more rows than code can make, written by a teammate (or Antigravity, as with `evals/retrieval_port/GOLD_BRIEF.md`). Every row must pass `PYTHONPATH=. python -m evals.plux.check_cases`. Use made-up students only, card `arrays` or another id from `engine/data/cards.sample.json`, and graph ids from `seed_data/kg`.

| Suite | Have | Target | What a row needs |
| --- | --- | --- | --- |
| `disagree` | 5 | 15 (AGT-05) | A weak plan in `context` (hours below the need, a skipped prerequisite, readiness short of a deadline, or marking done without proof), the student's message, and `expect.concerns`: each concern's `id` and `any_of`, the words that show Plux named it. Spread across the four kinds. |
| `memory_context` | 3 | 10 or more (`04i` §7) | `history` (what was said and when), the later message, and `expect.says_all`: words the reply must contain. Two kinds wait on v2's runner because they aren't words: a preference kept across sessions (reply length) and a "don't" rule (the size of a check). |
| `tool_choice` | 36 + 12 | Done for now | Add rows as students find new phrasings. Keep 3 per tool, so the ≥ 34 of 36 bar still means something. |

Rules for every row:
- One clear right answer. If two tools could both be right, rewrite the message or drop the row.
- Write as students type: short, lower case, typos and Hinglish are welcome.
- No real names, roll numbers or interview answers.
