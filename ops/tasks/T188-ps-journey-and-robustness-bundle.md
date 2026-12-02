---
id: T188
type: task
owner: tech-pm
status: open
stream: 2
approver: tech-lead
links: [T140, T143, T156, T164]
assigned_by: product-lead
updated: 2026-12-02
---
# T188: Seal the PS journey and robustness bundle

**Why:** The rubric checks behaviour no single ticket proves: every adaptation signal, three dissimilar full journeys, the same persona after a strong and a weak quiz, only known course codes, realistic weekly load, no repeated or mastered content, side-question return, timeouts and rate limits, prompt injection, and load on the target machine.

**Do:**
1. The product lead writes the scenarios (with Codex lanes); tech-pm pins them as fixtures in the registry ([T143](T143-one-eval-registry-and-bundle-on-the-base.md)).
2. One case per behaviour, each repeated twice, fake mode by default.
3. The paired strong and weak quiz shows on screen in the admin lab ([T164](T164-admin-and-eval-lab-reads-the-bundle.md)).
4. Unknown course codes are rejected in plans and replies.

**Done when:**
- Every listed behaviour has a pinned case that passes the same way twice on the base, with per-case results in the bundle.

**Added 2 Dec (product lead, PRD `10b`):** the three full journeys are the software switcher, quant and founder (R-383), each a saved replay with a strong/weak fork, a side question, a restart, and before/after plan and proof receipts. Add every declared persona at beginner, intermediate and strong, and thin goals inside a known programme (R-386). Walk every recommendation surface: each course, resource, faculty, club or internship resolves to a seed row (R-382).

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.18-ps-bundle`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.
