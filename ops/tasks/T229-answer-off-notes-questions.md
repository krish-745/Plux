---
id: T229
type: task
owner: tech-3
status: open
stream: 6
approver: tech-lead
links: [T145, T197, T196, T226]
assigned_by: tech-pm
updated: 2026-12-03
---
# T229: Answer questions the notes don't cover, and say so

**Why:** In the T145 pilot, "What is a semaphore?" got "I have no notes on that. Ask me about a topic in your week…". The student is left stuck. `docs/product/why.md` says we never refuse help.

**Proposal (tech-pm, 3 Dec; the tech lead, the product lead and tech-3 are still discussing it):**
1. If retrieval finds nothing in the student's notes, the buddy still answers from the model's general knowledge.
2. The reply is clearly marked as not grounded, for example "This isn't from your notes", and carries no citations.
3. A grounded reply keeps its citations as today. The two kinds never mix in one reply without the label.
4. The not-grounded flag is stored with the reply, so evals and the judge (T145) can count it.

**Done when:**
- The three agree on the rule, and it's recorded in a decision or `docs/backend/DECISIONS.md`.
- The side question reply path (`prototype/api/professor.py`) follows it. It still uses only the LLM provider through LiteLLM (PS section 5).
- A test covers an off-notes question: the reply answers, carries the flag, and has no citation.
- The T145 rubric scores a flagged general answer as acceptable and a refusal as a fail.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Note (tech-1, 2026-12-04):** T226 gives this task its signal: `ground().fallback == "no_scope"` means the skills resolved but have no material. `retrieval_port.passages()` must pass that reason through (today it returns only a list). Tech-1's decision: on `no_scope`, show the not-grounded label and answer from the model.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
