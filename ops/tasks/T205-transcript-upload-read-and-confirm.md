---
id: T205
type: task
owner: tech-3
status: doing
stream: 5
approver: tech-lead
links: [T198, T199, T133, T186, T206, T207]
assigned_by: tech-pm
updated: 2026-12-04
---
# T205: Upload your transcript, check it, done

Assigned to tech-3 by tech-pm on 3 Dec. The product lead approves the screens; the tech lead approves merges.

## Why

Typing a full record is slow. A third-year student has about 25 courses, and one typo makes the plan wrong. Today onboarding only takes grades as typed fields, and no file is read anywhere (`prototype/api/onboarding.py` on the base). T198 adds the `academic_record` table but still expects typing. Students should be able to take a photo of their transcript, or drop in the PDF they already have, and just check what we read.

## What the student sees

1. In onboarding they pick programme, year and semester. The app then says: "You're in semester 5, so we expect your results for semesters 1 to 4. Upload your transcript, or type them in."
2. They take a photo with their phone, upload a photo, or upload a PDF. They can also skip and type.
3. Before the file is sent, one line asks for their OK: "Your transcript goes to the AI model to be read. It is not stored."
4. A few seconds later they see a table: term, course code, course name, credits, grade, and pass, backlog or repeat. Rows we're not sure about are yellow.
5. They fix a row, add a missing one, or delete a wrong one. Nothing is saved until they tap **Confirm**.
6. The app says what's missing: "We found semesters 1 to 3. Semester 4 is missing. Add it now or later."
7. On Confirm, the rows go into `academic_record` with source "transcript". On the next request the plan updates: credits left, eligibility and the CGPA runway (T198, T199).
8. At the end of each semester they can upload a newer transcript. They only check the new or changed rows, and old rows keep their history.

## How the app reads the file

**The main way is the same AI model we already use.** Judging runs on GPT 5.x models (organiser guidelines, `docs/organiser-answers.md:184`), and those models can read images. So a photo goes to the configured model (`LLM_MODEL`) through LiteLLM, like every other model call. That means no new model and no new outside call.

The steps:
1. **Turn it into images:** if it's a PDF, the app turns each page into an image inside our own container. If it's a photo, the app shrinks it to about 1500 pixels wide to keep the cost low.
2. **Ask the model to read it:** one call per page, with the instruction "Read this transcript and return JSON: term, course code, grade, result". Temperature is 0 and the output format is fixed.
3. **Check every row in our own code:** match each course code against our catalogue (`seed/course.csv`). The course name and credits come from our data, never from the model. A code we don't know is flagged "Not in our catalogue, please check" and never guessed.
4. **The student confirms** the table, as above.

So the model only *reads* the file. Our code decides what is saved, and the student has the final word. That keeps the plan logic rule-based, as the organisers asked.

**Back-up ways, for when the model can't read images.** Before calling, the app checks whether the configured model accepts images (LiteLLM's `supports_vision`). If it doesn't:
- **Clean PDFs** (made by the portal, not scanned) can be read as plain text in our own code, with no AI, then go through the same course-code check.
- **For anything else,** the app says "We couldn't read this here, please type your courses" and opens the typing form.

**Don't build a separate OCR engine (for example Tesseract).** It isn't needed:
- **Photos:** every GPT 5.x model reads images. LiteLLM's model list says yes for gpt-5, 5.4 (also mini and nano) and 5.6 (also terra and luna).
- **Clean PDFs:** they don't need OCR.
- **Cost:** OCR adds image size and is less accurate.

Only come back to OCR if the organisers say images are blocked in judging. If they do, tell tech-pm and we'll re-plan.

**What goes through LiteLLM and what stays local.** Only two models are configured by the judges: `LLM_MODEL` (GPT 5.x) and `EMBEDDING_MODEL`.
- **Reading the image:** use `litellm.completion` with the image in the message, a JSON schema output and temperature 0.
- **Don't use LiteLLM's other endpoints** (`ocr`, `rerank`, `transcription`). They call other models the judges don't configure, so they would count as extra outside calls.
- **Everything else is our own code:** PDF to image, PDF text, the course-code matcher and saving.

**You can still change this plan.** If you find a cheaper or more accurate way, use it. Write down what you chose, its cost per upload and why, in the branch notes.

## Rules it must keep

- **The file is not kept:** it is deleted right after reading. Only the confirmed rows are kept.
- **No other network calls:** nothing goes out except the LiteLLM call to the configured model.
- **A grade is not proof:** it moves the plan's timing and pace only, and never marks a skill as Proven (T133).
- **Admin can edit:** admin and the database viewer can edit the saved rows, and the next request reads the change (T186).
- **No real transcripts in tests:** none ever go into git or an agent session. Tests use made-up files only.

## How to proceed (tech-3), step by step

**Step 0, setup (about 15 minutes):**
1. Branch from the base: `git fetch origin && git worktree add ../funda-t205 -b wbs/5.48-t205-transcript-upload origin/wbs/6.4-unified-backend`.
2. Run `scripts/base-check.sh`.
3. Read T198 and its branch `origin/wbs/5.17-t198-academic-record`. If the `academic_record` table isn't on the base yet, ask the product lead whether to build on T198's branch or wait for its merge. Don't build a second table.

**Step 1, prove the model reads images (about 30 minutes):**
1. Make one fake transcript: a simple table with 6 made-up course codes from `seed/course.csv` and grades.
2. Save it as a PDF and take a phone photo of it.
3. Send the photo through `litellm.completion` using `LLM_MODEL` from `.env`, and check that the JSON comes back right.
4. Write the result and the token cost in the branch notes.
5. If it fails, stop and tell tech-pm before going further.

**Step 2, build the eval first (about half a day):**
1. Make 20 fake transcripts in 3 or 4 different layouts, using only made-up data and codes from our catalogue.
2. Save half as clean PDFs and half as phone photos (tilted, dim light, shadows).
3. Store the expected rows next to each file, in `evals/t205/`.
4. Write a scorer that gives the percentage of correct fields.
5. Ask tech-pm to check that the files contain nothing real.

**Step 3, the reader (about 1 day):**
1. A course-code matcher against `seed/course.csv`, with unit tests: exact code, small typos, unknown code.
2. The image path: PDF pages to images inside the container (for example pypdfium2), shrink photos to about 1500 px, one `litellm.completion` call per page with a JSON schema at temperature 0.
3. The clean-PDF text path (pypdf or pdfplumber), for when the model can't read images.
4. The `supports_vision(LLM_MODEL)` check and the fallback to typing.
5. Run the eval and fix until the bars are met.

**Step 4, the API (about half a day):**
1. `POST /record/upload` returns proposed rows with a confidence score each, plus the list of missing terms. Nothing is saved yet.
2. `POST /record/confirm` writes the rows to `academic_record` with source "transcript" and keeps history. The plan reads the rows on the next request.
3. The file is deleted right after reading, and a test proves it.

**Step 5, the screens (about half a day, with the product lead):**
1. The consent line, the upload or photo button in onboarding (after semester), the check table with yellow rows, Confirm, and "Upload a newer transcript" on You.
2. Frontend code is stream 1. Build it with the product lead, who approves the screens.

**Step 6, finish:**
1. Run the eval, the egress test, `scripts/anonymity-check.sh` and the existing tests.
2. Write the branch notes: route chosen, accuracy, cost per upload, time per upload.
3. Push the branch, and ask the tech lead for a merge window.
4. Set this ticket to `status: done` with a dated note.

**Not in this task:** OCR, timetable upload (that's T206) and grade-based proof (T133).

## Done when

- **Accuracy:** on the 20 made-up files, at least 95% of the fields (code, term, credits, grade) are right on clean PDFs, and at least 85% on phone photos.
- **Confirm:** a test shows no row is saved without Confirm.
- **Text-only model:** a test shows that when the model can't read images, the app falls back and never crashes.
- **Network:** the egress test shows no outbound call except LiteLLM.
- **Speed and cost:** a student goes from upload to an updated plan in under 2 minutes. The cost per upload is written in the branch notes.

## Open questions

- **For the next doubt session with the organisers:** "Will the evaluation GPT 5.x setup accept image input through LiteLLM?" Until we hear back, the clean-PDF and typing fallbacks cover us.
- **For the product lead:** are phone photos in scope for the demo, or only PDFs?

**Streams:** 5 for the record and API, 1 for the screens. Base: `origin/wbs/6.4-unified-backend`. Run `scripts/base-check.sh` before the first commit. Merges go through the tech lead's windows.

**3 Dec, tech-3:** built on `wbs/5.48-t205-transcript-upload` (base + T198). The model reads page images through `litellm.completion`; upload and confirm routes are built, and nothing saves without Confirm. Made-up eval: clean PDFs 100%, photos 100% (bars 95/85), about $0.012 and 3 to 6 s a page. Open: screens (product lead), egress test fails on chat routing on the base too (tech lead). Notes: `evals/t205/README.md`.

**4 Dec, tech-3:** status doing. Results for the tech lead are in `evals/t205/results/RESULTS.md`, with saved model replies so they can be checked without credit. Made-up transcripts 100% on PDFs and photos. Hard photos: dust, upside down, dark and EXIF 99 to 100%; sideways 83 to 87.5%; blur and 600 px fail and produce made-up rows. Public real phone photos (CORD v2 receipts): upright prices and totals are right; the model corrects spellings, and sideways photos misread names. Next, about $0.10: a "copy exactly" instruction, a blur and small-photo retake check, and a second read for sideways pages. Still open: screens (product lead), real-transcript accuracy (needs a hand-labelled answer key), and a merge window (tech lead). Last commit ebf896a0.

**4 Dec integration finding (tech lead's integrator lane): `int/5.48-t205` merges onto the base (two small conflicts resolved) but is not queued: one test hangs, and two test files can't run in the test image.** The integration branch is pushed as `int/5.48-t205`.
- **Merge:** `prototype/api/engine.py` imports and `prototype/api/main.py` both changed on each side; both kept (the cut-over forward and `admin_edit.sync_record_edits`, sync first). With that, the other 19 academic-record tests and `test_cutover_switch.py` with `test_memory_v2.py` (55) pass.
- **Hangs:** `prototype/api/tests/test_academic_record_api.py::test_viewer_edit_fetched_before_reset_cannot_claim_reused_queue_id` (lines 205 to 249) times out after 30 s at `assert resume.wait(30)` (line ~220), every run, also on a fresh database.
- **Likely cause (read from the code, not yet confirmed by a stack dump):** the test pauses the request right after its `SELECT ... FROM academic_record_pending` (`prototype/api/admin_edit.py:339-342`, `sync_record_edits`) and then calls `POST /api/admin/reset`. The paused request's transaction is still open on the shared connection, so reset's `DROP VIEW ...; DROP TABLE IF EXISTS academic_record_pending` (`prototype/api/engine.py:196-208`, `_create`, from `World.reset` at `engine.py:376-402`) waits for it. The test only calls `resume.set()` after reset returns, so each waits for the other until the timeout. Aborted runs of this test also left tables that made `test_memory_v2.py` setup fail with `DependentObjects` on the test databases they used.
- **What the owner should change:** in the test's `pause_after_lookup`, end the transaction before pausing (fetch the rows, then `self.commit()`), or move the pause to after the claim's commit; if the production path needs it, run the lookup in its own short transaction. Don't make `World.reset` wait for readers.
- **Test-image gap:** `prototype/api/tests/test_transcript_api.py` and `test_transcript_read.py` were skipped (2 skipped, nothing run): they start with `pytest.importorskip("PIL")` and `pytest.importorskip("pypdfium2")`. Both packages are in `pyproject.toml` (lines 18-19) and `requirements.lock`, but not in the `funda-api` image the test runner uses, so the transcript read and upload paths have no test coverage in the merge gate until the image is rebuilt with them.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
