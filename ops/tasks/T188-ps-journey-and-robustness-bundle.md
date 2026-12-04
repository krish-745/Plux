---
id: T188
type: task
owner: tech-pm
status: doing
stream: 2
approver: tech-lead
links: [T140, T143, T156, T164]
assigned_by: product-lead
updated: 2026-12-04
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

**Note 3 Dec (tech-pm):** pushed `wbs/2.18-ps-bundle` (3ced0dd2). 89 cases, each run twice, fake mode: 45 PASS, 34 NOT_BUILT, 10 FAIL; every result is the same twice. Passing: software-switcher, quant and founder-course-fork journeys (strong/weak fork, side question, restart, plan and proof receipts), 20 persona/goal cases, the signal, trigger, command, unknown-course, week-load, side-return, timeout, rate-limit and injection cases. **FAIL (10):** every beginner persona/goal case on a persona with no claims (switcher, founder, higher-studies, civil-services, quant, after-win; goals software, AI, switcher-AI, GATE): the beginner's first action is the same topic as the strong student's. Engine or check is too strict? Product lead decides. **Waiting on merges:** journey-founder (founder studio route, R-366); infeasible-request-no-change (T131); explorer and restarter personas (T135, inferred from the ticket text); grounding-course and grounding-resource (T135, per Luna's lane); behaviours (activity, help-seeking, guessing, claim-bias, bite-length, abandoned-bites, finished-with-time-left, drop-off-risk, planned-pause), vague-goal-no-change and edge-doubt-queue have no owning ticket among T198/T135/T131/T132/T133; MBA and consulting goals and thin goals (graph lacks them); faculty, club and internship grounding (no catalogue on the base). Scenario text is tagged "[product lead to review]". The journey checks need Python with fastapi >= 0.110; the host default is too old.

**Note 2026-12-04 (tech-pm), status → doing:** `wbs/2.18-ps-bundle`: 45 pass twice, 34 wait on features not merged yet, and 10 beginner cases fail. **Review asked of the tech lead:** merge the bundle at the next window. The 34 pass as their features land.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-04 (tech-pm):** Pushed `wbs/2.18-ps-bundle` (67f03571). The 10 beginner-persona failures are fixed (engine: a strong student's correct answers now prove topics). Bundle of 89 cases, each run twice, fake mode, same result both runs: 54 PASS, 1 FAIL, 34 NOT_BUILT. The one FAIL is `negative-control-stable-plan`: it fails in the full run and passes alone, cause not found yet (order dependence, like T204). The 34 NOT_BUILT wait on merges and on other streams' work. `overlap-check.sh` timed out past 100 s and was skipped. Needs: tech lead merge at the next window (see the 4 Dec merge ask in `ops/handoffs/`).

**Note 2026-12-05 (tech-pm orchestrator):** Left: 34 NOT_BUILT wait on features merging; 1 FAIL (negative-control-stable-plan) is order dependent, same family as T204. Waits on: tech lead merge window; tech-pm can look at the order bug next.
