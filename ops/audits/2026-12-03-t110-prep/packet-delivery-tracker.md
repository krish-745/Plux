# B-1.10 packet | Delivery tracker

Ref `origin/codex/prd-v2-delivery-tracker`, tip `021837e78e7d8c62e3a84b6e24611637a0cc8558`. Base `a25d2c3f`. 31 commits outside base, 0 patch equivalents.

## What is in it

74 paths, all in `ops/`. The tracker captures requirements, Adobe case checks, bank v37, progression and programme-matrix checks, and development proof results. Three historical receipts are absent on main, listed below.

## What is on the base

Merge-1 integrated eval-stack. PLAN B-1.6 through B-1.9 and T101 describe the current gate. The base has 34 of the 74 paths at different versions. Main has 71, including five byte-identical paths. Main's branch map and ticket set supersede the tracker.

## What to keep

Propose preserving the receipts by ref and path after a privacy review. Cite only the relevant evidence in the current owner ticket.

- `ops/handoffs/2026-12-01-prd-v2-delivery-tracker.md` for historical progress, with flagged identifiers reviewed first.
- `ops/handoffs/2026-12-01-adobe-backend-results.json` for eight fake Adobe cases, relevant to T121 and T130.
- `ops/handoffs/2026-12-02-false-proven-development.json` for the development run, relevant to T101 and the current proof gate.

## Risk and decision

The old tracker names stale integration bases. The fake and development results describe their own run, and the current base needs fresh gate evidence. The merge audit keeps proof preset D017 after the D019 replay missed the false-Proven bar. Ask the tech lead to record a receipt-only disposition in DECISIONS §6 after B-1.7.

Evidence: `git diff --name-only origin/wbs/6.4-unified-backend...origin/codex/prd-v2-delivery-tracker`, `scan.md`, `ops/branches.md`, merge audit, PLAN B-1.10, PRD v2 06.
