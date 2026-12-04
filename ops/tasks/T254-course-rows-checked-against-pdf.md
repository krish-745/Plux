---
id: T254
type: task
owner: tech-3
status: done
stream: 3
approver: tech-lead
links: [T253, T033]
assigned_by: tech-3
updated: 2026-12-04
---
# T254: Course rows checked against their PDF pages (DQ-06)

**Why:** only 10 of 787 course rows had `verified_by`, so DQ-06 was blocked.

**How:** three model reviewers each checked all 777 unchecked rows blind against the text of the PDF page each row cites: Claude Sonnet, Codex (GPT) and Antigravity (Gemini). 726 rows got an ok from all three. Claude judged the 51 disagreements against the page. tech-3 settled the two source questions (paired first-year codes, and the "(Pre-requisite IIM Mumbai)" title note), reviewed a random 30-row sample, and signed off.

**Result:** 785 of 787 course rows have `verified_by: tech-3`. Two can't be checked from what's on file: CB2103 (the PDF prints it with no code) and PH2101 (its page is in the combined curriculum document, which we don't have). Votes and outcomes: `seed/rules/review/` on `wbs/3.12-dq-fixes` (f24c8c2b).

**Still open:** `elective_syllabus.jsonl` (279 rows) and `core_syllabus.jsonl` (256 rows) aren't row-checked yet. Same method when there's time.
