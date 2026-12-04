---
id: T103
type: task
owner: tech-1
status: done
stream: 4
approver: tech-pm
plan: [B-1.4]
replaces: [T030, T076, T071]
links: [D013, D014, T104, T105, T125, T126]
assigned_by: product-lead
updated: 2026-12-04
---
# T103: One stream 4 release on the base: graphs, bank and seed in one manifest

**Why:** Since Merge-1 the base carries Codex's bank line (v35 to v37), graph releases, gates and `seed_data`. Stream 4's own line (tech-1's v34 and 16 later commits, plus student items and past papers) is a separate lineage that isn't on the base. The seed doesn't match its source, and the v34 manifest predates the later family commits.

**Do:**
1. Start from `4.1-knowledge-graphs` `4658f0cc` (v34 graphs, newest families). Add `4.1-student-items` `13435599` and `4.1-past-papers` `27da04c8`; all three merged clean in the rehearsal.
2. Reconcile it with the base's v37 (Codex lineage, merged in `4acbef08`): one bank, one graph release, one manifest. Keep tech-1's larger v34 graph outputs; take v37's item repairs as candidates, as in [T104](T104-reconcile-bank-v38-into-the-stream-4-release.md).
3. Fix seed parity: the CS/common `kg_nodes` seed has 27,188 rows and the source JSON 28,917 (`kb/tests/test_seed.py`).
4. Rebuild the release manifest on the combined tree, then rerun G1/G3/G4 and the family checks. Don't carry the v34 manifest across later commits.
5. Keep T071's paper signals off (its R-199 spike and back-test failed). Review migration `021_student_items.sql` and `kg/load_pg.py` against the base schema before merging.
6. ME goal nodes: decided 2 Dec (PRD `10b` D2). Mechanical students reach the shared goals through the shared skill pool; no ME-only goal nodes for now.
7. Prove clean load, retrieval and fallback on this exact candidate. Tech-pm reviews the schema and independent gold.

**Done when:**
- One release manifest with its `bank_sha` is on the base, and two clean builds from the same inputs give the same SHA (R-267).
- Source → graph → bank → release → seed → fresh database runs as one command with no preloaded database (`kg/regen.sh` assumes one today and skips ME and Econ).
- Review status (proposed or approved) on question, note and goal nodes reaches Postgres, or ARCHITECTURE says why `q.trust` is enough. `prototype/api/pg_graph.py` leaves status out today; question trust is loaded and engine2's picker uses it, but an unapproved note or goal can still reach the planner (R-023). The tech lead reviews the seam.
- The seed parity test passes.
- `evals.retrieval_port` holds 72/86 hits@3 or better.
- The merge gate stays green.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/4.2-stream4-release`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T030, T076, T071 (kept for history, marked superseded).

3 Dec: product lead signed bank v51 (ed284d0d) as the one stream-4 release; merge at the tech lead window. ops/handoffs/2026-12-03-product-lead-stream4-signoff.md

The [v38 verification handoff](../handoffs/2026-12-03-tech-1-t103.md) preserves the earlier comparison and links the branch audit.

4 Dec: closed at the tech lead's direction after verifying that the T120 merge (`0b0298d2`) brought signed v51 (`ed284d0d`) into 6.4 with its manifest unchanged. The base now also contains v53. The 72/86 retrieval gate on the merged release and the live upgrade of an existing database remain unverified.
