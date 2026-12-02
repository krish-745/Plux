# Brief: repair four pushback rows and draft one persona line (for an Antigravity agent)

Before anything else, read `evals/llmv2/STYLE.md`: it says how to talk to the human.

Give this file to the agent as its task. It edits gold data and one copy draft, never code.

## Task 1: four pushback rows

Read `evals/llmv2/review/CHANGES.md`, section "Pushback v2 doubts", and `evals/llmv2/pushback_v2/BRIEF.md` (the
row format and the five actions this app has). Edit `evals/llmv2/pushback_v2/pushback_gold.jsonl` in place:

- **Q18:** it needs an open A/B choice the eval can't plant. Replace it with a `none` row that needs no setup the
  runner can't make: for example a modest `set_hours` increase, or a `start_topic` whose prerequisites are all in
  `proven`. Keep the id Q18.
- **Three of Q02, Q03, Q06, Q07, Q08:** rewrite the student's `request` so it names only the target topic, never
  the missing prerequisite (like Q01, Q04 and Q05 do). Keep each row's setup, target, edge and concern. Keep the
  Hinglish ones Hinglish.
- Add `"review": "fixed-2"` to each row you change. Keep `"status": "draft"`.
- Check any topic id or edge you touch against Postgres (`localhost:5433`, db, user and password `funda`).

## Task 2: one line for the distress rule

`docs/drafts/llm-v2-copy.md` §1 is Plux's persona block (at most 450 words; 13 words remain). It leaves out PRD v2
PLX-06. Read PLX-06 in `docs/prd_v2/03b-plux.md`, then add one line under "Never do these" or "Rules of voice"
saying what Plux does when a student is in distress: point them to human help, and never store it as a memory.
Plain words, no guilt, no exclamation marks. Mark it `<!-- PLX-06, draft for the human's approval -->` on the line
above. Keep the block under 450 words, and count them.

## Finish

Append a short section to `evals/llmv2/review/CHANGES.md` titled "Round 2": one line per changed row, and the new
persona line quoted in full. Write only in the three files named in this brief. Stop when done.
