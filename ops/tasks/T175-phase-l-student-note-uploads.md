---
id: T175
type: task
owner: product-lead
status: open
stream: 1
approver: tech-lead
plan: [L.7]
replaces: [T077]
assigned_by: product-lead
updated: 2026-12-02
---
# T175: Phase L: student note uploads and photo to Notebook

**Why:** PLAN L.7, F8. Consent first. No exam paper or answer script is ever sent to an outside service.

**Do:**
1. Note uploads and the consent-gated photo-to-Notebook experiment (old T077), with local processing only.

**Done when:**
- An egress test with uploads on shows 0 outside hosts, and consent is required.

Outside the core, still built (N3, D022). It runs on its own branch behind a flag, off by default, and never changes a core path without the path owner's yes. It merges after the core gate is green, with the tech lead's yes. The product lead sets the order.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/1.18-note-uploads`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T077 (kept for history, marked superseded).
