# Copy audit: to do

Audit of every student-facing string in `/mvp` and the pinned riffs, against the `copy-voice` skill (the Duolingo-benchmarked bar). Started 5 Dec 2026 and stopped partway through.

## Done

- Extracted 8,001 strings from 333 live files and split them into 39 chunks (`tools/extract.cjs`, `tools/shard.py`).
- Codex lanes audited chunks C01 to C10 (`out/`). Every chunk passes `tools/check_chunk.py`: copy-lint clean, `${}` and slots kept, no new numbers.
- Reviewed C01 to C08 by hand and applied 32 fixes (`tools/accept.txt`, `tools/edits-batch1.json`) to the main checkout and the Arena worktree. Updated one test (`agent.render.test.tsx`). The typecheck and 410 tests pass.

## To do

1. **Review C09 and C10** (`python3 tools/dump.py C10`; C09 has no fixes) and apply the good ones.
2. **Audit C11 to C39.** Regenerate the chunks (`node tools/extract.cjs app/mvp/page.tsx app/riffs/*/*/page.tsx`, then `tools/shard.py`). Line numbers drift, so rerun all of it and skip the chunks already in `out/`. Lane briefs: `tools/PACKET.md` and `tools/lanes/`.
3. **Answer the flags** (product lead). Several Plux lines hard-code counts that should come from slots ("All four done", "Two exams… 9 free hours", "tomorrow at 9", "Question 4"). Other questions:
   - "What I keep" breaks the no-"I"-in-labels rule. Keep it as the section name?
   - "Points open it": do points unlock a chapter?
   - MapScreen has two headings that read unfinished: "By the time you have" and "Today, by the time you have".
   - Is "yours didn't check out" about Plux's draft or the student's?
4. **Fix the lint, not just the copy.** `scripts/copy-lint.py` bans "I" and "me" in every button. Buttons that are the student's reply ("Just show me", "I'm ready", "Walk me through") need a `student` moment that allows them. Without it, the lanes kept flattening them into "Show answer" or "Start call", and I rejected those rows.
5. **Blind score** a before/after sample with `fresh-eyes`, as the skill's Score section describes. That isn't done yet.
6. **Commit.** Not committed yet, because the touched files also hold other sessions' uncommitted work. Stage the copy hunks by hand.

## Rejected patterns (don't reapply)

The lanes made these mistakes, and I rejected the rows:

- Padding short controls ("Send" became "Send reply").
- Spelling out numbers to get past the lint ("At 3" became "At three").
- Flattening Plux's questions ("What should I call you?" became "Your name?").
- Corporate wording ("Awaiting your yes").
- Dropping facts ("Open the Data Structures skills" became "View course skills").
