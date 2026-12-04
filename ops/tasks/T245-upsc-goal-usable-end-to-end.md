---
id: T245
type: task
owner: tech-3
status: doing
stream: 3
approver: tech-lead
links: [T238, T214, T179, T193, T194, T196, SCO-16, 03g]
feeds: [4, 5, 6]
assigned_by: tech-3 (self; the tech lead confirms the owner change)
updated: 2026-12-04
---
# T245: Make the UPSC goal usable end to end (tech-3)

**Why:** UPSC is a PS Appendix A persona, and 13 of our 136 profiles pick civil services. The material exists: 582 sources in `kg/upsc/ext`, and a 4-card pack with CSAT and interview notes. But nothing loads it. There's no `goal_upsc`, no GS learning content beyond 3 topics, no prelims mock, no optional-subject chooser and no exam dates. tech-3 takes all of it, so T238 doesn't wait on stream 4.

**Owner note:** `kg/` and `bank/` paths belong to stream 4. tech-3 builds here, and tech-1 reviews the graph wiring. The tech lead confirms the owner change at the next window.

**Branch:** `wbs/3.11-upsc-goal`, cut from `origin/wbs/6.4-unified-backend`. It merges into the unified backend at a 17:00 or 22:00 window, with the tech lead's yes.

**Who does the work:** Claude does the design and the code. Codex lanes do the bulk writing and tagging. Antigravity is the second model family that checks facts and solves every item blind. No lane pushes; tech-3 reviews and commits.

**The six rows, each with its own Done when:**

| # | Row | Done when |
| --- | --- | --- |
| A | Skill IDs and a `goal_upsc` entry, so the loader and retrieval read UPSC | `goal_upsc` is in `kg_goals`. Every staged source covers a real skill. Every sub-area G1 to G13 has 1 or more resources (G6, science and technology, gets its first ones). `kg/tests/test_v2_quant_upsc.py` passes. |
| B | Learning content for the rest of GS prelims: history, geography, economy, S&T, current affairs | About 25 notes in our own words, CC BY 4.0, citing open sources only. NCERT and NIOS appear as links only. A second model family has fact-checked each one. |
| C | A prelims mock: 100 GS paper I items and 80 CSAT items in the official format | `bank/mocks/blueprints/goal_upsc.json` builds 3 forms: GS 100 × 2 marks with −1/3 per wrong answer, and CSAT 80 × 2.5 marks with −0.83, qualifying at 33%. Every released item is keyed, and two blind solvers agree on it (DQ-09). Nothing is copied from UPSC papers. |
| D | An optional-subject chooser mapped to our HSS electives | A table of optional subjects mapped to HSS elective aliases, with links to the annual reports, `as_of`, and status "verify" until a person checks it. |
| E | Mains answers to calibrate M23 | 20 sample answers with rubric marks, labelled model-reviewed. Human marking stays on T196, so M23 stays Practised until people mark them. |
| F | Prelims and mains dates | Rows in `seed/dated/exams.jsonl`, with the official notification as a link and `as_of`. |

**Rules:** no UPSC, NCERT or coaching text copied. Exam papers never go to an outside service. No institute names.

**Check:** `uv run --project kb pytest kg/tests/test_v2_quant_upsc.py`, plus the new bank family tests and `scripts/anonymity-check.sh` on `seed_data/kg/upsc/`. End to end: a civil-services profile's plan cites UPSC skills, and the mock starts.

**Owner change confirmed (tech lead, 4 Dec):** tech-3 builds in `kg/` and `bank/` for this ticket, and tech-1 reviews the graph wiring before the merge window. It uses only data already collected (product decision of 3 Dec).

**Note (tech-3, 4 Dec):** All six rows are built on `wbs/3.11-upsc-goal` (625e0321), and the prelims mock builds full 100 + 80 forms. Waiting for tech-1's review of the graph wiring and the tech lead's yes at a merge window. Mains answers stay model-reviewed until people mark them (T196). Check: `kg/tests/test_upsc_goal.py`.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
