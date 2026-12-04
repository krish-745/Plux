# Contract audit, 4-5 Dec 2026

Start with `WIRED-314.md` (the report, in plain words, with the frontend effort split). `RUNTIME.md` says what was and was not proven in a browser.

The full pack (raw inventories, endpoint and persistence proof, verified rows, generator, the `contract-check` gate) is on branch `wbs/2.60-contract-audit-pack`, same folder. Tickets T267 to T280 in `ops/tasks/` come from it. Gate: `scripts/contract-check.sh` on that branch (needs fastapi>=0.110).
