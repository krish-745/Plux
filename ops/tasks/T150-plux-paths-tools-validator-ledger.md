---
id: T150
type: task
owner: tech-3
status: doing
stream: 3
approver: tech-lead
plan: [B-2a.2, B-2a.3, B-2a.4, B-2a.5, B-2a.6, B-2a.7, B-2a.8, B-2a.9]
replaces: [T032, T058]
links: [T108, T120]
assigned_by: product-lead
updated: 2026-12-03
---
# T150: Plux v2: paths, 12 tools, the validator and the ledger

**Why:** PLAN B-2a.2 to B-2a.9 (N2, §6 1 Dec: five-path turn).

**Do:**
1. Build the PLAN rows in order on the base: guard and path picker, paths A/B/C/E, 6 ported tools, 6 new tools, one validator, the ledger, persona and context blocks, and the Adobe explanations (old T058).
2. The claim-validator lexicon is O7: tech-3 proposes, the tech lead signs.
3. Retrieval comes through T120's `ground()`. Path C cites only returned passages (old T032).

**Done when:**
- A receipt on the base records: 20/20 path picking with zero model calls for routing; the 12 tool schemas and their refusals; the validator catching 95/100 or more planted claims with 4/200 or fewer false blocks; write tools absent on untrusted turns (E17); an injected failure in a path D turn leaves zero staged rows or jobs.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/3.6-plux-on-base`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T032, T058 (kept for history, marked superseded).

**Note 2026-12-03 (tech-3): built, waiting on the tech lead.** All of B-2a.2 to B-2a.9 is on `wbs/3.6-plux-on-base` (pushed, `09959c39`). The receipt has the five done-when numbers: 24/24 paths with 0 model calls, 12 schemas with their refusals, 96/100 prerequisite claims caught with 0/200 false blocks (141/145 and 0/245 across all four kinds), no write tools on untrusted turns, 0 rows after an injected failure. It also lists 11 drifts; the first is G-1 (paths label a message, they don't route it). Tech lead to do: sign O7 (the proposal has two questions), merge in a window (E18), then sign off T150. Receipt `docs/backend/plux-T150-receipt-2026-12-03.md`; O7 proposal `docs/backend/plux-O7-claim-lexicon-2026-12-03.md`, both on the branch.

**Note 2026-12-03 (tech-3): O7 review done.** As the O7 entry asked, tech-3 reviewed the word list in `prototype/api/claims.py` on the branch (`8e12dba2`): cut-short names count, two more phrases, and the longer phrase decides direction. `evals.claims` goes from 77% caught and 1.8% wrongly blocked to 97.5% and 0.6% (held-out half 96.6% and 0%), so it now clears the 04c bar. Still off unless `CLAIM_CHECK=1`. The O7 proposal has three questions for the tech lead, including whether to raise the eval's bar to 95%.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
