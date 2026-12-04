---
id: T194
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
links: [T171, T174, T196]
assigned_by: product-lead
updated: 2026-12-03
---
# T194: Real dated data: exam windows, opportunities, projects and internships

**Built (3 Dec):** pushed on `wbs/5.41-t194-dated-rows` 82d8819c, `wbs/5.23-dated-data` fa0fb509. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge; people to verify the dated rows; the tech lead on the checker treating upcoming windows as stale; dedicated Civil Services and Higher Studies goal ids.

**Why:** `seed/README.md` says every seed file is invented demo data. Countdowns, sprints, milestones and proactive to-dos need sourced, dated rows, or an honest "not published".

**Do:**
1. Codex lanes source public records into typed rows (exam windows, places, people, opportunities, platforms, projects, internships), each with a source, a validity date, eligibility and a last-checked date.
2. People verify sources and dates before a row can be suggested. Stale rows drop out by code.
3. "People" rows (faculty, mentors, clubs) are masked to roles or generic labels: no names or affiliations that identify the institute (`docs/anonymity.md`; the organisers allow anonymised clubs).
4. Build the to-do eval: 50 suggestions across 10 synthetic students, 100% grounded and eligible, 0% stale, blind relevance 4/5 or more (people rate).
5. Demo-only rows never reach a release flow.

**Done when:**
- Every scheduled date and to-do resolves to a verified row or shows "not published"; the 50-case eval passes.

**Data work:** the product lead runs Codex lanes that generate with a code verifier, port from a branch, or source from the manifest. People do the labels; agents never label for a gate. Stream 4 paths need tech-1's sign-off (D007). Never open or send exam papers, answer scripts or student data.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.23-dated-data`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

3 Dec: step 1 (public rows) on wbs/5.23-dated-data 3bb8eafd: 22 sourced rows in seed/dated/ (12 exams, 10 opportunities; 6 not_published), loader seed.dated.loader.load_release_rows; nothing ships until a person verifies each row (seed/dated/REVIEW.md). Institute rows stay with tech-3.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
