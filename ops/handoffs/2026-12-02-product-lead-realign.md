---
id: handoff-2026-12-02-product-lead-realign
type: handoff
owner: product-lead
stream: 1
updated: 2026-12-02
links: [D021, D022, T149, T181]
---
# Realignment on 2 Dec: one base, a new ticket set, nobody blind

## What changed

- **One base.** `wbs/6.4-unified-backend` is the base (D021). On 2 Dec the tech lead merged the Codex line and prototype 1.1 into it (Merge-1, tip `a25d2c3f`). `ops/branches.md` names it and every live branch by stream.
- **New tickets, T100 and up.** They follow the tech lead's register (`docs/backend/DECISIONS.md`) and plan (`docs/backend/PLAN.md`) on the base. Older tickets are marked superseded and point to their replacements. T033 (tech-3) stays live.
- **Architecture first.** [T149](../tasks/T149-finalise-the-whole-architecture-memory-first.md) is the tech lead's top item: 35 items from a four-lane audit, memory first, so PLAN can honestly say 100%.
- **Freeze by readiness, phase L in parallel.** [D022](../decisions/D022-freeze-by-readiness-and-phase-l-in-parallel.md) is agreed by both leads. Each part freezes when its gate is green, and phase L builds behind flags.
- **Roles.** The product lead runs the frontend with Claude, and the engine, data and eval hill climbs with Codex lanes. tech-2 is a companion with no tickets: they test the loop, the maths and the data on `wbs/5.lab-*` branches that never merge ([brief](2026-12-02-tech-2-companion.md)). Merges and rebases go to tech-pm and the tech lead.
- **Checks.** `scripts/base-check.sh` fails on three things: a `codex/*` name, prototype 1.1 without the base, and a carried lab commit. `scripts/branch-map.sh` prints every branch against the base. `/team-ops` runs the base check at start.

- **Organiser answers.** `docs/organiser-answers.md` holds Adobe's 2 Dec answers, the doubt-session Q&A and the end-term guidelines: the ZIP layout, the 5 GB image cap with data volumes extra, reset clears everything, no LLM-only grading, "not a learning app". Read it with the PS.

## What you need to do

- Read `ops/branches.md` before you branch, and run `scripts/base-check.sh` before your first commit.
- Find your tickets in `ops/status.md` (Workstreams).

## Open, for the leads

These are listed in `ops/status.md` (Open questions):
- the tool set (14 vs 12);
- voice work vs E14 (the organisers now allow a speech model inside the image);
- reset vs F10 (the organisers say reset clears admin changes);
- tool rounds;
- the model id (Terra vs Luna);
- port 8001;
- the four Codex branches Merge-1 left out.

## Drift seen on 2 Dec

| Who | What | Evidence | Fix |
| --- | --- | --- | --- |
| tech-2 | A second engine, `experiments/prototype_2` (semester planning, backlog recovery), about 18.7k lines on `5.1-research`, not on the base. Merge-2 says one engine, `prototype_1_3` | `origin/wbs/5.1-research` `6807ddb2` (2 Dec 17:28) | Move it to a `wbs/5.lab-*` branch. Ideas reach the engine as packets on T130–T139, which the product lead runs. Semester planning and backlog recovery: check them against PRD v2 before anyone ports code |
| tech-3 | Tool set of 14 typed tools with caps of 17; F7 and E17 say 12 | `3.1` branch notes | The tech lead settles it in T149 A3. Until then, 12 stand |
| tech-3 | An STT harness while E14 defers voice | `3.1-kb-ingest`, 2 Dec | Waits behind T176 |
| Codex sessions | `codex/*` branches still pushed to origin (9 on 1–2 Dec) | `origin/codex/*` | Push as `wbs/<stream>.<package>-<slug>`. `base-check.sh` fails on `codex/*` |
| tech-1 | Bank v34 line apart from v37 on the base; seed parity fails (27,188 vs 28,917) | T103 | One release on the base (T103) |
| Base aliases | `6.6-backend-base` is 426 commits behind; `6.4-merge-codex` duplicates the base | `ops/branches.md` | Retire both (tech-pm, with the tech lead's yes) |

## Where the evidence is

The audit reports are on the product lead's machine, not in Git. Findings that matter are folded into the tickets with file and SHA citations.
