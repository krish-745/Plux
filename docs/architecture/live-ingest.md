# Live upload: adding a teacher's file to the knowledge graph

Draft by tech-1, first written 2026-11-30, updated 2026-12-01 after testing. For the tech lead to review. Stream 4.

---

## 1. What we are building

A teacher or evaluator opens the admin page and uploads a file, for example a PDF of lecture notes.

Funda then does four things on its own:

1. Reads the file.
2. Cuts it into small pieces.
3. Finds which of our existing skills each piece teaches.
4. Saves those pieces into the knowledge graph, in exactly the same shape as the notes we already have.

If nothing in the file matches any of our skills, the uploader sees: **"We can't support this material."**

Four rules shape the whole design:

- **The uploader doesn't tell us the course.** Funda works out what the file is about.
- **Nobody reviews anything.** Every decision (keep, reject, retry) is made by the system. There is no "a person will look at it" step.
- **It all happens live,** while the app is running, inside our `docker compose` setup.
- **No internet calls except to the AI model** (through LiteLLM). This is a hard rule in the problem statement (PS section 5).

---

## 2. The big idea: reuse what we built

We built the knowledge graph offline with the scripts in `pipeline/`. Those scripts already know how to clean text, cut it into pieces, check the AI's tags and spot repeated notes.

The live upload **uses the same code**, not a copy. We moved the useful functions into the `kb` package, and the offline scripts now import them from there. If the two ever drift apart, the offline tests (`pipeline/test_*.py`) catch it. All 58 of them pass after the move, and the moved chunker gives identical pieces on 48 real files.

| What it does | Was in | Now in |
| --- | --- | --- |
| Removes names, roll numbers and emails | `pipeline/clean.py` → `clean()` | `kb/src/kb/ingest/text.py` |
| Cuts text into pieces | `pipeline/chunk.py` → `pages_of`, `split_notes` | `kb/src/kb/ingest/text.py` |
| Reads PPTX and DOCX locally | `pipeline/import_md.py` | `kb/src/kb/ingest/read.py` |
| Checks the AI's answer | `pipeline/check_groups.py` → `check()` | `kb/src/kb/ingest/tags.py` |
| Tidies tags | `pipeline/link.py` → `links()` | `kb/src/kb/ingest/tags.py` |
| Spots repeated text | `pipeline/dedupe_notes.py` → `grams`, `find_duplicates` | `kb/src/kb/ingest/tags.py` |
| Instructions for the AI | `GROUP_AND_TAG.md` + `TAGGING.md` | `kb/src/kb/ingest/prompts/group_and_tag.md` |

**New libraries:** `pypdfium2` (turns PDF pages into pictures, Apache/BSD licence) and `pillow`. We don't use `pymupdf` here because it is AGPL.

---

## 3. The whole journey at a glance

The cheapest checks come first, so most bad uploads are turned away before any paid AI call.

```mermaid
flowchart TD
    U[Uploader adds a file] --> Q[Saved as a job: queued]
    Q --> H{Same file already saved?}
    H -- yes --> RJ1[Rejected: already in the knowledge base]
    H -- no --> S1[1. Read the file]
    S1 --> S2[2. Remove personal details]
    S2 --> S3[3. Cut into pieces]
    S3 --> E[Embed the pieces]
    E --> G1{Off-topic? best match under 0.45}
    G1 -- yes --> RJ2[Rejected: doesn't match any subject we teach]
    G1 -- no --> G2{Already in the graph? text check}
    G2 -- yes --> RJ1
    G2 -- no --> S4[4. Guess the course: top 3]
    S4 --> S5[5. Short list of skills]
    S5 --> S6[6. AI groups pieces and picks skills]
    S6 --> S7{7. Code checks the answer}
    S7 -- wrong twice --> DB[That batch is dropped, the rest goes on]
    S7 -- ok --> S8{8. Decide what to keep}
    S8 -- nothing usable --> RJ3[Rejected, with the reason]
    S8 -- something usable --> S9[9. Save into the graph, all or nothing]
    S9 --> S10[10. Embed the new notes]
    S10 --> R[Students find it with the same search as today]
```

Two safety rules:

- **Every AI answer is saved** (by call type, prompt version, model and input). If the job restarts, finished work costs nothing. This also makes "same file, same answer" true. The model is **not** repeatable on its own, even at temperature 0 (see section 6).
- **Nothing touches the graph until step 9,** and step 9 is one transaction. Either every note from the file is saved, or none is.

---

## 4. A running example

> A teacher uploads a 12-page PDF about **minimum spanning trees**. They don't say which course it is for.

We follow this file through the steps below.

---

## 5. Step by step

### Before step 1: is it the same file again?

We take the file's fingerprint (sha256). If a document with that fingerprint is already in the graph, from the seed or from an earlier upload that was kept, we reject it straight away: **"This file is already in the knowledge base."** No AI call is made.

### Step 1: Read the file

**Goal:** turn the file into plain text, and remember which page each line came from.

**How:**

- **PDF or image:** each page becomes a picture (`pypdfium2`), and the AI model reads it (a vision call through LiteLLM). One call per page, so we always know the page number. Up to 4 pages are read at the same time.
- **PPTX, DOCX, Markdown or plain text:** the text is already inside the file, so we read it directly. No AI call.

We ask the AI to write headings with `#`, maths in LaTeX, and **a full paragraph for every figure** (what it shows, every label and axis). Offline, Datalab described figures in detail, and our notes and tags depend on that text.

**Result:** text in the same page format Datalab gave us, so step 2 treats it exactly like offline text.

**Limits:** files over 40 pages are refused before any AI call ("split it and upload the parts").

**Tested** (15 real lecture pages compared with our Datalab text):

| Page type | How much of Datalab's text the AI also wrote |
| --- | --- |
| Text-only slides | about 99% |
| Pages with diagrams, figures described in one line | 37% (median) |
| Pages with diagrams, figures described in detail | 68% (median) |

The remaining gap is mostly different wording for the same figure, not missing content. **About 7 seconds per page.**

**Example:** 12 pages, 12 AI calls, about 30 seconds with 4 at a time.

### Step 2: Remove personal details

We run `clean()`, the same function as offline. It removes names, roll numbers, emails, instructor lines and the institute's name.

### Step 3: Cut into pieces

We run `split_notes(pages_of(text))`, the same as offline. It cuts at headings, with at most 600 words per piece. Each piece gets an id (`n1`, `n2`, …), its pages and a title.

**Example:** the 12 pages become 8 pieces.

### Two cheap checks before any chat call

We embed every piece once (`text-embedding-3-large@768`, the same model as the graph). These vectors are used three times: for both checks below and for step 4.

**Off-topic check.** For each piece we find its closest skill across all graphs. If even the best piece in the file is under **0.45** similarity, the file is rejected: **"We can't support this material: it doesn't match any subject we teach."**

| Tested on | Result |
| --- | --- |
| 12 clearly off-topic files (cooking, Roman history, poetry, yoga, a novel chapter…) | 12 of 12 rejected |
| 48 real lecture files | 0 wrongly rejected (the lowest real file scored 0.525) |

**Already in the graph (text check).** For each piece of at least 25 words, we measure how much of its text (4-word sequences) sits inside one existing note. If **70% of the pieces are each at least 80% inside** an existing note, the file is rejected: **"This is already in the knowledge base."**

| Tested on | Result |
| --- | --- |
| 48 files we already have, uploaded again | 46 caught |
| The same 48 files, with their own notes hidden (so they count as new) | 2 flagged; probably the same slides saved twice in our data |
| 18 hand-written files | 0 flagged |

The old check (`find_duplicates`, overlap of whole notes) caught only 6 of 22, because the AI joins pieces differently each time.

### Step 4: Guess the course

**Why:** offline, the folder name told us the course, and the AI only saw that course's skills. Live, there is no folder, and we have about 4,500 skills.

**How:**

1. For each piece, take its **20 closest skills** across all graphs (from the vectors above).
2. Look up each skill's course. Founder and Design have "areas" instead of courses; an area counts as a course.
3. **Voting:** each piece's 10 closest skills vote for their course. The closest gives 1 point, the second 1/2, the third 1/3, down to 1/10.
4. Add up over all pieces and keep the **top 3 courses**.

**Example:**

| Course | Points | Kept? |
| --- | --- | --- |
| Algorithms | 14.2 | yes |
| Data Structures | 6.1 | yes |
| Discrete Maths | 2.0 | yes |
| Operating Systems | 0.3 | no |

**If there are no vectors** (no embedding model set), the same vote runs on word search (`retrieve.find_nodes`), and the off-topic check is skipped.

### Step 5: Short list of skills

The list has two parts:

1. **Every skill of the 3 chosen courses,** grouped by module, **in vote order** (the most likely course first).
2. **Each piece's 20 closest skills,** even from other courses, so a piece that teaches something from another course still finds its skill.

It uses the offline format: `skill_id | name` under course and module headings.

**How we chose 3 courses and 20 skills** (48 real files, course hidden; the full seed gave the same picture):

| Setting | Right skill on the list | List size (median) | AI agrees with our graph |
| --- | --- | --- | --- |
| 1 course + 20 closest | 92% | 110 | 75.5% |
| 2 courses + 20 closest | 95% | 132 | 77.9% |
| **3 courses + 20 closest (chosen)** | **95.5%** | **152** | **76–78%** |
| 3 courses + 10 closest | 94.5% | 124 | 76.0% |
| 5 courses + 20 closest | 97% | 197 | 74.2% |
| Control: the true course given | 80% | 41 | 79.7% |

- 2 and 3 courses are equal within run-to-run noise (about ±2 points). We keep 3 for the slightly better list.
- **More courses makes the AI worse:** a longer list gives it more near-identical skills to confuse.
- Using 5 or 20 voters instead of 10 changed nothing. Keeping courses by "close to the top score" did no better than a fixed 3.

### Step 6: The AI groups the pieces and picks skills

We send the AI the instructions, the short list and the pieces (full text and pages), in batches of 40 pieces.

The AI:

1. joins neighbouring pieces about the same topic (at most 600 words together);
2. gives each group a title;
3. picks 1 to 3 skills the group really teaches, with weights that add up to 1 or less;
4. marks title and contents pages as `junk`, and names any topic no listed skill fits as `missing`.

It answers with one line per group:

```json
{"sha": "…", "pids": ["n2", "n3", "n4"], "title": "Kruskal's method", "covers": [{"skill": "kruskal_mst", "w": 0.8}], "junk": false, "missing": null}
```

**One rule added after testing:** *"The courses are listed from most to least likely. When two skills fit about equally (the same idea under two courses), choose the one under the earlier course."* Our graph has near-twin skills across courses (for example "Centroids of composite shapes" and "Centre of gravity of composite bodies"). Without the rule, 140 of the AI's wrong picks were twins from another course. With it, agreement went from 76% to **79.1%**, as good as when the course is known, and CS went from 73% to 78%.

**Safety:** the file's text is marked as data, not instructions, and the AI has no tools. A hidden instruction in a file can at worst produce wrong tags, and step 7 refuses any skill id that isn't on the list.

**Settings:** temperature 0, and every answer saved, because temperature 0 alone doesn't give the same answer twice.

### Step 7: Code checks the AI's answer

We never trust the AI's answer as it is.

1. **Groups over 600 words are split by code,** into consecutive parts of at most 600 words. Each part keeps the group's skills, with "(part 2)" added to the title. This was about 80% of first-time failures in testing, and asking the AI again just costs another call.
2. **`check()`**, the same checker as offline, then makes sure that:
   - every piece is used exactly once, in order;
   - a junk group has no skills;
   - every group has a title;
   - the weights add up to 1 or less;
   - **every skill is on the short list.**
3. **If anything else is wrong,** we send the AI its mistakes and ask once more.
4. **If it is still wrong, that batch is dropped** and the rest of the file carries on. No person reviews it. If every batch is dropped, the upload ends as `failed`: "We couldn't process this file. Please try again."
5. **Skills with weight under 0.2 are removed.** In testing this raised precision from 62.7% to 64.7% for almost no loss (79.1% → 78.6% agreement). Cutting harder lost too many right skills.

### Step 8: Decide what to keep

For each group:

- `junk` → thrown away;
- no skills → not saved; its `missing` topic is reported;
- **which graph:**
  - all its skills in Common → the note goes into Common;
  - otherwise → the graph of its strongest non-Common skill. CS, ME and Econ notes keep their links to Common skills;
  - links into any other graph are dropped, because the database refuses them (migration 010);
- its text at least 80% inside an existing note → skipped as a duplicate.

Then the whole upload:

| What we found | Status | What the uploader sees |
| --- | --- | --- |
| Everything is junk | `rejected` | "We can't support this material: no teaching content was found in it." |
| Nothing matches a skill | `rejected` | "We can't support this material: it doesn't match any skill we teach. It covers: \<the missing topics\>." |
| Everything is already in the graph | `rejected` | "This is already in the knowledge base." |
| Some groups kept | `partial` | What was saved, the goals it helps, and what was skipped and why |
| Everything kept | `done` | "Saved N notes on M skills: …. Helps: \<goals\>." |

**Missing topics** go to `kg_upload_missing`, one row per topic with its pages. In testing, 48 files produced 156 of them, for example "Environmental Kuznets curve" and "register storage class". This list is what to add to the graph next. We never create skills automatically.

### Step 9: Save into the graph

One transaction writes the same rows `kg/load_pg.py` writes for seed notes:

| Table | What goes in |
| --- | --- |
| `documents` | The file's fingerprint, file name, `bucket = 'admin_upload'`, the top course's code, page count |
| `kg_nodes` | One node per note, `kind = 'note'`, `origin = 'upload'`, its graph |
| `kg_notes` | The note's title, pages and text |
| `kg_edges` | `covers` links from the note to its skills, with weights |
| `kg_note_parts` | For a note joined from several pieces, one row per piece, so citations can point to exact pages |

The note id uses the offline formula: `n_<course>_<first 6 of file hash>_<first 8 of text hash>`.

**Founder and Design uploads also become notes.** Today those graphs only have resources, but the tables allow notes, and search already handles them. In testing, hand-written Founder (customer discovery) and Design (typography) files were tagged with sensible skills ("The Mom Test", "Type scale", "WCAG contrast ratios").

### Step 10: Make it searchable by meaning

An upload adds notes, not skills or topics, so the L1, L2 and L3 rows' text doesn't change, and neither do their embeddings. We call the existing `vectors.embed_missing()`, which embeds only rows with no vector or changed text: in practice, just the new notes.

If embedding fails, the notes are already saved and word search finds them. The next run embeds them.

---

## 6. What the tests told us

All numbers come from the 2026-12-01 runs:
- **48 real files** (778 pieces): cut by the real step 3, course hidden, compared with the tags in our graph;
- **18 hand-written files:** 12 clearly off-topic, 3 borderline, 3 that should match (Founder, Design, CS);
- **15 real PDF pages** for reading;
- **11 real PDFs** read fully by the AI and uploaded again.

The reference tags were themselves made by an AI that knew the course, so "disagrees" doesn't always mean "wrong".

| Question | Answer |
| --- | --- |
| Does the right course make the top 3? | 18 of 22 files. 3 of the 4 misses still had every right skill on the list. |
| How often is the right skill on the list? | 95.5% (98.8% over the whole seed) |
| How often does the AI agree with our graph? | 79.1% with the prefer-first-course rule (control with the course known: 79.7%) |
| By graph | CS 78%, ME 82%, Econ 76% |
| Is the AI repeatable? | **No.** Two runs, same settings: the same skills for only 63% of pieces (92% share at least one). Saving answers fixes this. |
| First-time check failures | about 10% of batches, mostly groups over 600 words (now split by code). After the one retry, 0 to 2 of 48 files still had a failing batch. |
| Outcome on 48 real files | 27 accepted, 19 partly accepted, 2 rejected as already in the graph; 92% of non-junk groups kept |
| Off-topic files | 12 of 12 rejected by the off-topic check (before it existed, poetry got in through "reading comprehension") |
| Time and cost | about 11 s per AI call (40 pieces), about 15k input tokens per file; about 7 s per PDF page |
| **The built worker, end to end** (12 real PDFs read by the AI, each file's own notes hidden first) | 11 saved (6 done, 5 partly); 1 refused for 96 pages. Skills per file match the hidden notes' skills at 60% recall and 59% precision. About 16 s per file with the page readings already saved, plus about 45 s to read 25 pages fresh. |

**Ideas we tested and dropped:**

- **Swapping a skill to its twin in the top course, in code:** no gain over the prompt rule.
- **A "broad skills" rule** (a file that matches only general skills goes to a person): counting how many courses use a skill doesn't flag `reading_comprehension`, the off-topic check already catches those files, and there is no person to send them to.
- **Duplicate check by vectors** (most pieces' closest note comes from one existing file): it caught re-uploads but also flagged 13 to 16 of 48 new files. Files from the same course look alike.
- **Word counts in the prompt** instead of splitting in code: the AI still miscounts.

---

## 7. Finding the material later (retrieval)

**Retrieval code doesn't change** (decided: uploads get no ranking boost).

- **Word search** finds new notes the moment step 9 finishes (`kg_search_rows` is a view, and `kg_notes.tsv` is filled by the database).
- **Meaning search** finds them once step 10 finishes.
- **`passages`** reaches them through their `covers` links, like old notes.
- **Citations** work the same: `cite_pages` reads `kg_note_parts`, and `sources_of` reads `documents`.

**Known side effect, left as it is:** `skill_materials` shows only the top 3 notes for a skill, ties broken by id. A new upload at weight 0.5 would be hidden from that list for about 47% of skills. Search still finds it.

---

## 8. Database changes

One migration, **`kb/migrations/015_uploads.sql`** (014 was taken by generated questions).

**`kg_uploads`:** one row per uploaded file. It holds the file name, fingerprint, **the file's bytes** (so an upload can be processed again without sending it again; no Docker volume needed), status, the message the uploader sees, its graph and document, a report of every step (votes, list size, calls, seconds, tokens), the number of attempts, and timestamps.

| Status | Meaning |
| --- | --- |
| `queued` | waiting to start |
| `reading` | step 1 |
| `matching` | the cheap checks and steps 4–5 |
| `tagging` | steps 6–7 |
| `saving` | step 9 |
| `embedding` | step 10 |
| `done` | fully accepted |
| `partial` | some of it accepted |
| `rejected` | we can't use it (the message says why) |
| `failed` | couldn't be processed: unreadable file, or every batch failed its checks |
| `failed_retrying` | the AI provider is down; the worker tries again (up to 5 attempts). Never shown as "can't support". |

**`kg_upload_missing`:** the topics the AI said we have no skill for, with their pages and the upload they came from.

**`kg_llm_cache`:** every AI answer, by call type, prompt version, model and input hash.

**`kg_nodes.origin` gets a new value, `'upload'`.** The old rule in `005_external.sql` also had to allow it: every migration runs again at each start, so without that change the app would refuse to start once any upload existed. A test now re-runs the migrations after an upload. The new value gives us:

1. **Seed export leaves uploads out** (`kg/load_pg.py`).
2. **Undo is one step:** delete the upload's notes; their links, parts and vectors go automatically; then its document.
3. **Reset gives back exactly the seed** (PS section 6). `load_seed --reset` already deletes each graph's nodes, uploads included. Now it also deletes the upload rows and their documents, and a full reset empties `kg_uploads` and `kg_llm_cache`.

---

## 9. Where the code lives

| File | What it does |
| --- | --- |
| `kb/src/kb/ingest/read.py` | Step 1 (PDF and images through the AI; PPTX, DOCX, MD, TXT locally) |
| `kb/src/kb/ingest/text.py` | Steps 2–3 (moved from `pipeline/`) |
| `kb/src/kb/ingest/locate.py` | The two cheap checks, steps 4–5 |
| `kb/src/kb/ingest/tag.py` | Steps 6–7 |
| `kb/src/kb/ingest/tags.py` | `check`, `links`, `grams`, `find_duplicates` (moved from `pipeline/`) |
| `kb/src/kb/ingest/write.py` | Steps 8–9, undo |
| `kb/src/kb/ingest/model.py` | AI calls through LiteLLM: our own retry (honours `Retry-After`), saved answers |
| `kb/src/kb/ingest/worker.py` | Runs uploads; command line `python -m kb.ingest.worker add <file> \| run \| delete <id>` |
| `kb/src/kb/ingest/prompts/group_and_tag.md` | The AI's instructions |
| `kb/tests/test_ingest.py` | Tests (section 10) |

**For the app (another stream's task):** the upload screen and its API (`POST /admin/uploads`, `GET /admin/uploads/{id}`, `DELETE /admin/uploads/{id}`). These only need to call `worker.submit`, read `kg_uploads`, and call `worker.delete`, with a background loop that calls `worker.run_pending`.

---

## 10. How we know it works

**Code tests** (`kb/tests/test_ingest.py`; fake AI and fake embedder on the full seed):

- groups over 600 words are split, and their tags are kept;
- a skill not on the short list is refused; a batch wrong twice is dropped, never saved;
- weights under 0.2 are dropped; junk has no skills;
- the vote picks the right course on a fixed example;
- the which-graph rules (Common, CS + Common, CS + ME, Founder + Common);
- an upload becomes notes in the right graph, with links, vectors and search rows;
- the same file again is rejected without an AI call;
- an off-topic file is rejected before the AI;
- "nothing matches" reports the missing topics;
- save is all or nothing;
- undo leaves nothing behind;
- a provider outage is retried, never rejected;
- seed export leaves uploads out, and reset removes them.

**The standing eval** (rerun on every prompt or settings change):

| Check | Target | Last result |
| --- | --- | --- |
| Agreement with our graph (48 files, course hidden) | at least 78% | 79.1% |
| Right skill on the short list | at least 95% | 95.5% |
| Off-topic files rejected | all; no real file rejected | 12/12; 0/48 |
| Re-uploads caught (text check) | at least 95% | 46/48 |

To do next: add about 10 off-topic files that sit close to our subjects (biology, law, literature, other engineering fields), and test retrieval after an upload (does `passages` find a held-out file once it is uploaded).

---

## 11. Risks and known limits

- **Privacy (accepted).** In step 1, page pictures go to the AI provider **before** step 2 removes names. A name on a scanned cover page reaches the provider.
- **Re-uploads of seed PDFs can slip past the duplicate check.** If the bytes match, we catch it at once. If the file is a different copy, say re-exported or repaired, the AI's reading wording differs from Datalab's (only 0–53% of pieces matched on 11 such PDFs). One of our own seed PDFs went in again this way in testing. New uploads are all read by the AI, so upload-vs-upload copies are caught.
- **Twin skills.** Precision is about 63% against 83% when the course is known. The prompt rule helps, but the real fix is linking or merging twins in the graph (`same_as`), which affects retrieval. **The tech lead decides.**
- **Notes only.** Exam papers need cutting into questions and answer keys. That needs its own design.

---

## 12. Decisions

**Made (2026-12-01):**

1. Uploads go live as soon as they are processed. No preview, no review.
2. Every upload becomes notes, in every graph (including Founder and Design).
3. Retrieval stays exactly the same. No ranking boost for uploads.
4. The privacy risk in step 1 is accepted.
5. 3 courses + 20 closest skills per piece.
6. Nobody reviews: a batch wrong twice is dropped; a provider outage is retried.

**Still open:**

1. **Twin skills:** link or merge them in the graph? (tech lead)
2. **The upload screen and API:** a task for the app stream's owner.
