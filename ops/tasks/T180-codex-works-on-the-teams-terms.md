---
id: T180
type: task
owner: product-lead
status: doing
stream: 1
assigned_by: product-lead
updated: 2026-12-03
---
# T180: Codex works on the team's terms

**Why:** Codex built on prototype 1.1 and named its branches `codex/*`. `AGENTS.md` lacked the team rules, the old team-ops step steered it there, and a 1 Dec handoff named `38d630cd` as the base.

**Do:**
1. Done in `wbs/1.14-team-realign`: the team rules in `AGENTS.md`, `scripts/base-check.sh`, the team-ops base step, and Luna's agent file.
2. Done 3 Dec in `wbs/1.25-t180-pre-push`: `scripts/pre-push-check.sh` runs `base-check.sh` on every pushed branch and refuses a `codex/` name (deletes pass, for step 3). `scripts/install-hooks.sh` chains it in front of Entire's hook; team-ops step 3 and `AGENTS.md` say to run it once per clone. Test: `bash scripts/test-pre-push-check.sh` (8/8).
3. Open, waits on T110 (tech-pm): archive the `codex/*` refs after salvage ([T110](T110-salvage-the-codex-branches-onto-the-base.md)).

**Done when:**
- The pre-push hook blocks a `codex/...` push in a test, and no `codex/*` ref is on origin.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
