---
id: T124
type: task
owner: tech-3
status: open
stream: 3
replaces: [T009, T041, T004, T029]
assigned_by: product-lead
updated: 2026-12-02
---
# T124: One source path, with rights checked and the corpus quarantined

> **Product decision, 2026-12-03:** All data for the final product knowledge graph has already been obtained; no further data collection is planned. An approved manifest or source list is not a prerequisite for deep-goal work. Continue using the available data and apply the existing rights, provenance and privacy checks.

**Why:** T009 and T041 are open. The source map says 6 sources are not usable and coverage says 3. The corpus branch has source files in Git, against T041's rule.

**Do:**
1. Build one registry keyed by SHA-256, licence and date (old T009).
2. Reconcile the T041 map and coverage counts.
3. Port Codex's source-intake work (`7eed9fa8`) onto `wbs/3.7-source-intake-reconcile` only after its own §6 row (Merge-7, PLAN B-1.10, through [T110](T110-salvage-the-codex-branches-onto-the-base.md)), then provenance, rights and anonymity checks.
4. Keep `wbs/3.4-t041-corpus` quarantined; never merge it.
5. No new fetch without approval. Raw files stay outside Git. Hand tech-1 only a versioned, approved manifest.
6. Close the exam-paper OCR leak (old T004) and check the econ migration edit (old T029).

**Done when:**
- The registry is on the base, the map and coverage agree, and the manifest is handed to tech-1.

**Added 2 Dec (product lead, PRD `10b`):** only what PS §2.1 allows enters the seed (D7, R-388): public institute information reachable without a login, openly licensed content (NPTEL/SWAYAM, MIT OCW and other OER as the PS names them) and consented data. Nothing copyrighted, paywalled, behind a login, commercial or with an unclear licence. UPSC, GATE and NIOS papers, keys and text are `link_only`. The source check fails on any seed row whose licence isn't on the allowed list.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/3.7-source-intake-reconcile`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T009, T041, T004, T029 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
