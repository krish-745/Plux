---
id: T136
type: task
owner: product-lead
status: doing
stream: 5
replaces: [T045, T046, T024, T025, T026]
links: [D017, D019]
assigned_by: product-lead
updated: 2026-12-03
---
# T136: Decision packet: levels, proof rule and review timing

**Built (3 Dec):** the packet is [`ops/handoffs/2026-12-03-t136-decision-packet.md`](../handoffs/2026-12-03-t136-decision-packet.md) (ENGINE, read-only lane, every claim pinned to a SHA and line). Settled: D5, the proof rule (Proof-3), reset (Reset-1), and Advanced (product lead, 3 Dec in [T203](T203-product-questions-levels-figures-notes.md): two different hard passes, one timed or mixed). Waiting for: the tech lead to sign the draft §6 rows in section C (levels and band mapping, review timing, D019 record and rollout, closing O4, FP-6 wording), and tech-2's maths check in section D.

**Why:** O4 (Advanced level conflict) is the tech lead's. D019 is open and not in this build (F4). The T045 and T046 results are simulation only.

**Do:**
1. Gather I-506, I-507 and the T045/T046 receipts (`5.3-t045-level-sweep`, `5.3-t046-review-timing`) into one packet with options.
2. I-506's table labels arm c "ships, D019", but D019 isn't decided. Correct the label.
3. The tech lead decides O4 and D019; tech-2 checks the maths behind each option. The product lead settles what "Proven" means to the student.

**Done when:**
- §6 rows are signed, or the packet says plainly which questions stay open.

**Added 2 Dec (product lead, PRD `10b`):** the product lead's part is settled (D5): "Proven" means passed enough independent, unhinted, code-scored checks on this skill; it can fade to Shaky; the evidence line shows why; a grade, a finished lesson or a claim never makes it.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T045, T046, T024, T025, T026 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
