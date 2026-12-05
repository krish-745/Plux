---
id: T299
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-05
links: [T295, T296]
---
# T299: "A saved question is never proof" isn't wired in the engine

**Why:** PRD v2 NB-06 / Q-NB-PROOF / R-185 say that retrying a saved question logs no evidence, and that a question saved with its answer showing is never served as that student's proof item. The hooks exist but nothing turns them on:
- `engine2/picker.py:30,32` accepts a `notebook` set and excludes it, but its only caller (`engine2/router.py:128`) never passes one;
- `AnswerEvent.notebook_saved` (`engine2/evidence.py:38,151`) makes an answer ineligible, but nothing sets it outside tests;
- `p1_notebook_versions` stores no saved-item set the picker could read.

So today a question the student saved with its answer could come back as a proof item. The only test is the picker unit test (`engine2/tests/test_picker.py:26`).

**Also:** the storage isolation guard (`tests/test_notebook.py::test_notebook_storage_isolation_guard`) matches `from prototype.api import notebook` verbatim. A combined import such as `from prototype.api import db, notebook, …` (as `studio/routes.py:13` has) isn't caught.

**Done when:** a question saved with its answer is skipped by the picker for that student (a sibling is served), a retry of it logs no evidence, an end-to-end test covers both, and the guard catches combined imports.
