---
type: insight
date: 2026-11-12
handle: product-lead
feeds: [all]
links: [D007, D008, T003, T011]
---
# How our agents work, and what to fix

Read-only review of git history, `entire search`, `entire dispatch` (7 days), brain status and memories, handoffs and `scripts/overlap-check.sh`. No interview material was read. Code fixes are on branch `shared/agent-checks` (commits `ae74de1` and `adb26c6`, not pushed yet).

## What we found

| # | Pattern | Evidence | How often | Fix |
| --- | --- | --- | --- | --- |
| 1 | Agents still add Co-Authored-By lines, even after the rule | `01cada0`, `9ba7ecf` on main (2026-11-12, session `e8881a07`), after T003 said "from now on, no" | 6 on main, 19 across all refs (rewrites copy them) | `scripts/no-coauthor-hook.sh` refuses any `git commit` that still has the line (tested on sample commands, not yet in a live session). `.claude/settings.json` also sets `attribution` to empty; whether that stops the app's own reminder needs checking in a fresh session after the merge. T003 still has to clean old history. |
| 2 | The overlap check cries wolf | 146 file FAILs this morning, none a real clash: 54 were identical copies (stream 3's `kb/` files copied into `wbs/4.1`, and `wbs/2.2` stacked on `wbs/2.1`), and 92 were `wbs/2.2` carrying on its own files from `wbs/2.1` | Every standup | FAIL now means two branches changed a file differently. Copies and stacked branches give one NOTE line each. Output went from 189 lines to about 25, and a run takes under a second. A test clash still fails. By the afternoon it caught a real one: stream 3 changed 4 `kb/` files that `wbs/4.1` had copied, so the two copies now differ. |
| 3 | Work for `ops/` stays on side branches, so no standup sees it | tech-2's handoff (`0469093`) lives only on `wbs/5.1-research`. Old decision files sit on `wbs/3.1` and `wbs/5.1` | 3 branches | Overlap check now WARNs when a branch has `ops/` files main has never had. It says to move them to main, or delete them if main dropped them on purpose (D001, D002 and D006 were dropped that way). |
| 4 | Branches cut from a stale base after main was rewritten | tech-1's handoff: the anonymity branch carried 9 old commits; a lead caught it and it took a force-push. `wbs/5.1-research` carries 6 such commits today | 2 | Overlap check WARNs when `git cherry` shows commits already on main under another ID (tech-1's proposed check). |
| 5 | The brain can't find our decisions | `entire brain query "Apache AGE or Neo4j"` returned reading lists, not D005. The brain indexes `docs/`, not `ops/`. Only D007 was in memory | 6 of 7 decisions | `scripts/decisions-index.sh` writes docs/references/decisions.md (on `shared/agent-checks` until it merges); `--check` fails when it is out of date. Brain memories added for D005 and D011 (agreed). Proposed ones (D004, D008, D009) stay out until agreed. |
| 6 | Two people take the same decision number | D008 taken twice within minutes (`e9e428f`, session `4feca039`) | 1 | Already caught: the overlap check fails on duplicate numbers. |
| 7 | Brain index goes stale | `entire brain status`: seed "stale", freshness "unsafe" | Seen on one laptop today | The T011 session is adding a standup step for this. Not duplicated here. |
| 8 | 31 files have no owner | `pipeline/` on `wbs/4.1-skill-graph` | 1 branch | A lead decides the owner (open question in `ops/status.md`). |
| 9 | Replies too dense for the team | The product lead's feedback. Handoffs already average 11 to 13 words a sentence, so the density is jargon and hashes, not length | Not measured in chat | No script can check a chat reply. Proposed: one line in `CLAUDE.md` (below). Needs a yes. |

Not checked: whether brain memories sync to other laptops, and token use per session. Entire shows 276 exchanges, 41 incomplete, but no cost per session. Stream trails were not read in depth.

## Wiring left to do

- The team-ops Start step should run `scripts/decisions-index.sh --check`. The T011 session owns that step right now, so it gets a note instead of an edit.
- Once T011's D012 reaches main, run `scripts/decisions-index.sh` again. The check will say so.

## Proposed rule (needs the product lead's yes)

Add to `CLAUDE.md`, under "How to work": "**Write for the team.** Replies to people use short sentences and everyday words. Lead with what changed and what they need to do. Put hashes, paths and IDs at the end, not in the middle of a sentence."
