---
id: T309
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-lead
links: []
assigned_by: tech-3
updated: 2026-12-06
---
# T309: Short questions on Today's deck

**Seen:** a deck card (Huffman encoding) had a long question and a very long worked explanation on one card.

**Cause (v2-final c60151c8):** the deck (`GET /deck`, `POST /deck/answer` in `prototype/api/riff_pages.py`) has no length rule. The 300-character short-question rule (commit 905db64a, `kg_read.py`, `onboarding_v4.py`) covers only onboarding's check and test-out.

**Done when:**
- The deck picks questions with the same short-question rule.
- The answer shows a short explanation, with the full working behind "Read more".
- A test checks deck question length.
