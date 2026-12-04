---
id: T184
type: task
owner: product-lead
status: doing
stream: 1
links: [T159, T163, T187]
assigned_by: product-lead
updated: 2026-12-03
---
# T184: The submission pack: report, UX document, archive and video

**Built (3 Dec):** pushed on `wbs/5.40-t184-release-check` 4a7c1e7c. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge; fixes to the gaps it found: compose.yaml:25 context, internal files that would ship, emails in fixtures, missing PDFs.

**Why:** PS §6 and the end-term guidelines (`docs/organiser-answers.md` Part 3) ask for one password-protected ZIP, `<team_code>_endterm_submission.zip`, with an exact layout (`prototype/`, `demo/`, `data/`, `product/`, `report/`), a report of at most 20 pages of main content, a UX design PDF and a 3–5 minute video. The organisers say the README is the entry point and there's no report template. [T159](T159-submit.md) gates only the code snapshot, so no ticket owned these.

**Do:**
1. List each artifact, its format and limits from the PS and the checklist, and the ticket whose output feeds it (technical solution from [T149](T149-finalise-the-whole-architecture-memory-first.md) and [T158](T158-readme-key-rotation-and-migration-chain.md); product rationale from [T187](T187-product-rationale-and-research-note.md); data package from [T103](T103-one-stream-4-release-on-the-base.md), [T123](T123-data-quality-hill-climb.md) and [T185](T185-synthetic-learner-profile-set.md)).
2. Drafting starts now. Screens and the video are finalised once the frontend freezes ([T163](T163-freeze-the-frontend-when-its-gate-is-green.md)), and the recording follows the submission candidate.
3. The report covers every aspect the guidelines list (§1.4): architecture and data flow, the profile and evidence weighting, request handling, the memory design, the LLM versus deterministic split with context sizes, users and survey, personas, prioritised requirements with acceptance criteria, mastery criteria, success metrics and trade-offs.
4. Every judge-facing text gets a `/humanizer` pass and `scripts/anonymity-check.sh`.

**Done when:**
- The ZIP, extracted on a second machine, has exactly the guideline layout and file names; the report is 20 pages of main content or fewer; the video is 3–5 minutes; the packaged prototype boots from that extraction.
- The anonymity scan covers the extracted archive, the image layers, data fields and file metadata, and a person reviews it visually.

**Added 2 Dec (product lead, PRD `10b`):** the exact ZIP is the release check (R-387): one manifest checks every path, anonymity on files, metadata and image layers, and a cold boot on arm64 from the unpacked archive. Credits, sources and the tested model must agree across the prototype, the data extracts and the report. The README links the anonymised report, the design PDF, the survey summary and the data-quality report, never the internal PRD.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
