---
id: T104
type: task
owner: product-lead
status: doing
stream: 4
approver: tech-1
links: [T103, T123]
assigned_by: product-lead
updated: 2026-12-03
---
# T104: Reconcile Codex's bank v38 into the stream 4 release

**Built (3 Dec):** keyed diff of v38 against v37 and tech-1's bank pushed on `wbs/4.2-release-followups` 9c3fac18 (repairs stay proposed); the product lead signed bank v51 (`wbs/4.5-bank-v51` ed284d0d) as the stream-4 release for tech-1 (D007); v55 (`wbs/4.5-bank-v55` ad0d660a) carries it and is going into `wbs/5.27-engine-integration`. Waiting for: the tech lead's merge window, which puts the combined manifest and its G1/G3/G4 receipts on the base.

**Why:** The base now has Codex's v37 (Merge-1). v38 is 6 commits past it, only on the product lead's machine: the same 11,129 items and 6,733 machine-checked as v37, with item-level source reconciliation and four repaired prompts. tech-1's v34 is a separate lineage, and neither is a drop-in winner.

**Do:**
1. Work on top of [T103](T103-one-stream-4-release-on-the-base.md)'s tree. The donor is `3cf6e9c0` (local, pinned by tag `archive/codex-prd-v2-data-quality-20261202`); v38's SHA is `bae3c3b8…` (11,129 items, 6,733 machine-checked).
2. Bring v38's item-level source reconciliation and repairs in as candidates. Keep trust at "proposed" until a blind review. Reconcile IDs, keys, sources and duplicates against tech-1's bank.
3. Keep the larger v34 graph outputs. Never restore the v33/v38 graph JSON over them.
4. Write one new manifest and rerun the gates.

**Done when:**
- A keyed diff of v38 against v37 and tech-1's bank: items added, removed and changed, by key.
- One combined manifest is on the base, with G1/G3/G4 receipts.
- v38 repairs are still marked proposed.
- Tech-1 signs the merge (stream 4 paths, D007).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/4.2-bank-v38-release`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

3 Dec: product lead signed bank v51 (ed284d0d) as the stream-4 release, with the 158 clashing IDs taking v51; see ops/handoffs/2026-12-03-product-lead-stream4-signoff.md. Merge waits for the tech lead window.

4 Dec health check: the bank never activates past v37. `activate_bank_v39` (dc8066da) returns at once unless the latest release is 39, and since bank v40 (ed2c20da) it never is. So the v34 upgrade and the v38 past-paper repairs never apply. Students would get the v37 bank, with the old deque prompt text. Two tests fail on it (`test_priority_bank_seed`). Fix: activate the latest release, or each step from v38 to the latest, and have the tests follow `release.latest()`. Owner: the bank line (tech-1).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
