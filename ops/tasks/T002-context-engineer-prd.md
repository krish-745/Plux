---
id: T002
type: task
owner: product-lead
status: done
stream: product
feeds: [all]
assigned_by: product-lead
links: [docs/product.md]
updated: 2026-11-12
---
# Restructure the PRD so coding agents can load it in parts

`docs/product.md` is 71 KB and fails `scripts/context-budget.sh` (limit 40 KB). The product lead will do this later; the size check is waived until then.

Ideas, best first:

1. **Index and split.** Keep `docs/product.md` near 8 KB (north star, principles, vocabulary, loop, stream map, "read this when" table, Not doing). Move the rest to a new docs/product/ folder, one file per surface, system and topic, each with `stream`, `read_when` and `depends_on` frontmatter. A script can concatenate them for human reading.
2. **What versus why.** Requirements files say only what must be true; the reasoning and history (4.6, the hints debate, Appendix B) go to a new docs/product/why.md.
3. **Requirement IDs.** Every "must" gets a stable ID (e.g. `ADP-07`, measures `M-01`). Tasks, evals and commits cite it, so eval coverage can be reported per requirement.
4. **Tables that are data become data** once schemas exist: Appendix A cards, proof states and strengths, points, autonomy tiers, the 8.5 events table, calendar phases. The doc links to them.
5. **The three students become fixtures** with expected outcomes per gear, so the demo beats double as end-to-end tests.
6. **Vocabulary mapped to code names**, plus a lint for off-glossary words in copy and code.
7. **Dated decisions** (section 15) go to `ops/decisions/` and `entire brain remember`, not PRD prose.

**Done when** `scripts/context-budget.sh` passes, the index is under 10 KB, and every requirement carries an ID.

## Progress (2026-11-11)

- Done: idea 1. `docs/product.md` is a 9 KB index with a "Read this when" table; the rest is in `docs/product/` (11 files, section numbers kept). `scripts/product-full.sh` rebuilds the whole PRD, checked byte-for-byte against v0.2. `scripts/context-budget.sh` passes.
- Done: idea 3 (2026-11-12). 303 must-lines carry IDs under 29 prefixes, approved by the product lead; the index's "Read this when" table lists prefixes and counts per file. Tables have an `ID` column; prose lines start with `**ADP-04**`. Left untagged: reasoning and history, vocabulary, 4.4 gaps, build-order slices, 10.3 Later, rubric table, risks, open decisions, Appendix A (cards become data in idea 4).
- Next: ideas 2 and 4-7. New must-lines take the next free number in their prefix; never renumber.

## Closed (2026-11-12)

All three "Done when" checks hold: `scripts/context-budget.sh` passes (it now skips local worktrees under `.claude/worktrees/`, which caused the last failures), the index is 10,131 bytes, and every requirement carries an ID. Ideas 2 and 4-7 move to T011.
