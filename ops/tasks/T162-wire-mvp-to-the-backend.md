---
id: T162
type: task
owner: product-lead
status: open
stream: 1
replaces: [T042, T072, T080]
links: [T134, T161]
assigned_by: product-lead
updated: 2026-12-02
---
# T162: Wire `/mvp` to the backend, screen by screen

**Why:** The frontend is a window. Every action has to run, be queried and be replayed through the backend or an agent.

**Do:**
1. Screen by screen, in [T161](T161-feature-contract-feed.md)'s order: onboarding, Today and Plan, Board, Arena, Notebook, You, Dock, Admin.
2. Every action goes through a route. Academic data never lives only in `localStorage`. Sample data stays behind an explicit offline flag.
3. Plan by semester and version diff (old T042), useful partial plans (old T072), ordered goals (old T080), and what Plux knows (old T086), each on its route.
4. Replay test: replaying an API session reproduces the screen.

**Done when:**
- Each screen's actions hit routes, the replay test passes, and Vitest is green.

**Frontend:** built by the product lead with Claude. Codex may research and inventory; it never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/1.15-mvp-on-backend`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T042, T072, T080 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
