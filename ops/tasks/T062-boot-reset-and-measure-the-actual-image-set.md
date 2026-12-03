---
id: T062
type: task
owner: null
status: superseded
superseded_by: [T153]
stream: 7
feeds: []
assigned_by: product-lead
links: [R-001, R-003, R-004, R-005, R-352, R-374, R-376, T008, T054, T055]
updated: 2026-12-01
---
# T062: Boot, reset and measure the actual image set

> **Superseded on 2 Dec 2026 by [T153](T153-one-reset-covers-everything.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — Tech lead + tech-3 name stream 7 delivery; [T054](T054-contracts-freeze-and-daily-integration.md) pin, [T008](T008-one-llm-gateway.md), [T055](T055-eval-lab-admin-and-blocking-evals.md); reset and exact default/model/pin

**Rows:** R-001 R-003 R-004 R-005 R-352 R-374 R-376. **Owner:** UNASSIGNED until tech lead and tech-3 settle stream 7 delivery; tech-pm coordinates via T054.
- Goal/boundary: judges can start, browse and restore an identified CPU-only build with no secrets or key; code handles startup/reset. Reuse root/prototype Compose, 2.5 hash lock fixes and the unified 6.4 Postgres/reset seam if selected. The 6.5 lab reset retaining a change log is not automatically a judge reset. Decide the intended admin authorization/network boundary with both leads; the 6.4 audit reports exposed API routes, not an approved control.
- Paths/base: stream 7 `docker-compose.yml`, `compose*.yaml`, `docker/*`, `.github/*`, Dockerfile, locks, `.env.example`; owner-approved `prototype/` adapter, T054/T008/T055. Tech lead settles active reset/table/volume ownership, exact endorsed ≥200K GPT 5.x profile and safe pin. Use PS/04g total <5 GB including DB (older D003 requires written exclusion); report aggregate and per service, seed + volumes ~2 GB soft.
- Check F: on fresh clones CPU arm64 (8 core/32 GB) and amd64, `docker compose up` (build per documented recipe), health <5 min, first web/admin usable; only UI/Adminer ports, direct unauthenticated/admin origin beyond the approved boundary rejected, proper healthy dependency and repeat-up idempotence. Record image digests/sizes, hashes/offline flags, advisory checks and no hardcoded models/keys. Cold empty-key and wrong-key run: no startup provider probe, browse/plan/admin usable, chat transparently falls back. Modify student/catalog/ledger in isolated Compose, reload, run approved reset and compare 18 public views plus relevant stores to before. No residual changes; development forensic log can be tested separately, not conflated.
- Handoff: Engineering/PS §6. Reproducible manifest/live candidate and gate outcomes to T003/T093. Fallback: lint/pin/image accounting and synthetic reset table inventory before owner appointed.
