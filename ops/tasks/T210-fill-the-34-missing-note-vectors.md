---
id: T210
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
links: [T101, T103]
assigned_by: tech-lead
updated: 2026-12-03
---
# T210: Fill the 34 missing whole-note vectors

**Why:** T101's vector-gap audit (`evals/kb/vector_gaps.py`, branch `wbs/6.26-vector-gaps`, report
`SOL-D5`) found that the shipped `text-embedding-3-large@768` seed covers 27,756 of 27,790 searchable rows and note
parts. **34 whole CS notes have no vector**, so search finds them by word match only, never by meaning. 11 of them
cover Software-goal skills (for example `note_priority_software_trie`) and 14 cover AI skills. No existing vector is
stale.

**Decision (tech lead, 3 Dec):** fill them now. Estimated about 23,600 input tokens, about **$0.003** on the
OpenRouter key; the tech lead approved the spend.

**Do:**
1. Run `python -m evals.kb.vector_gaps` to list the 34.
2. Embed only those 34 through the model door at `text-embedding-3-large@768` and add them to the vectors seed, keyed
   like the others (item id, model, text hash).
3. Rerun the audit: 0 missing.

**Done when:** the audit shows 0 missing whole-note vectors, and the seed loads at start with them.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
