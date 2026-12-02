---
id: T136
type: task
owner: product-lead
status: open
stream: 5
replaces: [T045, T046, T024, T025, T026]
links: [D017, D019]
assigned_by: product-lead
updated: 2026-12-02
---
# T136: Decision packet: levels, proof rule and review timing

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
