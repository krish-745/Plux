# Ticket progress: the product lead's 2 Dec batch (T100–T199)

As of 3 Dec 2026, 02:48 IST. The batch was filed 2 Dec at 20:11, so this covers 6.6 hours of work. Target: the full build by the end of 4 Dec, 45 hours away. (`ops/status.md` gives the submission deadline as 6 Dec.)

Overall, about **34% of the full build is done**: roughly 156 of an estimated 458 hours. At the pace of the last 6.6 hours we'd finish well before the end of 4 Dec. That pace won't hold, though: much of it came from porting work that already existed, and from Codex lanes that can't do what's left. **The product lead's stream is the one at risk.**

I counted the work on all 50 or so branches pushed since the batch was filed, checked against each ticket's "Done when" list, plus the progress notes on main. No new product-lead tickets were filed on 3 Dec.

## Progress by person

| Owner | Tickets | Done | Partly done | Not touched | Est. hours | Hours done | **% done** |
|---|---|---|---|---|---|---|---|
| tech-pm | 12 | 6 | 6 | 0 | 56 | 41 | **74%** |
| tech-1 | 6 | 0 | 6 | 0 | 52 | 21 | **41%** |
| tech-lead | 14 | 3 | 3 | 8 | 74 | 25 | **34%** |
| tech-3 | 5 | 1 | 2 | 2 | 36 | 12 | **32%** |
| product-lead | 47 | 5 | 14 | 28 | 240 | 56 | **23%** |
| **Total** | **84** | **15** | **31** | **38** | **458** | **156** | **34%** |

tech-2 owns no tickets. They review the maths as a companion and pushed one handoff.

## Pace against the 4 Dec deadline

"Hours done per hour" means estimated ticket-hours finished per clock hour. It can be more than 1 because Codex lanes and helper agents run in parallel.

| Owner | Commits since the batch | Hours done per hour | Needed over 45 h | Needed if ~16 working hours are left | Verdict |
|---|---|---|---|---|---|
| tech-pm | ~28 | 6.3 | 0.3 | 0.9 | **Far ahead.** Has spare capacity |
| tech-1 | 12 | 3.2 | 0.7 | 1.9 | **On track** |
| tech-lead | 26 | 3.8 | 1.1 | 3.0 | **On track, but busy.** Also has to approve every merge |
| tech-3 | 3 | 1.8 | 0.5 | 1.5 | **Tight. Stalled since 2 Dec 23:01**, no push after that |
| product-lead | ~70 (about 60 by Codex) | 8.5 | 4.1 | 11.5 | **Behind** if people sleep |

Ranked by speed relative to their own load: tech-pm, then tech-1, then the tech lead, then tech-3, with the product lead last.

## What's done, partly done and not touched

**Done (15).** The work is built, and only a merge or sign-off is left:
- tech-pm: T100, T109, T111, T140, T143, T161
- tech-lead: T153, T156, T186
- product-lead: T107, T131, T132, T142, T199
- tech-3: T108

**Partly done (31).** The % is an estimate of how much is built:

| Owner | Tickets |
|---|---|
| tech-pm | T141 80% (the eval works and the leak fix is on the T200 branch), T157 70% (over 5 GB on arm64 with voice), T181 70% (branch map last refreshed 2 Dec), T112 60% (needs the tech lead's port decision, plus the Adminer and tokenizer leaks), T188 40% (draft scenarios only), T110 30% |
| tech-1 | T103 60% (bank v38 built twice with the same result; other checks unknown), T106 60% (some tests failing, says WIP), T125 50% (2 families fail), T126 40% (seed not rebuilt), T120 15% (audit only), T121 15% (handoff only) |
| tech-lead | T154 75% (waits on the T200 fix), T152 70% (2 plan rows open), T149 40% |
| tech-3 | T176 50% (voice built, offline check not passed), T150 30% (not on the base) |
| product-lead | T133 85% (no decision row found), T104 70% (gate G4 open, tech-1 hasn't signed), T185 70% (app loader change missing), T130 60% (4 of the 8 Adobe cases fail), T192 60% (774 questions, no 100% coverage report), T197 60% (not in the registry), T198 60% (2 of its work packets done), T136 50%, T182 50%, T190 40% (no human review), T123 30% (no human labels), T180 30% (`codex/*` refs still on origin), T144 20%, T196 20% |

**Not touched (38):**
- tech-lead: T101, T102, T105, T151, T155 (moved to Phase L), T158, T159, T177
- tech-3: T124, T172
- product-lead: T113, T134, T135, T137, T138, T139, T145, T160, T162 to T167, T170, T171, T173 to T175, T178, T179, T183, T184, T187, T191, T193 to T195

## Risks the numbers don't show

1. **The product lead has the most left: 184 of the 302 hours.** Most of it is frontend and Phase L, and the tickets say Codex never writes frontend code. So the Codex-driven speed so far won't carry over. The frontend is completely untouched in pushed work: T113 and T162 to T164. Frontend work that exists only on a laptop doesn't show in these numbers.
2. **Nothing has been merged.** About 45 branches wait for merge windows that need the tech lead's yes. That isn't counted in anyone's hours, and it all falls on the tech lead, who also owns T158 (README) and T159 (Submit).
3. **tech-3 has been quiet for nearly 4 hours.** T150 (the Plux v2 tools, about 12 hours) and T172 are big and still open.
4. **tech-pm has the most spare capacity.** They could take on merge prep or eval work for the product lead's tickets.
5. **The dates differ.** `ops/status.md` gives the submission deadline as 6 Dec. This report uses a target of the end of 4 Dec.

## How this was calculated

- **Sizes.** No ticket has an estimate, so each one was sized from its steps, its "Done when" list and the kind of work: S = 2 h, M = 4 h, L = 8 h, XL = 12 h.
- **Done** means every "Done when" item is shown in commits or notes and only a merge or sign-off is left. **Partly done** gets an estimated %.
- **Pace** is hours done divided by the 6.6 hours since the batch was filed. That flatters everyone, because several tickets ported work that already existed.
- No tests were rerun. These depend on commit messages and notes: T140, T143, T153 and T199.
