---
id: T192
type: task
owner: product-lead
status: done
stream: 4
approver: tech-1
links: [T103, T125, T135, T196]
assigned_by: product-lead
updated: 2026-12-03
---
# T192: Quick-check supply: 3 checked questions on every weighted unit

**Built (3 Dec):** pushed on `wbs/4.5-bank-v55` ad0d660a. Done on the product lead's call (supply met at bank v47, carried since); the bank still reaches the base through the tech lead's merge.

**Why:** R-027 wants 3+ machine-checked questions on 100% of weighted units. Bank v37: Software 90/253, AI 102/316, GATE 342/738, Quant 154/240, Designer 52/83, Founder 44/72 (`kg/releases/bank_v37.json` `go_no_go`). The first check (R-020) and test-out draw from the same supply.

**Do:**
1. Codex lanes generate checked variants for the thin units, Software and AI first (163 and 214 units below 3), then the Mechanical switcher's core. Deterministic generators with an independent answer check.
2. Every served item has a key receipt, two hint rungs, a solution and a figure status. People review G1's figure and context flags.
3. Per-goal first-check coverage: each demo goal offers 3–8 questions on its top-weighted skills, and a fallback is never labelled as goal mastery ([T135](T135-first-check-and-restart.md)).
4. Units without supply say "not checkable yet".

**Done when:**
- The release reports 3+ machine-checked on 100% of weighted Software, AI and switcher-core units; no served item lacks a key, hints, a solution or a needed figure.

**Data work:** the product lead runs Codex lanes that generate with a code verifier, port from a branch, or source from the manifest. People do the labels; agents never label for a gate. Stream 4 paths need tech-1's sign-off (D007). Never open or send exam papers, answer scripts or student data.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/4.5-quick-check-supply`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

3 Dec: done. Bank v47 reached 253/253 Software and 316/316 AI weighted units with 3+ machine-checked questions; the Mechanical switcher follows those routes (no ME-only goal units). Served items without key, hints or solution were quarantined (v47 served-item audit). Carried in v51 (signed) and v52.
