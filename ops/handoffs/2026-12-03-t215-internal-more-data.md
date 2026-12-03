# T215 internal More Data handoff

Stream 4 ran T215 on `wbs/4.15-internal-more-data`. The lane started on `a8b783e6d506cf8af198060480073db2bbe65706` and fast-forwarded to the repaired `wbs/4.14-ext-combined` at `52cce564cf7af2d1cdc3fac03bc00fabe5a2f949`. Intake code and tests are in `a3aee3b69c3cb34c8b7c0939e23c5afefbf6c9f6`.

The coordinator-local B4 report records a candidate of 20 notes for 13 courses across CS, Economics, and Mechanical. CSX16 and HSX45 gain their first notes in the candidate. The local graph builds passed. The bank-linking count rose from 14,045 to 14,164 items with at least one teaching source out of 16,390.

The coordinator approved committing the generated teaching rows and programme views for local integration after the bank-linking check passed. The isolated database seed and retrieval gold-set comparison are queued. The build also regenerated an unrelated programme question type, which was omitted from this commit.

The existing Tier 1 linker built 49 local question candidates, including 37 PYQs, from the 97 OCR outputs. G1 passed 39 and flagged 10. All 49 lacked release-ready keys, hints, and solutions. The repaired upstream base separately fails the current served-completeness test on 632 existing displayable questions. The lane made no bank or seed question changes.
