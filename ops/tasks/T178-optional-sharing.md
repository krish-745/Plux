---
id: T178
type: task
owner: product-lead
status: open
stream: 1
approver: tech-lead
replaces: [T081]
assigned_by: product-lead
updated: 2026-12-02
---
# T178: Stretch: optional, private-by-default sharing

**Why:** PRD v2 stretch (old T081).

**Do:**
1. Private-by-default sharing with synthetic paths, behind a flag.

**Done when:**
- Nothing is shared without an explicit yes, and a test proves it.

Outside the core, still built (N3, D022). It runs on its own branch behind a flag, off by default, and never changes a core path without the path owner's yes. It merges after the core gate is green, with the tech lead's yes. The product lead sets the order.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T081 (kept for history, marked superseded).
