---
id: T180
type: task
owner: product-lead
status: doing
stream: 1
assigned_by: product-lead
updated: 2026-12-02
---
# T180: Codex works on the team's terms

**Why:** Codex built on prototype 1.1 and named its branches `codex/*`. `AGENTS.md` lacked the team rules, the old team-ops step steered it there, and a 1 Dec handoff named `38d630cd` as the base.

**Do:**
1. Done in `wbs/1.14-team-realign`: the team rules in `AGENTS.md`, `scripts/base-check.sh`, the team-ops base step, and Luna's agent file.
2. Next: run `base-check.sh` in the pre-push hook so a `codex/` name or a prototype 1.1 base can't be pushed.
3. Archive the `codex/*` refs after salvage ([T110](T110-salvage-the-codex-branches-onto-the-base.md)).

**Done when:**
- The pre-push hook blocks a `codex/...` push in a test, and no `codex/*` ref is on origin.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.
