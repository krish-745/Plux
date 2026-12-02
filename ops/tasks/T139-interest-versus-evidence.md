---
id: T139
type: task
owner: product-lead
status: open
stream: 5
approver: tech-lead
replaces: [T038]
assigned_by: product-lead
updated: 2026-12-02
---
# T139: Interest versus evidence in the engine

**Why:** A student's interest can steer what comes next. It never counts as evidence.

**Do:**
1. Interest changes ordering and suggestions only (old T038). Proof stays evidence-only (E1).

**Done when:**
- A test shows interest changes order but not proof.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.16-routes`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T038 (kept for history, marked superseded).
