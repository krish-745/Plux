# Context management: what the Professor sees on each call, and why

This describes what is built in `prototype/api/context.py` as of 2026-11-21. The design, with sources and the options
we rejected, is in [02-threads-asides-context.md](02-threads-asides-context.md) (decision PC-06). If this file and the
code disagree, the code is right.

## In one paragraph

Each model call is rebuilt from scratch to fit a token budget. It is not a sliding window of the last N messages.
A call holds:
- recent turns, word for word;
- a rolling summary of older turns, under fixed headings;
- the student's goal, limits, plan and page, read fresh from the database on every turn.

When a call would go over budget, sections shrink in a fixed order. The rules, the student card, the plan, the page
and the message never shrink.

## What one call contains

The order runs from what changes least to what changes every turn, so the start of the prompt stays byte-identical
and providers can cache it.

| Section | Contents | Cap (estimated tokens) | Can it be cut? |
| --- | --- | --- | --- |
| S0 | Fixed rules, the same for every student | 1,200 (about 350 used) | Never |
| S1 | Tone (warm or brief) | 250 | Never |
| S2 | Student card: programme, goal, limits | 350 | Never |
| S3 | Memory index and "last time" session notes. Frozen when the thread opens, refreshed at compaction | 600 + 200 | Late |
| S4 | Summary of earlier messages | 450 | Late |
| gap | One-line digests of turns that have left the recent window but aren't summarised yet | 200 | Yes |
| H | Recent turns, word for word | `CHAT_RECENT_TOKENS` = 3,000, at least `CHAT_RECENT_MIN_TURNS` = 4 | Down to a floor |
| V | This turn: plan, page, facts or note passages, up to 3 memory bodies, the message, the instruction | plan 500, page 150, passages or facts `CHAT_PASSAGE_TOKENS` = 2,000, memory 400, message 400 | The plan, page and message never |

## How big the budget is

- **Budget** = min(`CHAT_CONTEXT_TARGET`, model window − (reply cap + 512)), and never below 1,536. The default
  target is 9,000 tokens.
- **Model window:** read from LiteLLM's local model map (`window_of`). GPT-5.6 Terra is listed at 922,000 tokens, so
  the 9,000 target applies at every effort level.
- **Token counts** are estimated as characters ÷ 4. That is multiplied by a ratio measured for each model from real
  usage, and then by a 1.15 safety margin. No tokenizer is downloaded, because downloading one would be an outbound
  call that the problem statement forbids.

**What real calls use** (read from `p1_turns.reply.context`):

| Call | Total | Where the tokens go |
| --- | --- | --- |
| A main turn, early in a thread | about 2,950 | rules 366, card 69, memory 43 + 55, 9 recent turns 331, live part about 2,000 |
| A side question on a practice page | about 2,900 | mostly 5 note passages, about 2,300 |
| A main turn after the first summary | about 1,860 | summary 436, gap digests 153, 4 recent turns 502 |

**At the start of a session** there are no earlier turns. A call carries about 550 to 600 fixed tokens (rules, tone,
card, memory index, last-session notes) plus the live part. So the first turn usually costs 1,000 to 3,000 tokens.

## Threads and side questions

- **One thread per surface.** The Professor dock has one thread that follows the student across pages (the page is
  sent as live context). Each practice board has its own thread, so a lesson's history doesn't mix with the dock.
- **S3 is frozen when a thread opens.** It holds the memory index and the notes from the last session. It changes
  only at compaction, so the cached prefix stays valid.
- **Side questions** (`/btw`, the aside button, or any dock message while a practice question is open) read the
  thread's S0 to H. They add their own passages and the last 5 side questions. They are stored as `aside` turns,
  which the main line and the summary never read.

## Compaction: the rolling summary

1. The recent window keeps as many of the newest turns as fit in 3,000 tokens, never fewer than 4.
2. A turn that leaves the window first appears as a one-line digest in the gap section, so no turn is invisible.
3. Once `CHAT_FOLD_TOKENS` (1,500) of such turns are waiting, a background job runs after the reply. It folds them
   into the thread summary. The student never waits for this.
4. The summary is updated from the previous one, not rewritten. It has six fixed headings and a 250-word cap:
   - goal and limits;
   - decisions;
   - taught and checked;
   - open items;
   - how the student works;
   - next.

   The same call can propose up to 2 memories.
5. If the model fails, a code summary stands in and is replaced at the next compaction.
6. Raw turns are never deleted. The `summary_upto` pointer marks how far the summary reaches. Updates use
   compare-and-set, so a second run does nothing.
7. When a session closes, everything left is folded into a session note. That note becomes "Last time" in the
   next session.
8. `/compact [focus]` runs a fold right away.

## When a call is over budget

Seven levels, applied in order until the call fits:

1. Passages or facts shrink, to a floor of 600 tokens.
2. Session notes go.
3. Memory bodies go.
4. Recent turns drop to 4 and the gap digests go. As a last step, 2 turns are kept, cut to 400 characters each.
5. The lowest-scored memory-index lines go.
6. The summary shrinks to 250 tokens.
7. Everything that may be cut goes.

If the provider still answers "context too long", the call is retried once, starting one level stricter.

## Why this approach

- **Nothing important lives only in chat.** The goal, limits, plan and recent results are read from records on
  every turn, so no summary can lose or distort them. This meets PROF-06 by construction. When they disagree with a
  memory or the summary, the rules tell the model that the card and the plan are right.
- **A plain sliding window forgets the wrong things.** The facts a tutor most needs ("placement prep", "30 minutes
  a day", "I declined that change") were said early and would scroll off first.
- **Fixed summary headings** stop each pass from quietly dropping a whole category. A summary rewritten in free text
  every time loses detail.
- **Folding after the reply** keeps the extra model call off the student's wait.
- **The gap digests** fix a bug in the earlier prototype. It folded only at 6,000 tokens, which left up to 3,000
  tokens of turns in neither the window nor the summary.
- **Stable first, live last** lets providers reuse the cached prompt start. The saving is modest: the stable part is
  about 1,500 to 2,500 tokens.
- **A small budget, even with a large window:**
  - cost and the time to the first word grow with input size;
  - accuracy drops as context grows, even well inside the window;
  - the problem statement asks us to justify how much context each call gets, and a cap per section is that answer.
- **Cutting by section, not oldest first.** `litellm.trim_messages` drops the oldest messages first, so it would
  cut the summary before the passages.

## How it is checked

- `prototype/api/tests/test_context_budget.py` drives `build()` directly. It checks the budget, the cut order, the
  sections that must never shrink, and byte-identical output for identical inputs.
- `evals/compaction/`: an 80-turn scripted session for each of 3 personas, then 8 probe questions checked by code
  against records. The bars:
  - 8 of 8 on goal, limits, plan and evidence;
  - at least 6 of 8 on chat-only details;
  - turn 80 costs at most 1.2 times turn 10.

## Settings

| Variable | Default | What it does |
| --- | --- | --- |
| `CHAT_CONTEXT_TARGET` | 9000 | Token budget for one conversation call |
| `CHAT_RECENT_TOKENS` | 3000 | Recent turns kept word for word |
| `CHAT_RECENT_MIN_TURNS` | 4 | Never fewer recent turns than this |
| `CHAT_PASSAGE_TOKENS` | 2000 | Note passages or facts in V |
| `CHAT_FOLD_TOKENS` | 1500 | Unsummarised tokens outside the window that trigger a fold |
| `LLM_CONTEXT_WINDOW` | from LiteLLM, else 8192 | Override for the model's window |
