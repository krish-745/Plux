---
id: T195
type: task
owner: product-lead
status: doing
stream: 1
approver: tech-pm
links: [T172, T173, T179, T196]
assigned_by: product-lead
updated: 2026-12-03
---
# T195: Studio, role-play and viva assets with gold rubrics

**Built (3 Dec):** pushed on `wbs/1.19-studio-assets` 11bec7dd. Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge; human review in bank/scripts/REVIEW.md.

**Why:** Studio and deep goals have generic exercises, but not the PRD's named sets: 30 planted designer screens with expert issue lists, 10 AX scenarios, 20 founder decision cases. 7 of 10 simulated customers have no follow-up chain, and role-play briefs lack skill ids.

**Do:**
1. Codex lanes generate the planted screens and AX runs with code checks for each measurable change, and author founder cases with known outcomes.
2. Add follow-up chains, skill links and gold rubrics to role-play, viva, interview, pitch and customer scripts. UPSC boards stay on hold.
3. People review quality; the cap decision (12 turns, 15 minutes) waits for five student sessions.

**Done when:**
- Counts meet the PRD (30, 10, 20); every script has skill ids and a gold rubric; reviewers' sign-off is recorded.

**Data work:** the product lead runs Codex lanes that generate with a code verifier, port from a branch, or source from the manifest. People do the labels; agents never label for a gate. Stream 4 paths need tech-1's sign-off (D007). Never open or send exam papers, answer scripts or student data.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/1.19-studio-assets`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

3 Dec: built on wbs/1.19-studio-assets 11bec7dd: 30 planted screens, 10 AX scenarios, 20 founder cases, 10/10 customer chains, 57/57 scripts with skill ids and gold rubrics; 115 tests pass. People review via bank/scripts/REVIEW.md; cap decision waits.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
