---
id: T044
type: task
owner: tech-2
status: superseded
superseded_by: [T121]
stream: 5
feeds: [2, 1]
assigned_by: tech-pm
links: [T033, KG-08, PER-01, DEMO-22, R-349, R-350]
updated: 2026-12-01
---
# T044: The planner uses minor cut-offs and CPI-ranked seats from the rules tables

> **Superseded on 2 Dec 2026 by [T121](T121-data-behind-the-adobe-cases.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** minors have a minimum CPI (the figure the team quotes is 7.5) and limited seats, given by CPI rank. T033 (tech-3) puts the sourced `minor` and `rule` tables into the graph and hands the `rule` table to the planner (its step 5). This task is the planner side: reading those rows and using them. Mapping the institute's courses, rules, calendar and past papers is already T033 and streams 3 and 4; this task does not repeat it.

**Careful:** the 7.5 is not sourced in the repo yet. T033 says that if the institute publishes no cut-off, the row says `not published` and nothing is guessed. Build against the row. Use 7.5 only as test data until T033 verifies it.

**Do:**
1. Eligibility: from `minor.cgpa_min`, programme eligibility and earliest start semester, mark each minor Eligible, Not yet (with the CPI gap) or Not eligible, with the source.
2. Seat allocation by CPI: where seats are limited, show the student's CPI rank position against the seats if the data is published. If it isn't, say "not published" and give no forecast. Never promise a seat.
3. Credit and overload limits: read them from the `rule` table, with no constants (replaces `max_credits_per_sem: 8` in `rules.py`).
4. Use the semester calendar from tech-3 when it exists; until then say the dates are assumed.
5. Show the minor's cost in the plan: credits, slots, and what it displaces.

**Done when:**
- The minor-eligibility twin and PER-01 read the cut-off from a row. A student at 7.4 and the same student at 7.6 get different answers, and the plan changes only where it should.
- With a seats row present, two students of different CPI get different seat odds. With no seats data, the plan says "not published".
- No credit cap or CPI figure is a constant in the planner code (a grep test).
- Blocked on T033's `rule` and `minor` tables; mark `blocked` if they aren't in the seed when you start.

**Blocked (tech-2, 2026-12-01):** no `minor` or `rule` table (cgpa_min, seats, credit limits) in the seed on main, the base or any 3.x or 4.x branch. Waits on T033. Test rows (7.5 as test data only) can be built meanwhile.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T033](T033-minors-rules-online-credit.md)/[T057](T057-adobe-cases-data-behind-the-plan.md) verified rule and minor tables

**Source-backed minor eligibility and seats**

**Rows:** Adobe 2–3 leaf; R-349 consumed from T033. **Owner:** tech-2; stays blocked on T033.
- Goal/boundary: code applies comparator and offering/term; eligibility isn't a seat forecast unless ranking/seats are published. Reuse blocked task/hard-rule checks; don't bake test values into production.
- Paths/base: planner/validator as T043, T057 seed import, T056 admin/APIs. Tech lead confirms semantics of headroom, overload and slots, product lead handles unknown wording.
- Check S: below/at/above source threshold and reverse; independent 3-credit-vs-2-credit and zero-slot scenarios; half-credit boundary; out-of-programme/expired/unpublished data cannot grant eligibility. Known rank/seat case shows scoped options; missing rank no promise. Fixture threshold 7.5 is not institution evidence; Adobe result reports blocked if authoritative rule missing.
- Handoff: Personalisation/Data. Typed eligibility and reasons to T059/T058. Fallback: synthetic evaluator checks and missing-rule contract without a pass claim.
