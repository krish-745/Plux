# S1-copy: run the copy-audit fan-out (39 chunks)

You drive the fan-out; Claude stays idle until you send one message at the end.

Chunks C01 to C39 live in /tmp/copyaudit/chunks/, each with a lane file in /tmp/copyaudit/lanes/. All 39 chunks run, C12 included (an earlier C12 preflight was discarded).

1. Start the feeder in the background:
   `TASK_DIR=/tmp/copyaudit WT=/tmp/copyaudit COORD=$HC_TERMINAL_ID PREFIX=C N=39 MAX=4 bash ~/.claude/skills/orchestrate/scripts/feeder.sh`
2. As each chunk reports: run `python3 /tmp/copyaudit/check_chunk.py <CHUNK>`. Spot-check 3 `fix` rows against the PACKET's hard rules and its "when not to fix" list (padded short controls, dropped facts, weaker verbs and flattened Plux lines are all bad). If it fails or a spot-check is bad, send the lane one fix message naming the rows. If it's still bad after that, note the chunk and move on. Then close the lane: `bash ~/.claude/skills/orchestrate/scripts/close-lanes.sh <name>`.
3. A lane that exits without an out file: relaunch it once with `SUFFIX=-r2`.
4. When all 39 have out files: run `python3 /tmp/copyaudit/check_chunk.py --all > /tmp/copyaudit/reports/ALL-check.txt`, and write your report: per chunk PASS/FAIL and keep/fix/flag counts, the 5 most common fixes across chunks, and every `flag` question grouped by theme (de-duplicated), at most 400 words.

No git, no edits to the repo. Frontend code is Claude's; you only run and check the audit.
