---
id: T032
type: task
owner: tech-lead
status: superseded
superseded_by: [T150]
stream: 6
feeds: [4, 1]
assigned_by: tech-1
links: [T030, I-405]
updated: 2026-11-19
---
# T032: The Professor and the check screens use retrieve.py, and every reply carries its sources

> **Superseded on 2 Dec 2026 by [T150](T150-plux-paths-tools-validator-ledger.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** the retrieval plan, step 7. One API now answers "what material is about this", across the graphs a student may see, with the page each note is cited at (T030).

**Do:**
- Use `questions_for`, `skill_materials`, `source_of` and `passages` from `kb/src/kb/retrieve.py`. `passages` takes the student's words and returns notes and resources best first, each with its Source and cited pages.
- Plan items, questions and Professor replies carry a `sources` list (the Source shape in `kb/src/kb/sources.py`).

**Done when:** the Professor's answers and the check screens read through those functions, and a reply that uses a note shows its source and page.

**Not in scope:** the retrieval functions (stream 4). Prototype 1.1 already calls them through `prototype/api/retrieve.py`.
