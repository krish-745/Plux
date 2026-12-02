---
id: T167
type: task
owner: product-lead
status: open
stream: 5
approver: tech-lead
replaces: [T075]
assigned_by: product-lead
updated: 2026-12-02
---
# T167: Notebook persistence that never leaks into proof

**Why:** Notes are the student's. They never count as evidence (old T075).

**Do:**
1. Notebook block and version routes, saved per student.
2. A test shows note content never reaches proof or the engine.

**Done when:**
- Routes and tests are on the base, and the Notebook reads them.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.19-notebook`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T075 (kept for history, marked superseded).
