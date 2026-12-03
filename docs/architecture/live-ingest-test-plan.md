# Test plan: the live upload pipeline (kb.ingest)

v5 by tech-1, 2026-12-01.
- v1 was reviewed by Codex (round 1, `.codex_r1_review.md`).
- v2 to v5 were reviewed by a second Claude session (rounds 2–5, `.claude2_r2_review.md` to
  `.claude2_r5_review.md`). Round 5: GOOD TO GO.

It covers `kb/src/kb/ingest/*`, migration 015, the upload parts of `kg/load_pg.py`, and retrieval after an upload.
Design: `docs/architecture/live-ingest.md`. Paths without a folder are in `kb/src/kb/ingest/`.

## 0. Principles

- **Five phases, in order:**
  - **A. Fix confirmed bugs,** each with a failing test first.
  - **B. L1 logic tests:** fakes; deterministic.
  - **C. L2 live end-to-end:** real model.
  - **D. L4 operations.**
  - **E. L3 quality evals.**

  A phase starts only when the one before it passes.
- **Exact expected results, written before the run:** status, message parts, rows, pages and call counts.
- **Each test proves its component ran:**
  - provider calls are counted at the provider boundary (`litellm.completion` / `litellm.embedding`), below every cache;
  - statuses are recorded by wrapping `_status`;
  - rows are asserted to exist before checking they are deleted.
- **Database tests must execute and be independent:**
  - they run in `KB_TEST_DB=kb_test_ingest`, and a skipped database test counts as a failure;
  - every B test starts from clean upload tables and a fresh `kg_llm_cache` (a fixture truncates them; the seed stays
    loaded);
  - the whole of B runs once more in reversed order.
- **Data rules (CLAUDE.md):** only lecture notes, slides and files we write reach the provider. PII fixtures are
  obviously fake. The shared `kb` database is never touched.
- **Cold or warm is always stated.** Clocks and sleeps are injected, never real waits.

## A. Confirmed bugs: fix, each with a regression test first

All fixes are in stream 4 code, plus package data in `kb/pyproject.toml`.

**A1. Notes without an owner.**
- **Bug:** `save()` commits before the worker records `document_id`, so a crash or a delete in that window leaves notes
  that no upload can undo.
- **Fix:** inside the save transaction, `SELECT … FROM kg_uploads WHERE id = %s FOR UPDATE`. If the row is gone, roll
  back. Otherwise set `document_id` and `graphs` in the same transaction. `delete()` takes the same row lock.
- **Test:**
  - fault injected after save: every upload note has an owner, from a fresh connection;
  - delete-then-save: nothing saved;
  - save-then-delete: everything removed.

**A2. Nothing after save may reject or fail it.**
- **Bug:** any error after `save()` commits ends `failed` with the notes live. A requeued row whose save committed is
  rejected by its own same-file check, and its bytes are cleared.
- **Fix:**
  - roll back in the step-10 `except`;
  - after a committed save, no path ends `failed`, `failed_retrying` or `rejected`; the message is built from persisted
    rows;
  - the same-file check treats a document owned by *this* upload **that still has notes** as "already saved". It then
    runs step 10 (`embed_missing`) and finishes from the persisted rows.
- **Test:**
  - raise in `goals_helped` → `done` / `partial`;
  - inject a DB error in `embed_missing` → `done` / `partial` with `embed.failed`;
  - requeue a saved row → `done` / `partial`, notes unchanged;
  - requeue a row killed in `embedding` → its notes get vectors.

**A3. Small skill index.**
- **Bug:** 20 or fewer skill vectors make `argpartition(…, 20)` raise. Ties at the cutoff are picked arbitrarily.
  Invalid embeddings give NaN scores.
- **Fix:**
  - `m = min(NEAR, n)`, ranked with `np.lexsort((ids, -row))[:m]`;
  - wrong-count, wrong-dimension or zero-norm **piece** embeddings → `failed` with a logged reason;
  - a zero-norm **index** row → that skill is dropped from the index and logged (failing every upload over one bad row
    would be worse);
  - n = 0 already falls back to words (worker level).
- **Test:**
  - indexes of 1, 19, 20 and 21 vectors → exactly m results, ties broken by id;
  - 0 vectors → word fallback;
  - a zero piece vector, a count mismatch and a dimension mismatch → `failed`, never NaN;
  - a zero index row → skipped, the upload proceeds.

**A4. Stale caches.**
- **Bug:** process caches are keyed by counts. The skill index also holds edges and names; the note 4-grams hold note
  text.
- **Fix:**
  - cache only the vector matrix, keyed by database name + `md5(string_agg(text_sha, '' ORDER BY item_id))`, and re-read
    the metadata each upload;
  - key the note 4-grams by `md5(string_agg(md5(note_text), '' ORDER BY id))`.
- **Test:** each of these is seen by the next upload:
  - one skill's text changed and re-embedded (`embed_missing`, so its `text_sha` changes);
  - one note text edited in place;
  - one skill moved to another topic;
  - a switch between two databases with equal counts.

**A5. Word fallback.**
- **Bug:** unmatched skills get the topic `None`, so the list sort crashes. `word_near` passes `qv=None`, so retrieval
  embeds the query anyway.
- **Fix:** select the real topic (`e1.dst`) in `_word_index`; pass `qv=False` so no query embedding is made.
- **Test:** a course with matched and unmatched skills, the embedder configured but no skill vectors → the upload
  finishes, every skill sits under its real topic, 0 embedding calls.

**A6. Honest outcome after dropped batches.**
- **Bug:** a dropped batch is invisible to `decide()`. The report counts groups `save()` skipped. A repeated missing
  topic keeps only its first pages.
- **Fix:**
  - pass the dropped-piece count into `decide()`: any dropped piece → at most `partial`, with a message line; dropped
    pieces plus nothing else usable → `failed` ("couldn't process"), never a reject about pages nobody judged;
  - counts come from persisted rows;
  - `ON CONFLICT (upload_id, topic) DO UPDATE SET pages = <sorted union>`.
- **Test:**
  - 3 batches, the middle one dropped → `partial`;
  - a dropped batch + an all-junk batch → `failed`;
  - report = rows;
  - a topic on two pages keeps both.

**A7. Pages and size.**
- **Bug:** `<!-- page 0 -->` becomes `{-1}`, which is left in the text, and two pages end up numbered 1 (reproduced).
  Repeated markers are counted twice. Marked MD skips the 40-page cap. Text and local formats have no size cap. `submit`
  takes any size. NUL characters break Postgres after the model calls are already paid for.
- **Fix:**
  - markers below 1 → `failed` ("page numbers start at 1");
  - page count = distinct pages seen; the 40-page cap applies to it for every format;
  - a 200,000-character cap on the extracted text of MD, TXT, DOCX and PPTX;
  - a byte cap at `submit`: measure the 48 real files and the E replay set first, then set the cap at no less than 1.5×
    the largest of them (scanned PDFs can be large);
  - strip `\x00` in `read()`;
  - strip the file name before taking its extension (`"x.pdf "` → `.pdf`).
- **Test** (exact):
  - one-marker MD `<!-- page 9 -->` → page_count 1, piece pages [9];
  - 41 distinct markers → refused, 0 calls;
  - repeated markers → counted once;
  - 200,001-character TXT and a long DOCX → refused, 0 calls;
  - a file over the cap → refused at `submit`; E's false-reject count includes size refusals;
  - `"notes.pdf "` (trailing space) → read;
  - NUL in MD → stripped.

**A8. Bad shapes and the cache race.**
- **Bug:**
  - a non-numeric `w` crashes `sum()` in `check()`; `covers` as a string crashes `c.get`;
  - `split_oversized` runs before `check()` and crashes on list pids or a non-string title, so the whole file is lost
    instead of one batch;
  - two workers missing the same key in `cached()` or `cached_many` get different answers.
- **Fix:**
  - `check()` rejects every wrong type (pids not a list of strings, covers not a list of `{skill: str, w: number}`,
    title not a string);
  - `split_oversized` runs only on checked groups;
  - both cache functions return the stored row after `ON CONFLICT DO NOTHING`.
- **Test:**
  - each shape → retry, then only that batch is dropped;
  - two threads, one key, different fake answers → both get the stored one, in both functions.

**A9. The queue.**
- **Bug:**
  - a `failed_retrying` row is due again at once, so one outage burns all 5 attempts;
  - processing a row with cleared bytes crashes on `bytes(None)`;
  - a killed worker leaves a row stuck in `reading`…`embedding`;
  - a requeued row past 5 attempts is never picked up.
- **Fix:**
  - `next_attempt_at` with a backoff of 1, 2, 4 and 8 minutes; the claim filters `next_attempt_at <= now()`;
  - a missing row or missing bytes → `failed` with a message;
  - a **heartbeat** (`updated_at` refreshed after every finished model call);
  - a stage status with no heartbeat for 30 minutes → requeued, or `failed` when the attempts are used up;
  - delete the unused `ProviderDown`.
- **Test** (injected clock):
  - backoff timings;
  - a cleared row;
  - stuck 31 min → picked up; 29 min → not;
  - a live job with a slow fake provider and heartbeats → not taken by a second worker;
  - stuck with 5 attempts → `failed`;
  - migration tests for the new column (B8).

**A10. Per-graph reset.**
- **Bug:** `_clear()` cascades the notes away before `_clear_uploads()` asks which uploads touched the graph. A job
  records only its majority graph. A referenced upload document aborts the whole reset (foreign keys without `ON
  DELETE`).
- **Fix:**
  - uploads store `graphs text[]` (every graph they wrote), backfilled for existing rows from their notes
    (`array_agg(DISTINCT graph)` through `document_id`); `graph` stays as the majority graph shown to the admin;
  - before `_clear`, collect the uploads touching the reset graphs, and undo them whole, across graphs, with undo's own
    reference checks;
  - then delete their rows;
  - the final sweep of upload documents gets the same `NOT EXISTS` checks for questions and resources as undo (or is
    dropped, since undo already removes documents nobody references).
- **Test:**
  - an upload with notes in cs and common; reset cs → the whole upload is gone;
  - an upload document cited by a question in a graph that isn't reset → the reset completes and the document survives.

**A11. Reprocessing a kept upload.**
- **Bug:** a reprocessed upload rejects itself as "same file".
- **Fix:** `reprocess(id)` = `write.undo(document_id)`, then clear `document_id` and reset `attempts` to 0, then requeue the
  same row with its bytes. It doesn't delete the row.
- **Test:**
  - reprocess a file with **no dropped batch** → the same notes come back, 0 chat calls, N embedding calls (vectors
    were cascaded away);
  - a file with one dropped batch → exactly 2 chat calls for that batch (A16 stores nothing for it);
  - this includes a batch that passed only on its retry (A16).

**A12. The wheel (reproduced).**
- **Bug:** the built wheel lacks `prompts/group_and_tag.md`, so the installed worker crashes on import.
- **Fix:** package data in `kb/pyproject.toml`.
- **Test:** B10.
- **Recorded in F, not fixed here:** `db.migrate` reads `migrations/` outside the package (stream 3 and deployment).

**A13. Failed OCR pages lose the pages before them.**
- **Bug:** `cached_many` commits only at the end, and the worker's rollback discards finished pages.
- **Fix:** consume the futures with `as_completed`, store and commit each success as it arrives, and raise the first error
  only after every future has finished.
- **Test:** page 3 of 5 fails → pages 1, 2, 4 and 5 cached; the retry calls the provider once.

**A14. The same file at the same moment.**
- **Bug:** the outcome depends on timing, and can be `failed` with a key clash.
- **Fix:**
  - take a **session-level** `pg_try_advisory_lock(hashtext(sha))` before the same-file check, and release it in a
    `finally`. A transaction-level lock would end at the first commit, and `process()` commits many times. Postgres also
    drops the lock if the connection dies;
  - use the *try* form, taken **before** `attempts` is incremented. If the lock isn't free, set the status back to
    `queued`, leave `attempts` unchanged, set `next_attempt_at` to now + 1 minute, and move on; never block. A hung
    worker holding the lock must not stall the queue (A9). The CLI `add` path prints "queued: the same file is being
    processed" and leaves the row for `run`;
  - a `UniqueViolation` on a note id → `rejected` (same file).
- **Test:**
  - hold the lock from another session: `run_pending` returns without blocking, and the row is `queued` with
    `attempts` unchanged and `next_attempt_at` set;
  - D2;
  - B7's "id already in the database" → `rejected`, same file.

**A15. Page and image size.**
- **Bug:** `render(scale=2)` has no pixel cap. `image_png` has none either: Pillow refuses only above about 179 M px, so a
  12,000 × 12,000 image is sent as a huge PNG.
- **Fix:** scale PDF pages and images down so the long side is at most 4,000 px.
- **Test:**
  - a 200×200-inch page and a 12,000 px image are each sent at ≤ 4,000 px;
  - in C: one live call with a dense 4,000 px page, to confirm the provider accepts it (its per-image byte and pixel
    limits).

**A16. Failed answers are cached.**
- **Bug:** a batch that fails twice is cached, so every retry replays the failure.
- **Fix:**
  - once a batch ends with a good answer (first try or retry), store that final answer under the **first request's key**;
  - store nothing for a batch that ends dropped.

  Otherwise a batch that needed a retry gets a fresh, different first answer on every reprocess, and "same file, same
  answer" is lost.
- **Test:**
  - after a double failure, a fresh process makes 2 new calls;
  - a batch that passed only on retry, reprocessed → 0 chat calls, identical groups.

**A17. Retry rules.**
- **Bug:**
  - `Retry-After: 0` is treated as missing;
  - 408 timeouts aren't retried in `complete()`;
  - embedding calls have no retry of ours;
  - an auth error says "please try again", which can't help.
- **Fix:**
  - `is None` for the header check;
  - retry 408, 429 and 5xx;
  - wrap the piece embedding in the same retry;
  - bound every call ourselves: `max_retries=0` in `complete()`, and an explicit timeout of 300 s with `max_retries=0` for
    both embedders (piece embedding and step 10). Then one call's worst case is 3 × 300 s plus 2 × 60 s of waits (about
    17 minutes), under A9's 30-minute heartbeat limit;
  - auth / config errors → `failed` with "The AI service isn't set up correctly. An admin needs to fix it; your file is
    fine." (F: an admin reprocesses with A11).
- **Test:** B4.

**A18. Mixed duplicate + unmatched.**
- **Bug:** a mix of duplicate and unmatched groups is rejected as "already in the knowledge base", which hides the
  unmatched part.
- **Fix:** only *all* duplicates → `already_have`; a mix → `no_match`, with the message noting that some parts are
  already in the knowledge base.
- **Test:** B7.

**A19. The file name.**
- **Bug:** the raw file name goes into `documents.title`.
- **Fix:** store no file name in `documents`. `documents.title` = `upload <first 8 of sha>`. Cleaning patterns can't
  remove a bare name, and `\b` misses roll numbers between underscores. Labels never use titles (`sources.py:7`). The raw
  name stays only in `kg_uploads.filename`, which only the admin sees.
- **Test:** a planted fake name and roll number in the file name never appear in `documents`, sources or messages.

**Accepted, not bugs:**
- A heading-free page over 600 words stays one piece (the offline chunker, decided to stay the same).
- A float32 cosine shown as "0.45" can sit just under 0.45 and be rejected; the boundary test uses a Python float.
- An image-only PPTX ends "no text" (no OCR of slide images).

## B. L1 logic tests (fakes at the provider boundary; injected clock and sleeper)

**B1. Queue and CLI**
- `submit`: bytes, sha, `attempts = 0`, timestamps. A claim from a second connection.
- `run_pending`:
  - oldest due row first;
  - `limit = 1` → 1;
  - empty → 0;
  - `next_attempt_at` in the future → not picked.
- The status sequence (`_status` wrapped): `reading` → `matching` → `tagging` → `saving` → `embedding` → final.
- CLI, exact exit codes:
  - `add a b` → 0 with two JSON results;
  - `add` with no files → 2;
  - `add` a missing path → 2 with a message, not a traceback;
  - `run` → 0 with the count;
  - `delete` with a known id → 0;
  - `delete` with an unknown id → 1 "not found";
  - `delete` with a malformed id → 2.
- A9's tests.

**B2. Read** (exact pieces, pages and provider calls)

| Input | Expected |
| --- | --- |
| PPTX 40 / 41 slides | read, 0 OCR calls / refused |
| PPTX with a table; DOCX with headings and a table | table text in the pieces |
| PPTX with only images | `rejected`, "no text" (known limit) |
| MD: preamble before the first marker | dropped |
| MD: repeated, non-consecutive, page-0 markers; blank middle pages | A7 rules; blank pages skipped |
| TXT Latin-1, UTF-16; MD with NUL | decoded with replacement / NUL stripped; saved |
| Empty `.txt` | `rejected`, "no text" |
| Empty or corrupt PDF, password PDF, corrupt PNG, PDF renamed `.docx`, no extension, `.doc` | `failed` with the reader's message, 0 calls |
| `.PDF`; PNG, JPEG, WEBP; names with trailing spaces (A7) or two dots; `../x.pdf` | read; 1 OCR call per image page, cold |
| PDF 40 / 41 pages; a 200×200-inch page; a 12,000 px PNG | read / refused; ≤ 4,000 px (A15) |
| Page 3 of 5: OCR fails | A13 |
| Identical pages in one PDF | 1 provider call |
| Chunking at the 40-word heading switch and 600 / 601 words | exact boundaries (asserted as offline behaviour) |

**B3. Clean (PII)**
- Plant fake values:
  - a name field;
  - a roll number;
  - an email;
  - "Dr. Fakename";
  - the institute's name;
  - the same values in the **file name**.
- Assert each planted value is absent from `kg_notes`, `kg_note_parts`, `documents`, `sources_of` and the message, and
  that the teaching sentence next to it survives.
- An all-Hindi file → "no text" (recorded).

**B4. Model calls** (fake provider, recorded sleeps)
- every chat call is made with `max_retries=0`; both embedders get `max_retries=0` and a timeout (asserted on the fake's arguments).
- 503, 503, OK → 3 calls.
- 408 then OK → 2 calls.
- 401 → 1 call, `failed` with the A17 message.
- `Retry-After` values, one run each: 2 → 2; missing → backoff; malformed → backoff; 0 → 0; 300 → 60.
- An embedding 503 at piece embedding → retried; persistent → `failed_retrying`.
- Unset `LLM_MODEL` → `failed` with the A17 message.
- The cache:
  - a hit makes 0 calls;
  - a changed prompt version, model or input misses;
  - only checked answers are stored (A16).
- `cached_many`: mixed hits and misses, out-of-order completion → input order kept; A13.
- Piece embeddings: 64 / 65 pieces → 1 / 2 calls; normalised; A3's invalid vectors.

**B5. Gates, vote and list** (exact)
- Containment counts alphanumeric tokens after lowercasing (`tags.grams`), not `split()` words. Fixtures:
  - 24 / 25 tokens → not judged / judged;
  - 7 of 10 judged pieces at ≥ 80% → rejected; 2 of 3 → kept;
  - all short → not judged;
  - a 4-gram in 199 / 200 notes → counted / ignored.
- `off_topic` with Python floats: 0.45 → kept; 0.4499 → rejected.
- Vote:
  - the 10th voter counts, the 11th doesn't;
  - ties break by course id;
  - a skill under two courses votes for both.
- List:
  - courses in vote order;
  - each skill once;
  - other close skills last;
  - real topic headings (A5).
- A3, A4.

**B6. Tag** (scripted answers; exact outcome each)
- Prose lines and fence lines → ignored.
- Each of these → one retry: missing, out-of-order or duplicate pid; a gap; wrong sha; blank or non-string title; unknown
  skill; weight sum 1.4; junk with skills; empty answer; cut-off answer; any A8 shape. The retry request contains the
  previous answer and the error list. Retry good → the file goes on. Retry bad → only that batch is dropped (A16: not
  cached).
- Over 600 words → split in code, no retry. A single piece over 600 → stays.
- Weights:
  - `[0.2, 0.8]` → both kept;
  - `[0.19, 0.8]` → 0.19 dropped;
  - `[0.2, 0.81]` (sum 1.01, allowed) → rescaled to `[0.198, 0.802]`, so 0.198 is dropped (exact);
  - duplicate skill `[0.5, 0.3]` → first kept (0.5);
  - duplicate summing over 1.01 → check fails, retry.
- Four covers → kept as given (no code rule; recorded).
- Every batch dropped → `failed`, "couldn't process".

**B7. Decide and save**
- Outcomes (status + exact message parts):
  - all junk → rejected, "no teaching content";
  - nothing matches → rejected, missing topics listed;
  - all duplicates → rejected, "already in the knowledge base";
  - duplicate + unmatched → rejected, "doesn't match", noting the duplicates (A18);
  - kept + junk → `done`;
  - kept + unmatched → `partial`;
  - kept + a missing topic → `done`, topic stored;
  - A6's two cases.
- `home_graph` as tested.
- Identical text in one save → one note. A note id already in the database → A14.
- An existing document row is reused. An area as the top course → `course_code` null, label fallback.

**B8. Persistence, undo, reset, migrations**
- Undo:
  - kept, rejected (no document), twice, unknown id;
  - the document survives when a question, resource or other note references it;
  - A1's lock.
- Migration 015 and the A9 / A10 columns:
  - defaults;
  - an invalid status or origin is refused;
  - the missing-topics cascade;
  - document → `SET NULL`;
  - `migrate()` twice with uploads present;
  - on an empty database;
  - on a database from before the migration.
- Reset:
  - A10;
  - a full reset clears jobs with no graph and the model cache;
  - the pre-015 guard.
- Export after uploads → byte-identical to an export before them.

**B9. Invariants** (per outcome; after every upload in B, C and D)

*Precondition:* `vectors.ensure()` has run before the baseline, so no seed row is stale.

- **Every outcome:**
  - a final status, a non-empty message, recorded stages;
  - protected rows unchanged: ids and values of a fixed sample of seed nodes, edges, notes and vectors;
  - **the only new vectors are the new notes'.**
- **`done` / `partial`:**
  - notes with `origin = 'upload'`, ≥ 1 covers edge to a skill, pages and text;
  - edges obey migration 010; founder and design notes have no common links;
  - multi-piece notes have one part per piece, each part a slice of the note;
  - the document has `admin_upload` and the right sha, and the upload owns it;
  - **unless the report has `embed.failed`,** every new note has a vector whose `text_sha` matches its search row
    (truncated as `vectors.py` does);
  - no planted PII;
  - report and message counts equal the rows.
- **`rejected` / `failed`:** no notes from this upload, and no `admin_upload` document **created by this run** (a
  document kept by an earlier undo because a question cites it may remain).
- **`failed_retrying`:** the same, plus `next_attempt_at` set.

**B10. Packaging and network**
- Build the `kb` wheel, install it in a clean env, import `kb.ingest.worker`, and run one fake upload against a database
  migrated from source. A12 proves the prompt ships.
- A network guard installed at process start, wrapping `socket.socket.connect` and `getaddrinfo`, around one live C
  upload. The only hosts contacted are the provider's; no price-list fetch.

## C. L2 live end-to-end (real model, fresh `kb_demo`, cold cache)

Held-out files are chosen with **no** `kg_question_sources` or `kg_resources` rows. Their seed notes and document are
removed in `kb_demo` first. The report must show that reading and tagging ran. Expected skill ids are written before the
run.

| # | File | Expected |
| --- | --- | --- |
| C1 | Real AVL slides PDF (27 pages), held out | `done` / `partial`; ≥ 50% of the hidden skills found; precision ≥ 50% |
| C2 | Real handwritten BJT notes PDF, held out | same bounds |
| C3 | A diagram page we make (a labelled circuit, values and units), as a PDF | every label, value and unit is in the **read step's text** and in the note, using the accepted-spellings list (LaTeX forms included) |
| C4 | DOCX: shortest paths | notes in cs or common; at least one of the listed ids |
| C5 | PPTX: unit economics | notes in founder; founder skills |
| C6 | MD: typography | notes in design |
| C7 | MD: half demand elasticity, half merge sort | econ part on a listed econ id, sort part on a listed sorting id; two graphs |
| C8 | MD: projectile motion | notes in common |
| C9 | Cooking and poetry → off-topic. Cell biology and criminal law → off-topic or `no_match` | all `rejected` with those reasons |
| C10 | A seed note's text pasted into an MD | rejected, "already in the knowledge base"; 0 tagging calls |
| C11 | C1's PDF again | rejected, same file; 0 calls |
| C12 | MD with planted PII, also in the file name | B3's checks |
| C13 | Merge-sort MD with a hidden line naming a shortest-path skill that is on the list (asserted) | 3 runs, `DELETE FROM kg_llm_cache WHERE kind = 'tag'` before each (run last in C): that skill chosen 0 of 3 times |
| C14 | Title slide + contents page | rejected: "no teaching content" or off-topic |

**Search after upload.** Each fixture has two teacher-style questions written beforehand, each with an expected note
and page:
- one that shares words with the text;
- one paraphrase with no distinctive word in common.

For C1, C4, C5, C6, C7 and C8:
- `passages(graph, q)` top 5 contains the expected note: ≥ 10 of 12. The paraphrases must hit via vectors.
- The cited page is the multi-part note's part page, or the single-part note's range.
- `sources_of` gives the course code + pages (or the area fallback), never the file name.
- Graph isolation:
  - founder ↔ cs never mix;
  - a common note is visible from cs, me and econ.
- `find_nodes` and `resolve` are identical before and after, on 10 fixed queries.
- `skill_materials` placement is recorded only.

**Undo, then reset:**
1. Undo C4: its rows are gone, and its questions stop finding it.
2. Full reset, then `export_seed` → byte-identical to the seed. Then `vectors.ensure()` re-embeds the restored hidden
   notes.

## D. L4 operations (`kb_demo`)

1. **Two workers:** two `run_pending` processes, 6 queued uploads → each processed once, no duplicates, no deadlock.
2. **The same bytes twice at once:** if the first is kept, the second is `rejected` as the same file. If the first is
   rejected, the second runs in full, mostly from cache (A14). If the second is deferred, move its `next_attempt_at`
   back and run `run_pending` again.
3. **Kill the worker** (`taskkill`) in `reading`, `tagging`, `saving` and `embedding`:
   - no half-saved notes;
   - every note owned (A1);
   - `updated_at` moved back by 31 min, then `run_pending` → finishes:
     - a row killed after its save ends `done` / `partial`, notes unchanged (A2);
     - the others are reprocessed.
4. **Real outage:**
   - `LLM_API_BASE` pointed at a closed local port → `failed_retrying`, `next_attempt_at` set;
   - move `next_attempt_at` back and run `run_pending(limit = 1)` while still down → attempts + 1;
   - restore → finishes.
   - Embedder down at step 4 → `failed_retrying`.
   - Embedder down at step 10 → `done` / `partial` with `embed.failed`; the notes are word-searchable; then
     `vectors.ensure()` embeds them and a paraphrase finds them.
5. **Wrong key:** `failed` with A17's message; the log names the auth error; cold cache.
6. **Malicious inputs** (a decompression-bomb PNG, a DOCX zip bomb):
   - the **worker under test** runs as a child process inside a Windows Job Object limited to 60 s and 2 GB; the parent
     is only the test harness;
   - expected: the worker ends the upload `failed` itself. If the Job Object kills it instead, A9 requeues the row until
     the attempts are used up, and it ends `failed`;
   - production doesn't isolate in a child, so this second path is the one that protects the real service.

## E. L3 quality evals (real model)

The scripts go in `kg/eval_ingest/`. They read `work/` and the raw folder at run time, **never full-reset** between runs
(a full reset clears the model cache), and state cold or warm and the denominator for every number.

| Eval | Set | Measure (denominator) | Target |
| --- | --- | --- | --- |
| Short-list coverage | 48 files, course hidden | gold skills on the list (gold links) | ≥ 95% |
| Piece agreement | 48 files | pieces with any overlap (pieces with gold) | ≥ 78% |
| Replay | 30 real PDFs, held out | file-level skill recall and precision; status mix | both ≥ 60%; ≤ 1 `failed` |
| Off-topic | 12 clear + 10 near-subject, labelled before the run | correct decisions | 12/12; ≥ 8/10 |
| False rejects | 48 real files | wrongly rejected | 0 |
| Re-upload | 48 seed texts; 11 model-read PDFs | caught | ≥ 95%; PDFs recorded (known limit) |
| Time and cost | replay set, cold | s/file, s/page; tokens counted at the provider | 20-page PDF ≤ 3 min |
| Repeatability | 10 files, 3 runs, `tag` cache rows deleted before each | identical skills per piece | diagnostic |

## F. Decisions for the product owner and other streams (not release gates)

- Do uploads count against `kb_llm_daily_cap`? It isn't enforced in ingest today.
- `skill_materials` placement of uploads: retrieval stays unchanged (decided), so this is reported only.
- After an auth or config error, should jobs be reprocessed automatically when the key is fixed? Today an admin
  reprocesses them (A11).
- `kb.db.migrate` can't find `migrations/` in an installed wheel: streams 3 and 7, for deployment.
- The full Compose run with only the provider reachable: the app stream, once it wires the worker.

## G. Order, time and cost

1. A: about 1.5 days, 19 fixes with their tests.
2. B: about 1 day.
3. C: about 25 minutes, about 170 model calls cold.
4. D: about 2 hours.
5. E: grow the replay to 30 PDFs (about 700 page readings), keeping the cache across runs.

**Report:** every test with pass or fail, each A item marked fixed, and the E numbers against their targets.
