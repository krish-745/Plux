---
id: D021
type: decision
owner: tech-lead
status: agreed
stream: 6
feeds: [1, 2, 3, 4, 5, 7]
links: [D007, D009, T054, T100, T101]
updated: 2026-12-02
---
# D021: `wbs/6.4-unified-backend` is the one backend base

**Decided by the tech lead on 1 Dec** (N1 in the backend register). This file records it on main so `ops/` stops saying the base is open. The product lead wrote this record; the decision is the tech lead's.

## The decision

Every lane merges into `wbs/6.4-unified-backend`: tech-1's `ground()`, the engine2 shadow, tech-3's Plux v2, tech-pm's evals, and the fixes from `wbs/2.5-prototype-1-1`. Prototype 1.1 (`38d630cd`) is frozen history. Read it to port logic; never build on it.

**2 Dec, Merge-1:** the tech lead merged `codex/prd-v2-eval-stack` (holding 2.5's work and most Codex branches) into the base, merge `4acbef08`, tip `a25d2c3f`. That confirms N1: the Codex branches and 2.5 are no longer bases. Merge-2 to Merge-7 in DECISIONS §6 record the calls (one engine `prototype_1_3`, proof rule D017, engine2 shadow off, goal changes through `_ui_change`, 6.4's web pages, learning-loop drafts out until reviewed). The record is `docs/backend/merge-audit-codex-2026-12-02.md`.

The full register and the build plan are on the base, not copied here:

- `docs/backend/DECISIONS.md` (frozen v1.0, 1 Dec, with dated §6 changes), on `origin/wbs/6.4-unified-backend`
- `docs/backend/PLAN.md` (phases 0–4 and L, B-ids, gates)
- `docs/backend/ARCHITECTURE.md`

A dated row in DECISIONS §6 beats any ticket line or PRD line until those catch up ([T182](../tasks/T182-prd-v2-catches-up-with-the-tech-leads-register.md)).

## What changes on main

- `ops/branches.md` names the base on its `integration_base:` line. `scripts/base-check.sh` reads it.
- T054's candidate record and `ops/status.md` stop defaulting to the prototype API. [T100](../tasks/T100-pin-the-base-on-main.md) carries that.
- `wbs/6.6-backend-base` (left at `a084a0de`) and `wbs/6.4-merge-codex` (the same commit as 6.4) get retired ([T102](../tasks/T102-retire-the-duplicate-and-superseded-backend-branches.md)).

## Rules that come with it (from the register, not new)

- Merges at the 12:00, 17:00 and 22:00 IST windows. Every window ends green: `pytest`, `evals.behaviour`, `evals.journey`, egress test (PLAN §0).
- Never push, merge into a shared branch or push a checkpoint without the tech lead's yes, each time (E18).
- Fake mode first (`LLM_FAKE=1`). Live runs only inside the approved spends (N4).
