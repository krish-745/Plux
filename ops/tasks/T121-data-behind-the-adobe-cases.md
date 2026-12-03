---
id: T121
type: task
owner: tech-1
status: done
stream: 4
plan: [B-2b.4]
replaces: [T057, T044]
links: [T140, T033]
assigned_by: product-lead
updated: 2026-12-04
---
# T121: Data behind the Adobe cases: offerings, rules, minors, goal graphs

**Completed on 6.4 Unified Backend (4 Dec).** Merged as `08aa6a7a` in
`wbs/6.4-unified-backend`. The focused regression passed 95 checks and the
Adobe runner passed all seven persisted assertions. Cases 2 and 3 report
`not published` pending verified rule loading under T033. Goal graphs, bank
trust and the seed round-trip mismatch are tracked under T103. Wiring the
course-code guard into replies is a Stream 6 follow-up.

**Why:** PLAN B-2b.4. Cases 2 and 3 need sourced rule and minor rows. tech-3 owns those (T033) and pushed steps 1–4 and 6 on 2 Dec (`wbs/3.6-rules-tables` `1a455d68`: the B.Tech ordinance reference and the minor and rule tables).

**Do:**
1. Supply offering semesters, goal graphs and bank trust on the base. Load tech-3's rule and minor tables ([T033](T033-minors-rules-online-credit.md)), including online credit, once they're on the base.
2. Reconcile every course row to a masked source: prerequisites, term offerings, delivery mode and effective dates. Keep unknowns as unknown, never a numeric default.
3. Plans and replies reject course codes that aren't in the catalogue (the rubric checks citations to real course codes).
4. Missing rows return "not published". Synthetic rows stay labelled as test data.
5. Until T033's rows are on the base, cases 2 and 3 report blocked.

**Done when:**
- Queries return the data or "not published".
- Cases 2 and 3 use sourced rows or report blocked with the reason.

**Base:** 6.4 Unified Backend (`origin/wbs/6.4-unified-backend`, [D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T057, T044 (kept for history, marked superseded).
