---
id: I-602
type: insight
owner: tech-lead
stream: 6
feeds: [2, 6]
links: [T010, D009, E4, E6]
updated: 2026-12-02
status: done (synthetic chats of about 5K tokens; E4's real window is about 35K)
---
# I-602: P1, context per call. Keep E4: recent turns word for word plus the running summary. A memory card alone loses changed facts

**Question.** What should each model call see from a long chat, so it uses the student's facts correctly and never
an outdated one, at the fewest tokens (D009 EXP P1)?

**Strategies.**
- `full`: every turn, word for word. This is the baseline.
- `summary`: as built (E4), scaled down. The real `chat_summarize` call folds everything but the last 6 turns, and the
  last 6 turns go in word for word.
- `card`: a student card (the memory index the app's own "worth remembering" step built from the chat, through the
  save gate) plus the last 4 turns, with no look-up tool.

**Setup.**
- Runner `evals/t010/p1_context.py`, seed 1010.
- 12 chats of 34 turns (about 2K tokens of history each). Each chat has 4 student facts planted in its first two
  thirds, and 2 of the 4 are changed later ("my test got moved to day 28"). No fact sits in the last 6 turns.
- 48 probes, one per fact, each asking for the newest value.
- Turn model `gpt-5.6-terra` at low effort, response cache off.
- 2 Dec. Spend $0.83.
- The first run's scorer marked "mornings", "Sundays" and "day 28." as wrong. That run was dropped, and these numbers
  are from the re-run with the fixed matcher.

**Results.**

| Strategy | Correct (48) | Correct on changed facts (25) | Stale answers | Input tokens (median) | Extra calls per chat |
| --- | --- | --- | --- | --- | --- |
| full | 1.00 | 1.00 | 0 | 2,120 | 0 |
| **summary (E4)** | **0.94** | **1.00** | **0** | **851** | 1 summary |
| card | 0.50 | 0.36 | 8 | 382 | about 3 extractions |

**Reading it.**
- The summary keeps every change: 25 of 25, with no stale answers, at 40% of the tokens.
- Its 3 misses are unchanged facts that the summary dropped ("Sundays are off" twice, and the weekday phone once). The
  model then said "I don't know", which is the safe failure.
- The card fails mostly on changes. When "test moved to day 28" is saved under a different name from "test on day
  21", the gate makes it a *proposed* row: a "Replace?" question on the You page. Until the student answers, the card
  still shows day 21, so the model answers with the old date (8 stale answers).
- The card also misses facts the turn trigger skipped. These chats put a fact and a question in one message, which
  doesn't count as a statement.

**Cost.**
- `summary` adds one fold call per chat: $0.50 here against `full`'s $0.23, because the fold call is long.
- `summary` uses 40% of `full`'s input tokens per turn. At E4's real scale (35K recent, 10K folds) the saving per turn
  is what pays for the fold.

**3 worst cases.**
1. card: "When is my internship test?" got "day 21", one turn after the student said it moved to 28. The change was
   waiting as a proposed row.
2. summary: "Which day can't I study?" got "I don't know". The fold kept the schedule change and dropped "Sundays are
   off".
3. card: "What role am I aiming for?" got "data science", after the student said they had switched to product
   management.

**Recommendation (confidence: medium-high on direction, low on exact numbers).**
- Keep E4: recent turns word for word, the running summary, and facts read fresh each call. Don't move to a card-only
  context.
- **One finding that crosses into memory (not built, for the tech lead):** a student's own update of a dated or
  numbered fact, stated in chat, waits as a proposed row. In a later session the card shows the old value. Two cheap
  options:
  1. The Professor asks "Replace day 21 with day 28?" in the chat itself.
  2. A stated update whose type and key words match one live row supersedes it at once, and only an inferred one
     waits.
- The summary prompt could list "standing limits (days off, devices)" as a heading, so plain constraints survive a
  fold as well as changes do.

**What changes in D009.** EXP P1 is settled as E4, as built (DECISIONS §6, 2 Dec). The stale-card finding goes to the
memory backlog (PLAN 2d).
