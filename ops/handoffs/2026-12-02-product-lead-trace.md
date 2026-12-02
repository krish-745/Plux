---
id: handoff-2026-12-02-product-lead-trace
type: handoff
owner: product-lead
stream: 1
updated: 2026-12-02
links: [handoff-2026-12-02-product-lead-realign, D021, D022, T106, T198, T199]
---
# 2 Dec: from the product lead's ask to where things stand

The realign handoff ([2026-12-02-product-lead-realign](2026-12-02-product-lead-realign.md)) says what changed. This one traces each ask to what came of it, so anyone can check the work against the request.

## The ask, and where it landed

| Ask | How it was worked | Where it stands |
| --- | --- | --- |
| Find what everyone is really working on | Read-only Codex lanes on people, branches, decisions and the frontend | Done. Owners and drift are in the realign handoff's drift table |
| Check the `codex/*` branches: genuine or stale | A lineage audit, then a salvage rehearsal of bank v38 | Every Codex branch grew from the prototype 1.1 line, and its skills pointed at the old product doc and tickets. Genuine: the data work (bank, past-paper repairs, source audits) and the eval package. Stale: runtime wiring on prototype 1.1, so port behaviour only. The tech lead pulled the good parts into the base (Merge-1); bank v38 is still outside it (T104) |
| Stop Codex pinning itself to stale work | Codex reads `AGENTS.md`, not `CLAUDE.md` | `AGENTS.md` now sends Codex to `CLAUDE.md`, PRD v2, the base in `ops/branches.md`, `wbs/` names and `scripts/base-check.sh` |
| Check the 4.x branches and the unified backend | Backend, graph and engine audits; a merge rehearsal of 18 branches | `wbs/6.4-unified-backend` is the one base (D021). 4.x is not a trunk. Seed parity fails (27,188 vs 28,917); tech-1's v34 bank line differs from v37 on the base (T103) |
| Regenerate the tickets | Old tickets audited, new ones written on DECISIONS and PLAN | T100 and up; old ones marked superseded. T149 (architecture, memory first) is the tech lead's top item |
| Finish PRD v2 fully, phase L included | A coverage audit of every requirement row, six data lanes by feature | Nearly every feature was thin. Data and AI tickets T190–T197, phase L T170–T179; D022 freezes by readiness |
| Be proactive; tech-2 as companion | Research, architecture and devil's-advocate lanes; a companion brief | tech-2 has no tickets and works on `wbs/5.lab-*` branches that never merge ([brief](2026-12-02-tech-2-companion.md)) |
| An isolated audit of PRD v2 against the PS, changing nothing until approved | A lane that read only the PS, the anonymity rules, the organisers' answers and the PRD | Approved on 2 Dec and applied: `docs/prd_v2/10b-decisions-2026-12-02.md` |
| No effort estimates, no cuts | Priority order only | `08` §8.3's cut list is marked superseded; nothing is cut |

## What the product lead approved on 2 Dec

All in `docs/prd_v2/10b-decisions-2026-12-02.md`, with new rows R-379 to R-391 in `05d` §5d.2:
- **P1 to P15** from the PS audit. New-course processing is P0 (R-379). Proof moves only on code-scored evidence (R-391). There's a term-by-term academic record (R-380), real rules with honest gaps (R-381), catalogue-first steps (R-382), three full journeys (software switcher, quant, founder; R-383), reset of everything (R-384), and the next request reads an edit (R-385). Personas are tested at three levels (R-386), the exact ZIP is the release check (R-387), and only PS-allowed sources are used (R-388). Plus a rule-aware baseline (R-389) and measured outcomes per feature (R-390).
- **D1 to D7**: notes first for the demo journeys and the Adobe cases; no ME-only goal nodes for now (D014); non-CS students take only the CS courses the rules allow (D016); the week plan leads with cards (D018, now agreed); the meaning of "Proven"; the Mechanical-software case was already decided; only what PS §2.1 allows enters the seed (D016).

New tickets: [T198](../tasks/T198-academic-record-term-by-term.md) (academic record) and [T199](../tasks/T199-real-rules-and-honest-gaps.md) (rules and gaps). Updated: T103, T106, T124, T126, T136, T143, T153, T160, T173, T179, T184, T185, T186, T188, T191.

## What's still open

- **For the tech lead** (`ops/status.md`, Open questions): the new-course backend seam, the `10b` rows that touch DECISIONS (P2, P7, P8), reset vs F10, voice vs E14, the tool set, tool rounds, R-039, O4 and D019, the Codex leftovers, port 8001, O1, O5, O7, O9 and D008.
- **The evidence** (lane reports) is on the product lead's machine, not in Git. Findings that matter are in the tickets with file and SHA citations.
