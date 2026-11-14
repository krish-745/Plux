# External corpus: scraping methods and run plan · 11 Nov 2026

This is the **how** for the external corpus. `../externalSourcesNewV4.md` (V4, organised by the four fields: entrepreneurship, SDE/AI-ML, core Mechanical, core CSE) says **what** to collect. V4 keeps everything in `../externalSourcesNewV3.md` (V3) and `../ExternalSourcesNew.md` (V1), which still hold the slug lists, per-source notes and licence evidence. This file turns them into steps someone can run source by source. It links to V1/V3/V4 instead of copying them.

**Output:** `~/funda-corpus/` (outside git) containing raw files, extracted text, and one `manifest.jsonl` row per kept file.
**Scope:** every row of V3 §3 (1–44) plus the new V4 rows (run sheet block V4, §5). Sources marked **verify** are not fetched until their check in §10 passes. **link** rows are never fetched. They are entered by hand (§4.I).
**Team decisions, 11 Nov 2026:** (1) the 5 GB image budget is removed, so §9's budget check and §11's limits no longer cap collection; (2) Stack Overflow is skipped (too bulky for its value); the five smaller Stack Exchange sites are kept. Collection scripts: `scripts/corpus/` (see its README); run status: `~/funda-corpus/logs/collection_status-2026-11-11.md`.

---

## 1. Ground rules (apply to every method)

| Rule | Detail | Source |
| --- | --- | --- |
| Honest user agent | `FundaCorpusBot/0.1 (student research)`. No personal names or emails in headers | V1 §8 |
| `robots.txt` | Read it before the first request to a host; obey `Disallow` and `Crawl-delay` | V1 §8 |
| Rate | Max **1 request/second per host** (arXiv API: 1 request every 3 s) | V1 §8, arXiv terms |
| Stop on a block | Any 403 or 429, or a CAPTCHA, stops that host. Log it and tell the data owner. No retries through other IPs | V1 §8 |
| Bulk routes first | Official zip > git repo > data dump > API > PDF > page crawl. Crawl HTML only when nothing else exists | V3 §2 |
| ToS beats licence | LeetCode, HackerRank, GfG, YC, Medium, Substack, Quora: **no requests at all**, not even for titles | V3 §2 rule 1 |
| **Links only when sharing is allowed** | An item we cannot store becomes a **link record** (§4.I) **only if it passes the share check** (§4.I.1): we may point students to it from our platform. If it fails, the item goes to the internal `logs/excluded.jsonl` (never shipped, never shown to students), so nothing disappears without a trace | — |
| Never collect | SWAYAM, anything behind a login, video/audio files (store links only), paid content, user comments on sites with no licence grant | V3 §2 |
| Licence per item | arXiv, Stack Exchange, Wikimedia, LibreTexts, blogs: read and store the licence of **each item** (`licence_scope: "item"`) | V3 §2 rule 2 |
| Raw data outside git | `~/funda-corpus/`. Scripts live in the repo; data never does | V1 §8 |
| Downloads are untrusted | Unpack each download into its own empty folder. Never run scripts or notebooks that come inside a download | — |
| Anonymity | No institute name and no personal paths in manifests, logs or file names (`funda-interiit/docs/anonymity.md`) | — |

---

## 2. Folder layout

```
~/funda-corpus/
  raw/
    mit_ocw/<slug>/              unpacked official zip, filtered
    mit_ocw/video_links.csv      slug, lecture, youtube_url
    <course>/                    cs50_x, fullstackopen, missing_semester, tudelft_<id>, hf_llm_course, nand2tetris
    books/<book>/                one PDF or markdown source per book
    <repo>/                      sparse git clones (one folder per repo)
    <any item folder>/info.md    item-level info file (§7.6)
    <any document>.info.md       document-level info file next to each kept document (§7.6)
    exercises/<source>/<id>.json normalised exercise records (§4.H)
    stackexchange/<site>/posts/<id>.json
    wikimedia/<project>/<book>/<page>.md
    arxiv/  openalex/  pwc/      metadata JSONL + selected PDFs
    taxonomies/onet/  esco/  crosswalk/
  text/<source>/<item_id>/…      extracted plain text / markdown (§7)
  links/<source>.jsonl           link records produced automatically, only if they passed the share check (§4.I)
  logs/excluded.jsonl            items that failed the share check: internal audit only, never shipped
  chunks/<source>.jsonl          embedding-ready chunks (§7.3)
  graph/nodes.csv, edges.csv     knowledge-graph tables (§7.5)
  manifest.jsonl                 one row per kept raw file AND per link record (§8)
  logs/<source>-<date>.log       requests, status codes, skips, blocks
  licences/<source>/             saved copy of each LICENSE / licence page used as evidence
config/link_catalogue.yaml       (in the repo) link records written by hand (§4.I)
config/skills.yaml               (in the repo) controlled skill vocabulary (§7.4)
config/share_rules.yaml          (in the repo) per-host result of the share check (§4.I.1)
```

---

## 3. Methods at a glance

| Code | Method | Tooling (suggested) | Used for |
| --- | --- | --- | --- |
| **A** | Official course zip | `curl`/`requests`, `unzip`, filter script | MIT OCW (~100 courses) |
| **B** | Shallow sparse git clone | `git clone --depth 1 --filter=blob:none --sparse` | Repos, markdown books, course repos, datasets on GitHub |
| **C** | Direct PDF/file download | `curl`/`requests` | OpenStax, open textbooks, specs |
| **D** | Polite page crawl | `requests` + `trafilatura` or `pandoc` (HTML→md), allow-listed paths | Sites with no bulk route |
| **E** | Data dump + streaming filter | `7z`/`py7zr`, `lxml.etree.iterparse`, `mwxml`/`mwparserfromhell` | Stack Exchange, Wikibooks, Wikiversity |
| **F** | Public API | `requests`, `sickle` (OAI-PMH), `huggingface_hub` | arXiv, OpenAlex, MIT Learn, Papers with Code, Wikipedia glossary |
| **G** | Official bulk files | `curl` | O\*NET, ESCO, crosswalk |
| **H** | Exercise normalisation | small parser per source | Exercise banks → one schema |
| **I** | Link records (manual + automatic) | text editor; pipeline writers | Everything we may not store: link-only sites, closed-licence items, videos, blocked or failed items |

---

## 4. Methods in detail

### A. MIT OCW official zips

**Slugs:** V1 §4 (career: P1 and P2), V3 §8.1 (36 core Mech), V3 §9.1 (13 core CS).

1. **Re-verify slugs** (once): page through `https://api.learn.mit.edu/api/v1/courses/?platform=ocw&limit=100&offset=N` and match `course.course_numbers`. The API ignores `q`, so don't use it. Save the catalogue snapshot to `logs/`.
2. **Download:** open `https://ocw.mit.edu/courses/<slug>/download/`, take the "Download course" zip link from that page and fetch it. One zip per course, 1 request/second.
3. **Unpack** into `raw/mit_ocw/<slug>/` (a fresh folder each time).
4. **Keep:** lecture notes, slides, problem sets and solutions, exams and solutions, transcripts, syllabus and calendar (PDF, HTML, txt).
   **Drop:** images, CSS/JS, fonts, video files, and anything marked third-party or "© … used with permission" in the course's resource metadata.
5. **Video links:** read the course's resource metadata or HTML for YouTube URLs and append them to `video_links.csv`. Never download the videos.
6. **Manifest:** one row per kept file. Use `licence_id: CC-BY-NC-SA-4.0`, `status: ship_nc`, `nc: true`, `track: core|career` (V3 §9.4), and personas and skills from the slug table.

**Pilot (Wave 0):** 2.001, 2.051, 2.003SC plus one P1 course (15.390) and one P2 course (6.006). Measure kept MB and extracted text MB per course before scaling up.

### B. Shallow sparse git clones

```
git clone --depth 1 --filter=blob:none --sparse <repo-url> raw/<repo>
git -C raw/<repo> sparse-checkout set <content paths>
git -C raw/<repo> rev-parse HEAD   # store as notes: "commit <sha>"
```

- Always also check out `LICENSE*` and `README*`, and copy the licence file to `licences/<repo>/`.
- **Keep:** markdown, notebooks (as text), quiz JSON, exercises. **Drop:** images, build outputs, `node_modules`, binaries.
- Check each repo's own LICENSE at clone time; forks may differ (V1 §5.7).

| Repo / source | Content paths (sparse) | Licence → status |
| --- | --- | --- |
| `fullstack-hy2020/fullstack-hy2020.github.io` | `src/content/` (English parts) | CC BY-NC-SA 3.0 → ship_nc |
| `progit/progit2` | `book/`, `ch*.asc` | CC BY-NC-SA 3.0 → ship_nc |
| `missing-semester/missing-semester` | `_2020/` (lecture md) | CC BY-NC-SA 4.0 → ship_nc |
| `swcarpentry/{sql-novice-survey, python-novice-inflammation, git-novice, shell-novice}` | `episodes/` | CC BY 4.0 → ship |
| `AllenDowney/ThinkStats`, `AllenDowney/ThinkBayes2` | `chapters/` / `soln/` notebooks | CC BY-NC-SA 4.0 → ship_nc |
| `d2l-ai/d2l-en` | `chapter_*/` (md) | CC BY-SA 4.0 → ship |
| `microsoft/{ML,Data-Science,AI,Web-Dev}-For-Beginners` | lesson folders + `quiz-app/` JSON | MIT → ship |
| `cp-algorithms/cp-algorithms` | `src/` | CC BY-SA 4.0 → ship |
| `jwasham/coding-interview-university`, `yangshun/tech-interview-handbook`, `donnemartin/system-design-primer` | README / `apps/website/contents/` / README + solutions | CC BY-SA 4.0 / MIT / CC BY 4.0 → ship |
| `18F/guides` | content folders | CC0 → ship |
| `distillpub/post--*` (one clone per article) | `public/`, article source | CC BY 4.0 → ship |
| `huggingface/course` | `chapters/en/` | Apache-2.0 → ship |
| GitLab Handbook source repo (on GitLab; confirm path and LICENSE, V3 §12.1) | `content/handbook/product/`, `content/handbook/engineering/`, `content/job-families/product/` | CC BY-SA 4.0 (verify) → ship |
| `openpracticelibrary/openpracticelibrary` | practice pages (md) | CC BY-SA 4.0 (verify, V3 §12.2) → ship |
| `SystemsApproach/book` | chapter sources | CC BY 4.0 → ship |
| `exercism/problem-specifications` | `exercises/` | MIT → ship (→ §4.H) |
| `NUKnightLab/sql-mysteries` | `sql-murder-mystery.db`, walkthrough | text CC BY-SA 4.0, code MIT → ship (→ §4.H) |
| `paperswithcode/paperswithcode-data` (or the HF `pwc-archive` org via F) | JSON exports | CC BY-SA 4.0 → ship |

### C. Direct PDF and file downloads

1. Open the book's official page and take the official PDF (or source zip) link. Never use mirrors.
2. Save the copyright or licence page (HTML → `licences/<book>/`) and record its URL in `licence_verified_url`.
3. Keep the full PDF; extraction happens in §7. End-of-chapter questions go to §4.H.

| Book(s) | Entry point | Status |
| --- | --- | --- |
| OpenStax: Entrepreneurship, Intro to Business 2e, Principles of Management, Principles of Marketing, Principles of Accounting Vol. 1, Introductory Statistics 2e, Intro to Python Programming, University Physics 1–3, Calculus 1–3 | `https://openstax.org/details/books/<book>` | ship (CC BY 4.0); **Calculus = ship_nc**; Accounting and Entrepreneurship: confirm on the copyright page |
| Erickson *Algorithms* | `jeffe.cs.illinois.edu/teaching/algorithms/` | ship |
| *Open Data Structures* | `opendatastructures.org` | ship |
| SICP 2e (MIT Press web edition) | MIT Press content server (V3 §14) | ship (text CC BY-SA 4.0) |
| Nand2Tetris project specs and slides | `nand2tetris.org` | ship_nc |
| *Engineering Statics* (prefer GitHub source via B) | `engineeringstatics.org` | ship_nc |
| Cleynen *Engineering Thermodynamics* | `thermodynamicsbook.com` / Open Textbook Library | ship |
| BCcampus thermo (Yan), Liburdy fluids, Dupen strength of materials, Podut supplement, Ahmari & Kabir lab manual | Open Textbook Library / BCcampus Pressbooks (PDF export) | per book (V3 §8.2) |
| Bonaventure CNP3 (1st edition) | `computer-networking.info` / GitHub | ship (check edition licence, V3 §12.10) |
| *Entrepreneurship and Innovation Toolkit* (Swanson) | Open Textbook Library | ship |

### D. Polite page crawl (only where no bulk route exists)

Shared settings:
- Start URL plus an **allow-listed path prefix**, depth ≤ 3, same host only.
- 1 request/second, `robots.txt` obeyed.
- Skip non-HTML files unless they are in the keep list.
- Convert HTML to markdown with `trafilatura` (main content only) and save `<page>.md` together with the source URL.

| Site | Allow-list | Keep | Status |
| --- | --- | --- | --- |
| CS50 (x, P, SQL, AI, Web) | `cs50.harvard.edu/<course>/<year>/` → `notes/`, `psets/`, `weeks/` | Notes, problem-set specs; licence page URL. Videos: links only | ship_nc |
| US SBA Learning Platform | `sba.gov/sba-learning-platform/…` | SBA-authored text only; skip third-party embeds | ship |
| Scrum Guide 2020 | single page `scrumguides.org/scrum-guide.html` | Full text | ship |
| GOV.UK Service Manual | `gov.uk/service-manual/…` (prefer the GOV.UK Content API `gov.uk/api/content/service-manual/...`) | Guide text | ship (OGL v3) |
| TU Delft OCW | course pages chosen by hand (V3 §12.13) | Lecture notes, exercises; record each course's licence | ship_nc |
| LibreTexts Mechanical bookshelf | the book's pages, after reading its **Detailed Licensing** page | Only pages whose licence is BY / BY-SA / BY-NC / BY-NC-SA; drop ND and "undeclared" pages (V3 §12.12) | per item |
| Project Euler problem text | `projecteuler.net/minimal=<n>` | Problem statement only, no solutions | ship_nc (→ §4.H) |

### E. Data dumps

**Stack Exchange** (V3 §6.1)
1. Use the **April 2024 Internet Archive release** (the last one before the terms changed). Record its exact item name and file dates in `logs/`.
2. Per site: `stats.stackexchange.com.7z`, `datascience…`, `ai…`, `softwareengineering…`, `pm…`. For Stack Overflow, download **only** `stackoverflow.com-Posts.7z` (very large) and stream it.
3. Stream-parse `Posts.xml` with `iterparse`; never load it whole.
   - **Questions:** `PostTypeId=1`, `Score ≥ 5`, and for SO only the tags `sql, python, pandas, algorithm, git, reactjs, node.js`.
   - **Answers:** the accepted answer (`AcceptedAnswerId`), else the top-scored answer.
4. Write `posts/<id>.json` with `title, body_md, tags, score, url, author_display_name, licence_id` (from `ContentLicense`). Join `Users.xml` **only** for the display name needed for attribution; drop the rest of the profile.
5. Drop comments, votes, history and low-score posts.

**Wikimedia** (V3 §5.3)
1. `https://dumps.wikimedia.org/enwikibooks/latest/enwikibooks-latest-pages-articles.xml.bz2` and the `enwikiversity` equivalent.
2. Stream it and keep only pages whose title starts with a chosen book: `Algorithms/`, `Data Structures/`, `SQL…`, `Python Programming/`, `Statistics/`, `Entrepreneurship/` and similar. Fix the list before running.
3. Convert wikitext to markdown (`mwparserfromhell` + `pandoc`), drop "fair use" images, and store the revision ID and licence (CC BY-SA 4.0 for newer revisions, 3.0 for older).
4. **Wikipedia:** do not use the full dump. Fetch a hand-picked glossary list (~100–300 titles) through the MediaWiki API (`action=query&prop=extracts&explaintext`), 1 request/second.

### F. APIs

| API | Call pattern | Filter | Status |
| --- | --- | --- | --- |
| **arXiv** | OAI-PMH `ListRecords`, `metadataPrefix=arXiv` (includes `license`), set `cs` / `stat`, with a date window; or the query API at 1 request / 3 s | Categories cs.LG, stat.ML, cs.CL (+ a few on CS education and entrepreneurship). Prefer surveys and tutorials. Fetch the PDF/LaTeX **only** if the licence is CC BY / BY-SA / CC0 (ship) or BY-NC-SA (ship_nc); otherwise store metadata as a link | per item |
| **OpenAlex** | `https://api.openalex.org/works?filter=concepts.id:<id>,is_oa:true,cited_by_count:>50&per-page=200` (cursor paging) | Build reading lists per skill. Abstracts only from papers whose own licence is ship / ship_nc. **No snapshot.** Check current API key and pricing rules first. Do not put a personal email in the `mailto` parameter | ship (CC0 metadata) |
| **MIT Learn** | `api.learn.mit.edu/api/v1/courses/?platform=ocw` | Slug verification only (§4.A) | — |
| **Papers with Code archive** | `huggingface_hub.snapshot_download` from the `pwc-archive` org (or the GitHub route in B) | Methods, tasks, paper↔code links | ship |

### G. Official bulk taxonomy files

| Source | Where | Keep |
| --- | --- | --- |
| O\*NET database | `onetcenter.org/database.html` → text/CSV zip of the latest release | Skills, Knowledge, Abilities, Task Statements, Technology Skills for 15-1252, 15-2051, 15-2041, 11-1021 (plus any later additions) |
| ESCO | ESCO download portal → CSV, English, latest version | `skills_en.csv`, `occupations_en.csv`, `skillsHierarchy_en.csv`, `occupationSkillRelations_en.csv` |
| ESCO↔O\*NET crosswalk | ESCO site, crosswalk CSV | Whole file |

Record the release version in `notes`. "O\*NET" is a trademark, so use the name for attribution only.

### H. Exercise banks → one schema

Every exercise becomes `raw/exercises/<source>/<id>.json`:

```json
{"id":"ex:exercism:two-fer","source":"exercism","parent_id":"exercism:problem-specifications","doc_type":"exercise","prompt":"…","answer":null,
 "tests":[…],"solution_ref":null,"skills":["python"],"difficulty":"easy",
 "kind":"coding|mcq|numeric|sql|proof|open","source_url":"…","licence_id":"MIT","status":"ship"}
```

| Source | How | Notes |
| --- | --- | --- |
| OCW psets and exams | Split the PDFs from A by problem number (after §7 extraction); link to the solution file in `solution_ref` | ship_nc |
| CS50 psets | From the D crawl, one record per pset spec | ship_nc |
| Exercism | `exercises/<slug>/description.md` + `canonical-data.json` → prompt + tests | ship |
| Project Euler | From the D crawl, problem text only | ship_nc; never publish solutions |
| SQL Murder Mystery | Ship the `.db` file plus one record per challenge step | ship; a ready-made timed SQL task |
| Microsoft quizzes | `quiz-app/` JSON → MCQ records (pre- and post-lecture) | ship |
| Textbook end-of-chapter questions | From the §7 text of OpenStax and the Mech/CS books, split by question number | Licence of the book |
| BMC / Lean Canvas prompts | Write "fill the canvas for your idea" items **only after** the licence check (V3 §12.3) | verify |

### I. Link records (manual + automatic), only when we may share them

A **link record** stores what we know about an item we may not keep: its URL, title, facts and a summary **in our own words**, never the page text. The buddy can still recommend it, and it is still a node in the knowledge graph (§7.5) and an embeddable chunk (§7.3, built from `title + summary_ours`).

**A link record is stored only if it passes the share check (§4.I.1).** Not being allowed to *copy* an item does not mean we may *share* it. The two questions are checked separately.

#### I.1 Share check (every link record, manual or automatic)

| # | Check | Pass | Fail → excluded |
| --- | --- | --- | --- |
| 1 | **Official source** | The URL belongs to the rights holder or the official publisher / platform (author site, university, publisher, official repo or channel) | Mirrors, re-uploads, Scribd / file-sharing copies, unofficial PDFs of copyrighted books, leaked papers or solutions |
| 2 | **Linking is allowed** | The site's terms do not forbid linking. Read `tos_url` once per site and store the clause in `share_basis` | Terms forbid linking, or allow it only with written permission. If they forbid only *deep* links, set `link_target: homepage` and link the home page instead |
| 3 | **Publicly reachable** | Opens without a login or a paywall | Login- or payment-only pages are allowed **only** for well-known platforms the student signs up to themselves (e.g. LeetCode, Coursera), marked `access: login` or `cost: paid`. Never private, invite-only or institutional-login links |
| 4 | **Safe and appropriate** | A normal educational, professional or official page | Spam, malware warnings, tracking or affiliate redirects (strip the tracking parameters and use the clean canonical URL), or content against the PS ethics rules |
| 5 | **Respects what the author asked** | Follows the author's stated wishes (e.g. OSTEP asks people to link to its site, not copy it) | The author asks people not to share or redistribute the link (e.g. "do not share this URL", unlisted or private material) |
| 6 | **How we show it** | A plain hyperlink that opens on the original site in a new tab, with our own summary | No iframes or embedded players (unless the platform offers an official embed and its terms allow it). No copied logos, thumbnails, descriptions or excerpts |

- Every stored link record gets `share_ok: true`, `share_basis` (the rule or clause that allows it, e.g. `"ToS has no restriction on linking; checked 2026-11-11"` or `"official course page, CC BY-NC-SA"`), `access` (`public · login · paid`) and `link_target` (`deep · homepage`).
- An item that fails is written to `logs/excluded.jsonl` with `{url, title, source, failed_check, note, checked_on}`. That file is for our own audit, so we can show why something is missing. It never goes into `links/`, the manifest, chunks, the graph or the Docker image.
- Sites are checked once per host (checks 2 and 6) and once per item (checks 1, 3, 4 and 5). The result per host is cached in `config/share_rules.yaml` (`host, linking_allowed, deep_links_allowed, access, tos_url, clause, checked_on`) so the pipelines apply it automatically.
- The student's browser opens the link; the system itself never fetches it. This keeps the PS rule of no outbound calls except to the LLM.

#### I.2 When a link record is considered

The trigger table below lists the cases where a link record is **considered**. Each one is stored only after it passes I.1. Each trigger and who writes the record:

| Trigger | Example | Written by | Where |
| --- | --- | --- | --- |
| The source is link-only by licence or ToS | LeetCode, HackerRank, GfG, YC, PG, NPTEL, OSTEP, Lienhard, GATE papers, Google SRE, ML blogs (V3 §7, §8.4, §9.3; V1 §6) | hand | `config/link_catalogue.yaml` |
| Video or audio | OCW lectures, CS50 lectures, HF course videos, Stanford CS183B | pipeline (A, D) | `links/<source>.jsonl` (`kind: video`); OCW also keeps `video_links.csv` |
| Item-level licence fails the filter | arXiv papers under BY-NC-ND or the arXiv default licence; OpenAlex works with no open licence | pipeline (F) | `links/arxiv.jsonl`, `links/openalex.jsonl` |
| Page or file excluded inside an allowed source | LibreTexts ND or "undeclared" pages; OCW files marked third-party | pipeline (A, D) | `links/<source>.jsonl` |
| Blog post with no stated licence | Personal blogs (V3 §5.4 step 3) | pipeline (D) or hand | `links/blogs.jsonl` |
| Licence check failed or still pending | freeCodeCamp, BMC/Lean Canvas, Bar-Meir, Mechanics Map, Odin, mooc.fi, *Think Python*, OAPEN, Levin, Watt | hand (Wave 3) | `config/link_catalogue.yaml` |
| Blocked during collection (403, 429, CAPTCHA) | any host | pipeline, `notes: "blocked <date>"` | `links/<source>.jsonl` |
| Allowed but cut for the size budget | Tier-2 content dropped to fit the image | pipeline | `links/<source>.jsonl` |

#### I.3 Record format

**One schema for both files.** The hand-written YAML and the automatic JSONL use the same fields:

```yaml
- link_id: link:leetcode:sql-50          # stable ID (§7.2)
  source: leetcode
  title: LeetCode SQL 50
  url: https://leetcode.com/studyplan/top-sql-50/
  kind: platform                         # platform | course | book | paper | video | article | page | tool
  reason: tos                            # tos | licence | video | item_licence | excluded_page | no_licence | verify_failed | blocked | budget
  parent_id: null                        # e.g. the OCW course or arXiv listing it came from
  field: [sde_aiml]                      # entrepreneurship | sde_aiml | core_mech | core_cse
  personas: [mech_to_tech]
  skills: [sql, interview_prep]          # IDs from config/skills.yaml (§7.4)
  level: intermediate                    # intro | intermediate | advanced
  summary_ours: "Fifty SQL problems from easy to medium; good for timed practice before analytics interviews."
  cost: freemium                         # free | freemium | paid
  licence_id: proprietary
  tos_url: https://leetcode.com/terms
  share_ok: true                         # passed the share check (§4.I.1); false rows are never stored here
  share_basis: "Public study-plan page; ToS restricts scraping and copying, not linking. Checked 2026-11-11"
  access: login                          # public | login | paid
  link_target: deep                      # deep | homepage
  status: link
  last_checked: 2026-11-11
  refresh: manual                        # manual | pipeline
```

- Automatic records may leave `summary_ours` empty at first. A person fills it later, or it comes from metadata we may keep (arXiv and OpenAlex abstracts are **not** used as summaries unless the paper's own licence allows it).
- At the end of every wave, both files are compiled into `manifest.jsonl` rows with `status: link`. The manifest then lists everything we store or may share. Items we may not share stay only in `logs/excluded.jsonl`.
- Hand-written coverage: V3 §7 (all subsections), V3 §8.4, V3 §9.3, V1 §6 (NPTEL with course IDs, YC/PG/Stanford, Steve Blank, Elements of AI, MML, ISLR, Kaggle Learn, Odin, mooc.fi), Semantic Scholar and the GATE ME/CS paper pages (V3 §12.15).

---

## 5. Run sheet (every V3 §3 row, plus the V4 rows)

Waves: **0** pilot · **1** core KB · **2** Q&A, wiki, research · **3** after licence check · **L** link catalogue (manual, in parallel).

| # | Source | Method | Output | Status | Wave | Owner | Progress |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | MIT OCW career courses (V1 §4) | A | `raw/mit_ocw/` | ship_nc | 0 (2 courses) → 1 | | doing (Wave 0 done 2026-11-11) |
| 2 | OpenStax (7 books) | C | `raw/books/openstax-*` | ship | 1 | | todo |
| 3 | CS50 ×5 | D | `raw/cs50_*` | ship_nc | 1 | | todo |
| 4 | Full Stack Open | B | `raw/fullstackopen/` | ship_nc | 1 | | todo |
| 5 | *Pro Git* | B | `raw/progit2/` | ship_nc | 1 | | todo |
| 6 | Missing Semester | B | `raw/missing_semester/` | ship_nc | 1 | | todo |
| 7 | Think Stats / Think Bayes | B | `raw/thinkstats/`, `raw/thinkbayes/` | ship_nc | 1 | | todo |
| 8 | Microsoft "for Beginners" | B | `raw/ms-*-for-beginners/` | ship | 1 | | todo |
| 9 | *Dive into Deep Learning* | B | `raw/d2l/` | ship | 1 | | todo |
| 10 | Erickson; ODS; cp-algorithms | C, C, B | `raw/books/…`, `raw/cp-algorithms/` | ship | 1 | | todo |
| 11 | CIU; Tech Interview Handbook; System Design Primer | B | `raw/<repo>/` | ship | 1 | | todo |
| 12 | Software Carpentry | B | `raw/swc-*/` | ship | 1 | | todo |
| 13 | Exercise banks (V1 §5.8) | H (+B/D) | `raw/exercises/` | ship / ship_nc | 1 | | todo |
| 14 | Open startup textbooks (V1 §5.9) | C | `raw/books/` | ship; OAPEN verify | 1 (Swanson) / 3 (OAPEN) | | todo |
| 15 | US SBA | D | `raw/sba/` | ship | 1 | | todo |
| 16 | Scrum Guide; GOV.UK; 18F | D, D, B | `raw/<source>/` | ship | 1 | | todo |
| 17 | O\*NET, ESCO, crosswalk | G | `raw/taxonomies/` | ship | 1 | | todo |
| 18 | NPTEL | I | link catalogue | link | L | | todo |
| 19 | Other link-only refs (V1 §6) | I | link catalogue | link | L | | todo |
| 20 | GitLab Handbook | B | `raw/gitlab-handbook/` | ship (verify version) | 1 after §10 item 1 | | todo |
| 21 | Open Practice Library | B | `raw/openpracticelibrary/` | ship (verify) | 1 after §10 item 2 | | todo |
| 22 | BMC; Lean Canvas | C | `raw/books/canvases/` | verify | 3 | | blocked |
| 23 | Distill.pub | B | `raw/distill/` | ship | 1 | | todo |
| 24 | HF LLM Course | B | `raw/hf_llm_course/` | ship | 1 | | todo |
| 25 | freeCodeCamp curriculum | B | `raw/freecodecamp/` | verify | 3 | | blocked |
| 26 | Wikibooks, Wikiversity, Wikipedia glossary | E, F | `raw/wikimedia/` | ship | 2 | | todo |
| 27 | Personal blogs with a CC licence | D (or B / RSS) | `raw/blogs/<blog>/` | per blog | 2 | | todo |
| 28 | Stack Exchange | E | `raw/stackexchange/` | ship (flag) | 2 | | todo |
| 29 | arXiv | F | `raw/arxiv/` | per item | 2 | | todo |
| 30 | OpenAlex | F | `raw/openalex/` | ship | 2 | | todo |
| 31 | Papers with Code archive | F / B | `raw/pwc/` | ship | 2 | | todo |
| 32 | Curated link catalogue (V3 §7) | I | link catalogue | link | L | | todo |
| 33 | MIT OCW core Mech (36) | A | `raw/mit_ocw/` | ship_nc | 0 (3 courses) → 1 | | doing (Wave 0 done 2026-11-11) |
| 34 | Open Mech textbooks | C (Statics via B) | `raw/books/` | per book | 1 | | todo |
| 35 | OpenStax University Physics; Calculus | C | `raw/books/` | ship; Calculus ship_nc | 1 | | todo |
| 36 | LibreTexts Mechanical | D (per-page licence) | `raw/libretexts/` | per item | 2 | | todo |
| 37 | TU Delft OCW (Mech) | D | `raw/tudelft_<id>/` | ship_nc (per course) | 2 after §10 item 13 | | todo |
| 38 | Bar-Meir *Basics of Fluid Mechanics* | C | `raw/books/bar-meir/` | verify (GFDL) | 3 | | blocked |
| 39 | Link only for Mech (Lienhard, Åström & Murray, CTMS, NPTEL, GATE ME, Virtual Labs) | I | link catalogue | link | L | | todo |
| 40 | MIT OCW core CS (13) | A | `raw/mit_ocw/` | ship_nc | 1 | | todo |
| 41 | Peterson & Davie; CNP3 | B; C | `raw/books/` | ship | 1 | | todo |
| 42 | SICP 2e | C | `raw/books/sicp/` | ship | 1 | | todo |
| 43 | Nand2Tetris | C | `raw/nand2tetris/` | ship_nc | 1 | | todo |
| 44 | Link only for CS (OSTEP, CMU 15-445, 6.5840, Crafting Interpreters, NPTEL CS, GATE CS) | I | link catalogue | link | L | | todo |
| — | Wave-3 verify list: Odin, mooc.fi, *Think Python*, Levin, Watt, Mechanics Map, DOAJ | per source once cleared, else I | — | verify | 3 | | blocked |

**V4 block (new rows from `../externalSourcesNewV4.md`).** All are link records unless marked verify. Each passes the share check (§4.I.1) before it is stored.

| # | V4 group | Field | Method | Output | Status | Wave | Owner | Progress |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V4-1 | A-N1 Indian schemes and compliance (Seed Fund, DPIIT, SIPP/IP India, MCA, BIRAC) | entrepreneurship | I | link catalogue | link·pending | L | | todo |
| V4-2 | A-N2 Founder networks (Wadhwani, Product Hunt, Indie Hackers) | entrepreneurship | I | link catalogue | link·pending | L | | todo |
| V4-3 | A-N3 Founder tools (YC SAFE, Stripe Atlas, Carta Learn, Sequoia plan) | entrepreneurship | I | link catalogue | link·pending | L | | todo |
| V4-4 | A-N4 Courses (edX, Coursera, SWAYAM/NPTEL pages, e-PG Pathshala) | entrepreneurship | I (e-PG: verify) | link catalogue | link·pending / verify | L / 3 | | todo |
| V4-5 | A-N5 Books (paid links) | entrepreneurship | I | link catalogue | link·pending | L | | todo |
| V4-6 | Saylor business courses | entrepreneurship | D after terms check, else I | `raw/saylor/` | verify | 3 | | blocked |
| V4-7 | B-N1 University ML/DL courses (CS229, CS231n, CS224n, fast.ai, DeepLearning.AI, Andrew Ng) | sde_aiml | I | link catalogue | link·pending | L | | todo |
| V4-8 | Google ML Crash Course | sde_aiml | D if licence allows, else I | `raw/google_mlcc/` | verify | 3 | | blocked |
| V4-9 | B-N2 Video explainers (Karpathy, 3Blue1Brown, StatQuest) | sde_aiml | I | link catalogue | link·pending | L | | todo |
| V4-10 | B-N3 Library docs (Python, pandas, scikit-learn, PyTorch) | sde_aiml | B (docs source repos) if licence allows, else I | `raw/<lib>-docs/` | verify | 3 | | blocked |
| V4-11 | B-N4 DSA practice (Striver A2Z, CSES, USACO Guide, VisuAlgo) | sde_aiml | I | link catalogue | link·pending | L | | todo |
| V4-12 | B-N5 SQL practice (SQLBolt, SQLZoo, PGExercises, Mode, Select Star SQL) | sde_aiml | I | link catalogue | link·pending | L | | todo |
| V4-13 | B-N6 Web and curricula (MDN verify; OSSU, teachyourselfcs) | sde_aiml | B for MDN if licence allows; I for the rest | link catalogue / `raw/mdn/` | link·pending / verify | L / 3 | | todo |
| V4-14 | B-N7 Interviews and careers (Hello Interview, levels.fyi, DDIA) | sde_aiml | I | link catalogue | link·pending | L | | todo |
| V4-15 | B-N8 Cloud learning (AWS, Google Cloud, Microsoft Learn) | sde_aiml | I | link catalogue | link·pending | L | | todo |
| V4-16 | B-N9 SWAYAM / NPTEL pages for P2 | sde_aiml | I | link catalogue | link·pending | L | | todo |
| V4-17 | B-N10 Single posts (Medium, Substack, dev.to, Reddit, HN) | sde_aiml, entrepreneurship | I, one URL at a time | link catalogue | link·pending | L | | todo |
| V4-18 | QuantEcon lectures | sde_aiml | B | `raw/quantecon/` | ship (reconfirm) | 3 | | todo |
| V4-19 | Grinstead & Snell | sde_aiml | C if the GFDL check passes, else I | `raw/books/grinstead-snell/` | verify | 3 | | blocked |
| V4-20 | C-N1 Video explainers (Learn Engineering, The Efficient Engineer) | core_mech | I | link catalogue | link·pending | L | | todo |
| V4-21 | C-N2 Simulation, CAD, CFD (MATLAB/Simulink Onramp, Ansys, SimScale, Fusion, OpenFOAM; FreeCAD verify) | core_mech | I (FreeCAD: D if licence allows) | link catalogue | link·pending / verify | L / 3 | | todo |
| V4-22 | C-N3 DoITPoMS | core_mech | D if licence allows, else I | `raw/doitpoms/` | verify | 3 | | blocked |
| V4-23 | C-N4 SWAYAM / NPTEL Mech pages | core_mech | I | link catalogue | link·pending | L | | todo |
| V4-24 | D-N1 University courses (Berkeley CS61A/B/C, CMU 15-213, Kurose-Ross) | core_cse | I | link catalogue | link·pending | L | | todo |
| V4-25 | D-N2 Practical guides (Beej, *The Linux Command Line*, Use The Index Luke) | core_cse | I | link catalogue | link·pending | L | | todo |
| V4-26 | D-N3 Video lectures (Neso Academy, Abdul Bari, Gate Smashers) | core_cse | I | link catalogue | link·pending | L | | todo |
| V4-27 | D-N4 SWAYAM / NPTEL core CS pages | core_cse | I | link catalogue | link·pending | L | | todo |

Progress values: `todo · doing · done · blocked`. Fill **Owner** with a role or handle, never a name.

---

## 6. Waves and exit checks

| Wave | What | Exit check |
| --- | --- | --- |
| **0: Pilot** | OCW 2.001, 2.051, 2.003SC, 15.390, 6.006. Build the extractor, chunker, link writer, info-file writer (§7.6) and graph export (§7), plus the manifest writer. Seed `config/skills.yaml` | Text yield per course measured. Manifest rows valid against §8. Size estimate for the full OCW set updated |
| **1: Core KB** | All ship / ship_nc rows needed for the PRD scope (B.Tech CSE + ME, personas P1 and P2): OCW, OpenStax, textbooks, repos, exercise banks, taxonomies | ≥100 exercises normalised. Skill tags on every row. QA checks (§9) pass |
| **2: Q&A, wiki, research** | Stack Exchange, Wikimedia, arXiv, OpenAlex, PwC, LibreTexts, TU Delft, CC blogs, filtered to the target skills | Per-item licences recorded. Total extracted text fits the image budget |
| **3: Verify list** | Each source in §10 whose check passed moves to its method; the rest go to the link catalogue **if they pass the share check (§4.I.1)**, else to `logs/excluded.jsonl` | Every verify item is resolved to ship, ship_nc or link |
| **L: Links** | Link catalogue entries, written by hand; `config/share_rules.yaml` filled per host | Every link row has `share_ok: true`, a `share_basis`, a `tos_url` and a summary in our own words |

---

## 7. Processing and structured output (ready for embeddings and a knowledge graph)

Goal: whoever builds the embeddings or the knowledge graph later can do it from files alone. They should never need to re-open a raw PDF or guess where a piece of text came from. Every record has a **stable ID**, a **place in a hierarchy**, **skill tags from one vocabulary**, and **provenance** (URL, licence, page).

### 7.1 Pipeline steps

1. **Text extraction.**
   - PDF: PyMuPDF text layer per page. **Record the page index** of each page. If a page has fewer than ~50 characters, mark the file `needs_ocr: true` and OCR only those pages (`ocrmypdf --skip-text`). Read the PDF outline (`get_toc()`) for chapter and section structure.
   - HTML: `trafilatura` → markdown with headings kept.
   - Notebooks: markdown cells plus code cells as fenced blocks.
   - Output: `text/<source>/<item_id>/<file>.md`.
2. **Cleaning.** Remove running headers, footers and printed page numbers from the text (the page **index** is kept as metadata). Collapse whitespace. Keep headings and math (LaTeX where available).
3. **Dedupe.**
   - sha256 of the raw file: skip exact duplicates across sources **and** against the internal corpus (`POST 2018 Papers/download_summary.csv` already holds sha256).
   - Near-duplicates such as several OCW runs of one course: keep the run named in V1/V3.
   - `text_sha256` per chunk catches the same text arriving via different files.
4. **Hierarchy and order** (§7.2): assign `parent_id`, `doc_type`, `module` and `order` to every document.
5. **Tagging** (§7.4): `skills` (IDs from `config/skills.yaml`), `track: core|career`, `personas`, `level`.
6. **Chunking** (§7.3) → `chunks/<source>.jsonl`.
7. **Graph tables** (§7.5) → `graph/nodes.csv`, `graph/edges.csv`.
8. **Course mapping.** Map OCW numbers to internal course codes through the curriculum PDFs (e.g. 2.051 ↔ the internal heat-transfer course). Store these as `COVERS` edges (§7.5) and in `course_map.csv` (`ext_id, internal_code, relation, evidence, checked_by`).
9. **Info files** (§7.6): write or refresh `info.md` per item and `<file>.info.md` per document from the manifest.

### 7.2 IDs and hierarchy

**ID scheme.** IDs are stable: the same input always gives the same ID, so re-runs don't break links or embeddings.

| Level | ID pattern | Example |
| --- | --- | --- |
| Source | `src:<source>` | `src:mit_ocw` |
| Item (course, book, repo, site) | `<source>:<item_id>` | `mit_ocw:2-051-introduction-to-heat-transfer-fall-2015` |
| Module (lecture, chapter, week, book page) | `<item>/m<NN>` | `mit_ocw:2-051-…/m03` |
| Document (one kept file) | `<item>:<file>` | `mit_ocw:2-051-…:lecture_notes/l3.pdf` |
| Chunk | `<document>#c<NNNN>` | `mit_ocw:2-051-…:lecture_notes/l3.pdf#c0007` |
| Exercise | `ex:<source>:<id>` | `ex:exercism:two-fer` |
| Link record | `link:<source>:<slug>` | `link:leetcode:sql-50` |
| Skill | `<tag>` in records; `skill:<tag>` as a graph node ID | `heat_transfer` → node `skill:heat_transfer` |
| Occupation | `occ:onet:<code>` / `occ:esco:<uri-tail>` | `occ:onet:15-2051.00` |
| Internal course | `course:<CODE>` (normalised, e.g. `ME2101`) | `course:CS2102` |

**How each method fills the hierarchy:**

| Method | Item | Module | Document | `order` from |
| --- | --- | --- | --- | --- |
| A (OCW) | course slug | lecture/session number from the file name or the course calendar | each kept file | calendar order, else lecture number |
| B (repos) | repo | chapter or lesson folder | each md / notebook | folder numbering, else the repo's table of contents |
| C (books) | book | chapter (PDF outline) | the book file; sections become chunk headings | outline order |
| D (crawl) | site or course | page group (week, guide section) | each page | site navigation order |
| E (Stack Exchange) | site | tag | question and its answers as one document | score |
| E (Wikimedia) | book | chapter page | each page | the book's table of contents |
| F (arXiv, OpenAlex) | source | category or concept | paper | citations / date |
| H (exercises) | source | problem set / topic | each exercise record | number |

**`doc_type` values:** `syllabus · lecture_notes · slides · transcript · pset · pset_solution · exam · exam_solution · chapter · lesson · guide · qa · wiki_page · paper · taxonomy · exercise · link`.

### 7.3 Chunk records (embedding-ready)

One line per chunk in `chunks/<source>.jsonl`. No vectors are stored here. Embeddings are computed later with whatever `EMBEDDING_MODEL` the team picks (PS §5, via LiteLLM), so the corpus does not depend on one model.

```json
{"chunk_id":"mit_ocw:2-051-…:lecture_notes/l3.pdf#c0007",
 "doc_id":"mit_ocw:2-051-…:lecture_notes/l3.pdf","item_id":"mit_ocw:2-051-…","module_id":"mit_ocw:2-051-…/m03",
 "source":"mit_ocw","doc_type":"lecture_notes","title":"Introduction to Heat Transfer · Lecture 3",
 "heading_path":["Lecture 3","Conduction","Fourier's law"],"order":7,"page_start":4,"page_end":5,
 "text":"…","n_tokens":512,"lang":"en",
 "skills":["heat_transfer"],"field":["core_mech"],"track":"core","personas":["mech_to_tech"],"level":"intro",
 "url":"https://ocw.mit.edu/courses/2-051-…/","licence_id":"CC-BY-NC-SA-4.0","status":"ship_nc",
 "text_sha256":"…","prev_chunk":"…#c0006","next_chunk":"…#c0008"}
```

Rules:
- Split at headings first, then by size: **300–800 tokens**, with ~50 tokens of overlap only when a section has to be split.
- Never split inside a code block, table, equation or a single exercise.
- Each exercise (§4.H) is **one chunk** with `doc_type: exercise`. Its answer or solution sits in a separate chunk linked by `solution_ref`, so retrieval can show the question without the answer.
- Link records that passed the share check become one short chunk each (`title + summary_ours`, `doc_type: link`), so recommendations can be retrieved too. Excluded items never become chunks or graph nodes.
- `text_sha256` allows incremental re-embedding: only changed chunks are embedded again.

### 7.4 Skill vocabulary (`config/skills.yaml`)

One controlled list, so internal PYQs, external notes, exercises and links all point at the same skill nodes.

```yaml
- id: heat_transfer
  label: Heat transfer
  aliases: [heat and mass transfer, conduction, convection, radiation]
  parent: thermal_sciences
  track: core
  field: [core_mech]
  personas: [mech_to_tech]
  prereqs: [thermodynamics, fluid_mechanics, engineering_maths]
  onet: []                       # O*NET element IDs, once G is in
  esco: []                       # ESCO skill URIs, once G is in
```

- Seed it from the V3 §9.4 tags, the V1 persona skill areas and the V3 §1 skill paths (these give the `prereqs`).
- Map to O\*NET/ESCO once the taxonomy files (G) are in.
- The pipeline **rejects unknown tags**. A new tag must be added to the YAML first.
- Keep 20–30 top-level skills for the PS target, with finer sub-skills under them via `parent`.

### 7.5 Knowledge-graph tables (`graph/`)

Plain CSV, so they load into Neo4j, NetworkX or a SQL database without conversion.

`nodes.csv`: `id, type, label, props_json`

| Node type | Comes from |
| --- | --- |
| `Source`, `Item` (course / book / repo / site), `Module`, `Document` | manifest + §7.2 hierarchy |
| `Exercise` | §4.H |
| `Link` | §4.I |
| `Skill` | `config/skills.yaml` |
| `Occupation` | O\*NET / ESCO (G) |
| `InternalCourse` | internal curriculum (joined later) |
| `Licence` | `licence_id` values |
| `Field` | the four fields: `entrepreneurship`, `sde_aiml`, `core_mech`, `core_cse` |

`edges.csv`: `src, rel, dst, method, confidence, evidence`

| Relation | Meaning | How it is built |
| --- | --- | --- |
| `PART_OF` | Document → Module → Item → Source | rule (hierarchy) |
| `NEXT` | Module → next Module, Document → next Document | rule (`order`) |
| `TEACHES` | Item / Module / Document / Link → Skill | rule from tags; LLM-suggested tags marked `method: llm` |
| `ASSESSES` | Exercise → Skill | rule from tags |
| `SOLUTION_OF` | solution Document → Exercise / pset | rule (file names, `solution_ref`) |
| `PREREQ_OF` | Skill → Skill; Item → Item | `skills.yaml`; prerequisite lines in OCW syllabi (extracted, then checked) |
| `COVERS` | external Item → InternalCourse | `course_map.csv` (checked by hand) |
| `REQUIRES` | Occupation → Skill | O\*NET / ESCO files |
| `RECOMMENDED_FOR` | Item / Link → persona | manifest `personas` |
| `LICENSED_AS` | Document / Link → Licence | manifest |
| `IN_FIELD` | Item / Document / Link / Skill → Field | manifest and info-file `field` |
| `SAME_TOPIC_AS` | Document ↔ Document (e.g. slides ↔ notes) | info-file `related` (rule or LLM, reviewed) |

Every edge records `method` (`rule · manual · llm`), `confidence` (0–1) and `evidence` (file and page, or URL). Rule-built and manual edges come first. LLM-extracted edges are kept separate and only trusted after review. The PS asks for a sound split between LLM and deterministic work, and for traceable data.

### 7.6 Info files (sidecars) for downloaded content

Every downloaded item and every downloaded document gets a small **info file** next to it. It lets a person, or a later embedding or graph job, understand a file without opening the manifest. The manifest stays the machine source of truth. Info files are **generated from the manifest by one writer** (never edited by hand, except for the `summary` and `notes` blocks), so they cannot drift.

**Where they go**

```
raw/mit_ocw/2-051-introduction-to-heat-transfer-fall-2015/
  info.md                                  ← item level (one per course / book / repo / site / dump)
  lecture_notes/l3.pdf
  lecture_notes/l3.pdf.info.md             ← document level (one per kept document file)
  psets/ps2.pdf
  psets/ps2.pdf.info.md
  psets/ps2_sol.pdf
  psets/ps2_sol.pdf.info.md
```

| Level | File | Required for |
| --- | --- | --- |
| Item | `raw/<source>/<item>/info.md` | Every item folder: OCW course, book, repo, crawled site, course, dump subset, taxonomy release |
| Document | `<file>.info.md` next to the file | Every kept **document** file: PDF, PPT/PPTX, DOCX, HTML, MD, TXT, notebook, `.db` |
| None | — | JSON records that already hold their own metadata: Stack Exchange posts, exercise records, link records, arXiv/OpenAlex metadata lines |

**Item-level `info.md`**

```markdown
---
item_id: mit_ocw:2-051-introduction-to-heat-transfer-fall-2015
source: mit_ocw
title: Introduction to Heat Transfer
kind: course                      # course | book | repo | site | dump | taxonomy
field: core_mech                  # entrepreneurship | sde_aiml | core_mech | core_cse (one or more)
personas: [mech_to_tech]
track: core                       # core | career
skills: [heat_transfer]           # IDs from config/skills.yaml
level: intro                      # intro | intermediate | advanced
url: https://ocw.mit.edu/courses/2-051-introduction-to-heat-transfer-fall-2015/
licence_id: CC-BY-NC-SA-4.0
licence_url: https://creativecommons.org/licenses/by-nc-sa/4.0/
status: ship_nc
nc: true
attribution: "MIT OpenCourseWare, 2.051 Introduction to Heat Transfer, Fall 2015. CC BY-NC-SA 4.0."
retrieved_on: 2026-11-11
method: A                         # ScrapMethods §4 method code
version: "zip downloaded 2026-11-11"   # or commit SHA, dump release, API query
file_count: 42
related_internal_courses: []      # e.g. [course:ME3104], filled after course mapping (§7.1 step 8)
---

## Summary
Two to five sentences in our own words: what the item teaches and who it is for.

## Modules (in order)
| order | module_id | title | documents |
| --- | --- | --- | --- |
| 1 | …/m01 | Introduction; conduction basics | l1.pdf, ps1.pdf |

## Prerequisites
Skills and items the learner should know first (from the syllabus).

## Files
| file | doc_type | module | pages | sidecar |
| --- | --- | --- | --- | --- |
| lecture_notes/l3.pdf | lecture_notes | m03 | 12 | l3.pdf.info.md |

## Notes
Anything a person should know (missing lectures, third-party files dropped, OCR needed).
```

**Document-level `<file>.info.md`**

```markdown
---
doc_id: mit_ocw:2-051-introduction-to-heat-transfer-fall-2015:lecture_notes/l3.pdf
item_id: mit_ocw:2-051-introduction-to-heat-transfer-fall-2015
module_id: mit_ocw:2-051-introduction-to-heat-transfer-fall-2015/m03
parent_id: mit_ocw:2-051-introduction-to-heat-transfer-fall-2015/m03
order: 3
doc_type: lecture_notes           # §7.2 list
title: "Lecture 3: Conduction and Fourier's law"
file: lecture_notes/l3.pdf
format: pdf
pages: 12
bytes: 123456
sha256: "…"
needs_ocr: false
text_path: text/mit_ocw/2-051-…/lecture_notes/l3.pdf.md
field: [core_mech]
skills: [heat_transfer]
level: intro
url: https://ocw.mit.edu/courses/2-051-introduction-to-heat-transfer-fall-2015/
licence_id: CC-BY-NC-SA-4.0
status: ship_nc
related:                          # links to other documents (become graph edges)
  - {rel: SOLUTION_OF, doc_id: null}
  - {rel: SAME_TOPIC_AS, doc_id: "…:lecture_slides/s3.pdf"}
summary_by: pending               # pending | llm | human
---

## Summary
Two to four sentences in our own words. Filled after extraction: an LLM may draft it from **our extracted text**, and then `summary_by: llm` until a person checks it.

## Outline
Headings from the document (from the PDF outline or markdown headings), with page numbers.

## Key terms
Five to fifteen terms that appear in the document (used for search and graph entity linking).
```

**Rules**

- The writer creates both files when the manifest row is written (§8). It refreshes the front matter on every run and **keeps** the hand-written `Summary`, `Key terms` and `Notes` sections.
- Front matter must be valid YAML, and its values must equal the manifest row. QA (§9) checks both.
- Summaries are always **in our own words** and generated only from content we are allowed to keep. Never paste long passages from the source.
- The chunker (§7.3) copies `field`, `skills`, `level`, `doc_type` and `module_id` from the sidecar onto every chunk. The graph builder (§7.5) turns `related` entries into edges and `field` values into `IN_FIELD` edges.
- Link records do not get sidecars. Their YAML/JSONL record (§4.I.3) plays the same role.

---

## 8. Manifest (`manifest.jsonl`)

One row per kept raw file **and** per link record (§4.I), written **at download time** (not afterwards). Fields are the union of the V1 §8 and V3 §11 examples, plus the structure fields needed by §7:

| Field | Required | Notes |
| --- | --- | --- |
| `doc_id` | yes | stable ID (§7.2); `link_id` for link rows |
| `source`, `item_id`, `file`, `title`, `url` | yes | `file` is relative to `raw/<source>/`; empty for link rows |
| `parent_id`, `module_id`, `order` | yes | place in the hierarchy (§7.2) |
| `kind` | yes | `course · book · repo · qa · wiki · paper · taxonomy · exercise · platform · video` |
| `doc_type` | yes | §7.2 list |
| `field` | yes | one or more of `entrepreneurship · sde_aiml · core_mech · core_cse` (V4 §1) |
| `track`, `level`, `lang` | yes | `core · career`; `intro · intermediate · advanced`; `en` |
| `personas`, `skills` | yes | arrays; skills are IDs from `config/skills.yaml` |
| `licence_id`, `licence_scope`, `licence_url`, `licence_verified_url` | yes | `licence_scope`: `platform · item` |
| `tos_url` | when a ToS exists | required for every link row |
| `share_ok`, `share_basis`, `access`, `link_target` | link rows | `share_ok` must be `true`; rows that fail are never in the manifest (§4.I.1) |
| `status`, `nc`, `reason` | yes | `ship · ship_nc · link`; `nc` true for NC licences; `reason` is required for link rows (§4.I) |
| `retrieved_on`, `sha256`, `bytes`, `text_path` | yes (files) | none for link rows |
| `info_path` | yes (files) | path of the document's `.info.md` (§7.6); none for JSON records and link rows |
| `needs_ocr`, `notes` | yes | `notes` holds the commit SHA, dump release and API query |

---

## 9. Quality checks (run after every wave)

- [ ] Every file under `raw/` has a manifest row, and every manifest row's file exists.
- [ ] No file on disk has `status: link` or comes from a ToS-restricted host.
- [ ] **Link coverage:** every skipped, blocked, video or failed item in `logs/` is in exactly one place: a link record (`share_ok: true`) or `logs/excluded.jsonl` (with `failed_check`).
- [ ] **Share check:** every link record has `url`, `reason`, `share_ok: true`, `share_basis`, `access`, `link_target` and `tos_url` (if any). Its host is in `config/share_rules.yaml`. No link points to a mirror or file-sharing host, and no link carries tracking parameters.
- [ ] **No leak:** nothing from `logs/excluded.jsonl` appears in `links/`, the manifest, `chunks/`, `graph/` or the Docker image.
- [ ] **Structure:** every manifest row has `doc_id`, `parent_id`, `doc_type` and `order`. Every chunk's `doc_id` exists in the manifest. Chunk IDs are unique.
- [ ] **Vocabulary:** every `skills` value exists in `config/skills.yaml`.
- [ ] **Graph:** every edge endpoint exists in `nodes.csv`. Every edge has `method` and `evidence`. No orphan `Document` nodes (each has a `PART_OF` edge).
- [ ] **Info files:** every item folder has an `info.md` and every kept document has a `<file>.info.md`. Front matter parses as YAML and matches the manifest row. No sidecar exists for a file that was not kept. Every `summary_by: llm` summary is listed for human review.
- [ ] **Field tags:** every manifest row, link record and info file has a valid `field` value.
- [ ] **Re-run stability:** running the pipeline twice on the same input gives the same IDs and the same `text_sha256` values.
- [ ] Every row has `licence_id` and `licence_verified_url`. Item-scope sources have a licence on every item.
- [ ] Per-source file counts and sizes compared with the V3 §3 estimates. Explain any source more than 2× off.
- [ ] Spot-check 5 random files per source: the text is readable, the licence is right, and nothing third-party slipped in.
- [ ] Running total of extracted text plus planned embeddings stays within the Docker image budget (< 5 GB including the app).
- [ ] `logs/` show no ignored 403/429 responses.
- [ ] Anonymity: `grep` the manifest and logs for the institute name, personal paths and emails. There must be none.

---

## 10. Pre-flight checklist (before Wave 1 / Wave 3)

From V1 §9 and V3 §12. Tick each item and record the evidence URL in `licences/`.

- [ ] 1. GitLab Handbook: confirm the licence version in the repo LICENSE
- [ ] 2. Open Practice Library: read the site footer and the repo LICENSE
- [ ] 3. BMC (strategyzer.com) and Lean Canvas (leanstack.com): confirm licences
- [ ] 4. freeCodeCamp: read the curriculum LICENSE; decide ship or link
- [ ] 5. DOAJ data licence; Wikiversity copyright page
- [ ] 6. Pick and record the Stack Exchange dump release (April 2024 Internet Archive)
- [ ] 7. Store the LeetCode, HackerRank, GfG and YC terms URLs in `tos_url`, and record in `config/share_rules.yaml` whether each allows linking and deep linking. Do the same for every other link-only host before its links are stored
- [ ] 8. Ask the organisers: is NonCommercial content OK? Is Stack Exchange content from the April 2024 dump OK? (not blocking)
- [x] 9. Wave 0 pilot: download 2.001, 2.051 and 2.003SC and measure text yield (done 2026-11-11: `logs/wave0_yield-2026-11-11.md`; all 95 V1/V3 OCW slugs verified)
- [ ] 10. Licences of Levin, Watt 2e, Mechanics Map, later CNP3 editions, *Crafting Interpreters*
- [ ] 11. GNU FDL conditions for Bar-Meir
- [ ] 12. LibreTexts: the Detailed Licensing page of each book; drop ND and "undeclared" pages
- [ ] 13. TU Delft OCW: pick Mech courses by hand and record each licence
- [ ] 14. Resolve NPTEL course IDs (core Mech, core CS, P2 career) by hand
- [ ] 15. Official GATE ME and GATE CS past-paper page URLs for recent years
- [ ] 16. (V1) Odin `LICENSE.md`, mooc.fi Python MOOC, OAPEN *Entrepreneurial Strategy*, *Think Python*, OpenStax *Principles of Accounting* and *Entrepreneurship* copyright pages

---

## 11. Size budget (from V3 §3)

| Group | Raw estimate | Notes |
| --- | --- | --- |
| MIT OCW (career + core Mech + core CS) | 2.4–4.2 GB | Measured in Wave 0; text is a small fraction |
| Other courses, textbooks, repos | ~1.5 GB | Mostly text |
| Stack Exchange + Wikimedia | 1.5–5 GB | Streamed; only filtered posts are kept |
| Research + taxonomies | 0.45–0.65 GB | Metadata heavy |
| **Total** | **~5.5–10.5 GB raw → ~0.7–1.3 GB text** | Only text, metadata and embeddings ship in the image, not raw PDFs |
