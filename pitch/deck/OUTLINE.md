# Plux · Team 5709 · the deck, fully specified

**What this is.** The single source of truth for the 7-minute pitch (plus a 5-minute live demo) and its appendix. Everything needed to build or change the deck without re-researching is here: decisions, the design system, every slide (message, stage text, visual, data and source, script, hand-off, likely questions), the appendix, the known fixes and the open items.

**Deliverables.** `deck/deck.html` and `deck/Plux_5709.pdf`. No PPTX. No motion yet; the team adds motion later.

---

## 0. Where everything is

| Path | What |
|---|---|
| `deck/build/build.py` | Generator: Python → `deck.html`. All slide content lives here. Run `python3 build/build.py` from `deck/` |
| `deck/build/export.sh` | Headless Chrome → `Plux_5709.pdf` (one 1920×1080 page per slide; pdfinfo shows 1440×810 pt, which is correct) |
| `deck/assets/deck.css` | Design system for the deck (tokens, type voices, tiles, bento, tracker, window slot, matrix) |
| `deck/assets/charts.js` | Static SVG chart kit: `hbar`, `line`, `dumbbell`, `cols`, `waffle`. Renders after `document.fonts.ready` |
| `deck/assets/AlloVariable.woff2` | Brand font (OFL). Static cuts also exist in `deck/fonts/` (made for PPTX, now unused) |
| `deck/assets/brand/wordmark.svg`, `mascot.svg` | Transparent `{plux}` wordmark (amber braces) and mascot (cream body, amber tassel), background rects stripped |
| `deck/assets/cards/{skills,chalk,kinds}/` | Creature card art: `skills/` is full-colour clay, `chalk/` is the same creature as a chalk sketch |
| `deck/research/facts.md` | **Every number, traced and tagged** (VERIFIED / REPORT-ONLY / CONFLICT / MISSING), chart-ready series, report-figure verdicts, red flags |
| `deck/research/slide_copy_corpus.md` | 107 Apple + 61 McKinsey verbatim strings with URLs, plus writing rules and measured patterns |
| `deck/research/wins_audit.md` | (being written by an agent) wins the team built that the deck doesn't show yet, ranked, with placement |
| `~/.claude/skills/slide-copy/SKILL.md` | The copy rules every title and line below follows |
| `/tmp/deckwork/sheet.py`, `grid.py` | Contact-sheet helpers for reviewing rendered pages (`pdftoppm -png -r 40 …` then `python3 grid.py <prefix>`) |

Review loop: `python3 build/build.py && ./build/export.sh`, then rasterise pages and look at them. Never call a slide done without looking at its render.

---

## 1. Decisions (locked unless the team says otherwise)

**Format and process**
- HTML + exportable PDF only. 1920×1080. Desktop only: **no phone mockups anywhere.** Product is desktop.
- Main deck = 17 slides for 7:00. Appendix = ~42 slides (A1–A42) for Q&A. The appendix holds every trade-off we cut, so the main deck stays at one message per slide.
- Product screens come from the **real running product**, captured later at 2× and cropped to the region the slide is about. Until then every screen is a sized **window slot** (desktop window chrome + dashed slot + crop note). Never shrink a full screen into a slide; it turns into "a blue blob". Don't use the demo video as a source.

**Style: Apple keynote × McKinsey**
- One message per slide. The action title is that message (McKinsey). The stage shows one visual: a number, a chart, a screen or the mascot (Apple). The speaker says what the slide doesn't.
- Copy follows `slide-copy`: titles are full sentences with a period, ≤ 2 lines (8–17 words); stage text is under seven words; every number has an anchor, a unit and a source line.
- Bento boxes (Apple's iPadOS / iPad environment slides) for snapshot slides: rounded tiles, one fact each, a big numeral and a short caption.
- The WWDC agenda device becomes the **scorecard tracker**: the seven rubric lines in the top-right corner, the current one lit in amber, so judges always know which 15% they're looking at.

**Copy voice (from the team's own Duolingo-derived guide)**
- Lead with the fact, then the warmth. A number beats an adjective. Two short sentences beat one long one.
- Banned: revolutionary, AI-powered, unlock, empower, seamless, leverage, personalised journey. No em dashes in judge-facing text. "The institute", never its name. Synthetic data is labelled synthetic.
- **Dropped:** the line "Chalk, until you prove it." (the team disliked it). The chalk → colour card change stays as a *visual*, never captioned with a slogan.
- **Plux is "Plux", never "her" or "she".** Use "it" when a pronoun is unavoidable. **No mood system** anywhere in the deck or the script.
- Lines the team already owns that we may use: "Your marksheet says what you studied." / "Learn anywhere, prove here." / "Know where you stand." / "Proven means shown, not clicked."

**Design system: Plux's own (prototype/frontend/src/base/base.css, tokens.css)**
- Ground `#1e1e1e`, deep `#171717`, row (tile) `#2b2b2a`, paper `#f4f1ec`, soft paper 72%, faint 48%, line 9%.
- Brand amber `#d8a25e` is the **one accent**: Plux's series in every chart, the lit tracker item, the key word in a title. Pistachio `#bed599` = proven / good (the Board's "lit" colour). Brick `#f0a08c` = failure text only.
- Chart rule (validated with the dataviz skill): Plux = amber, every baseline = warm grey (`#8a8784`, `#5f5d5a`, `#46443f`), and at most one blue `#5a9be6` when a second named series is unavoidable. Direct labels on everything, so colour never carries identity alone. The product's pastels fail the dark-ground lightness/chroma checks, so they're never chart series.
- Type: Allo variable only. Text 420 / ROND 40; labels 640 / ROND 60; display 700 / ROND 60, −0.022 em; hero numerals 800 / ROND 75, −0.045 em, tabular. Sizes at 1920: title 60, sub 28, body/notes 22–28, labels 20–22, source line 17, mid numeral 84, big 128, hero 230–260.
- Layout: margins 112 px side, 84 top, 64 bottom; tile radius 28, gap 18; footer = source line left, `{plux}` + page right.

**The chalkboard (mixed in, as the product does)**
- The Board in the product draws in **chalk ink on slate**: nodes stroked 2 px in chalk cream (`--chalk: #f4f1ea`), edges chalk-soft (55%), guide lines chalk-faint (22%), the proven node lit pistachio, the one marked thing amber. Crisp geometry: true circles and straight lines, app type (not a hand font), answers as soft tiles edged in chalk.
- The deck's grammar: **chalk = mechanism, solid = evidence.** Diagrams (how something works: the graph, the loop, the agent turn, the upload pipeline, the planner) are drawn as chalk line-work on a `board` tile (a slightly darker slate panel). Evidence (numbers, charts) sits on solid tiles.
- Creature cards: the chalk sketch is "not proven yet", the clay colour is "proven". Used as the visual thread for mastery, never captioned with a slogan.

**The mascot is the centre**
- The report pushed Plux into the background. In the deck, **Plux the mascot is the host**, the way the product is mascot-centric (it's in the top bar, onboarding, Today, the Arena, the dock).
- Use the mascot SVG (cap, face window, two eyes, amber tassel) at real scale:
  1. **Title:** mascot + wordmark lockup, large.
  2. **Section openers** (Then / Now / Next): the mascot large on the left, one word on the right.
  3. **Host slides:** on the problem line, the product slide and the closing slide, the mascot sits in the composition as the speaker (bottom-left, 260–340 px), "presenting" the chalk drawing.
  4. **Diagrams:** the mascot is the agent node in the agent slide, and the "reads it" step in the transcript slide.
  5. **Closing:** the mascot sits in the centre tile of the snapshot bento, with the north star beside it.
- The cards still matter fully: they are what Plux helps you earn. Mascot + cards together on the product, mastery and closing slides.
- Optional later: captures of the live avatar from the product (it animates, eyes follow the cursor) at 2× for the title and closing. No moods.

---

## 2. Three ways to tell it (and the pick)

| Spine | How it runs | Strong | Weak |
|---|---|---|---|
| **A. Three students** | Follow N01 (Mech → software), C011 (Econ → quant), S037 (CS → founder) through everything | Most human; "make it relatable" (WWDC18); the demo continues the same students | Engine numbers come from a public dataset, not these three; weaker rubric mapping |
| **B. The scorecard** | The PS rubric in order, each line as baseline → iterations → result | Nothing missed; every algorithm shown as iterations vs baselines | Reads like a report; no tension |
| **C. Then, now, next** | How students plan today → Plux → where it fails and where it goes | Apple arc (what is → what could be); vision lands last | "Now" turns into a feature tour without an inner order |

**Pick: C outside, B inside, A as the thread.** Then → Now → Next is the arc. Inside Now, slides follow the rubric with the scorecard tracker lit. The three students open the talk, return in the adaptation matrix, and hand over to the demo. Plux the mascot hosts throughout. Cards (chalk → colour) are the visual thread for "proof".

### Titles v2: natural voice (SUPERSEDED by research/titles_grounded.md §e, applied in build.py; v2 failed the grounded rules)

Rule from the team: slides must **sound natural, like Apple slides**. McKinsey supplies the *logic* (each title is the takeaway; the titles in order tell the story). Apple supplies the *voice* (short, spoken, something a person would actually say on stage). Test: read the title aloud. If it sounds like a report, rewrite it. Aim for 3–10 words; split into two short beats rather than one long clause; numbers go on the stage, not in the title, unless the number *is* the line.

| # | Title (say it aloud) | Stage carries |
|---|---|---|
| 1 | (lockup only) | mascot + `{plux}` |
| 2 | Three students. Three lives their branch wasn't built for. | 3 chalk cards with branch → goal |
| 3 | 64 of 92 survey respondents dropped a study plan. | waffle 64 / 92 + one quote |
| 4 | They get by on AI chat, YouTube and textbooks. | bars + "None of it knows your institute." with the struck list |
| 5 | Your marksheet says what you studied. Nobody checks what you know. | (the slide is the line) + mascot |
| 6 | One plan. It moves when you prove something. | chalk loop around the mascot + card chalk → colour |
| 7 | Upload your transcript. Plux reads it. You check it. | chalk pipeline + "0 files kept" + "100%" |
| 8 | Built on your institute's own courses. | chalk graph + 4,577 · 88,578 · 17,147 |
| 9 | From 14% to 75% checked. In five days. | the release line + develop / measure / improve |
| 10 | Proven means shown. Not clicked. | 7.1% · 7.5% · **3.3%** + card chalk → clay |
| 11 | We threw out three of our own ideas. | three dumbbells, first idea → what we ship |
| 12 | Every plan follows every rule. | **169/169**, longest solve 1.6 s |
| 13 | Change anything. The plan keeps up. | the 8 × 3 matrix, 21 changed + 3 refused |
| 14 | Plux proposes. Code checks. You decide. | chalk flow with the mascot as the agent + plan-change slot |
| 15 | Fast. Cheap. Same answer every time. | bento: $0.0052 · 3.7 s · same plan · 20/20 · 0 GPUs |
| 16 | Where Plux still slips. | three tiles: fact → number → fix |
| 17 | (north star in the amber tile) Every student knows their next step, and can prove they're getting there. | snapshot bento + mascot + cards |

Read in order: three students → two in three dropped their plan → they get by on chat and YouTube → nobody checks what you know → one plan that moves on proof → it starts from your transcript → built on your institute → checked → proven means shown → we threw out our own ideas → every rule → it keeps up → you decide → fast, cheap, repeatable → where it slips → the north star. That is the pitch.

Appendix titles may stay a little longer (they're read, not presented), but use the same voice: "Goals move. Half of students changed theirs." beats "49 of 92 changed their main goal, 22 of them twice or more."

The older v1 titles below are kept only as the precise claim each slide must support (use them for the speaker's sentence and the source line, not on the slide):
1. (title) · 2. A Mechanical student wants software… · 3. 64 of 92 survey respondents dropped a study plan. · 4. They patch it together… none of it knows the institute. · 5. Your marksheet says what you studied. Nobody checks what you know. · 6. Plux keeps one plan, and changes it only when you prove something. · 7. Onboarding starts from your real transcript… · 8. Every recommendation traces back to the institute's own courses… · 9. We took machine-checked answer keys from 14% to 75% in five days. · 10. A skill counts as proven only after a fresh, unaided check… · 11. We replaced three of our own first ideas after testing them on real students. · 12. Every plan obeys every institute rule… · 13. Across Adobe's 8 test cases, the plan changed 21 times and refused the 3 it should have. · 14. The agent proposes, code checks, and the student decides. · 15. It runs on one laptop, costs half a cent a turn… · 16. Three things Plux still gets wrong… · 17. (snapshot + north star)

---

## 3. The main deck, slide by slide (17 slides, 7:00)

Speakers: **S1** = Speaker 1, **S2** = Speaker 2. Times are cumulative. "Stage" is what the eye lands on. Each slide names the appendix slide that answers its likely questions.

### THEN · 0:00–1:35 · S1

#### 1 · Title · 0:00–0:10
- **Stage:** mascot (300 px) + `{plux}` wordmark (250 px tall), centred on the ground. Under it, soft: "Team 5709 · Adobe · Inter IIT".
- **Say:** "Every student here has asked one question at 2 a.m.: am I actually ready? We built the thing that answers it."
- **Build state:** done; switched to the transparent SVGs. Check the render.

#### 2 · Three students · 0:10–0:32
- **Title:** A Mechanical student wants software. An Economics student wants quant. A CS student wants to found a company.
- **Stage:** three tall tiles, each a **chalk** creature card (koala `search_trees` = N01, dice hedgehog `probability` = C011, rooster `pitching` = S037), a label "N01 · synthetic profile", and "Mechanical → **software**" (destination in amber). S037 reads "CS → founder" so all three labels sit on one line.
- **Mascot:** small, bottom-left of the slide, looking at the three, or skip on this slide (keep it for slide 5).
- **Say:**
  - "Look around this room. Half of us are studying for a life our branch wasn't built for. On our own team: Mechanical to software, CS to founder, Economics to quant."
  - "These three are synthetic profiles. Every detail in them came from someone we interviewed."
- **Source line:** Synthetic profiles from the eval set (169 profiles, all labelled synthetic).
- **Q&A → A7.**

#### 3 · The evidence · 0:32–0:58
- **Title:** 64 of 92 survey respondents dropped a study plan.
- **Stage:** waffle of 92 squares (23 × 4), 64 lit amber; under it the hero "64" with "of 92 students dropped a study plan last semester. 30 of them, twice or more." On the right, one quote: "I'm hoping for the best." with "Third-year student, on placement prep" under it, and a faint line: "Of the 30 we interviewed, 27 had made a plan. 21 dropped it."
- **Say:** "We spoke to 30 students and surveyed 92. Twenty-seven had made a plan. Twenty-one dropped it." Then read the one quote and pause. Don't read the 64 aloud; the waffle says it.
- **Pocket numbers:** 49 of 92 changed their main goal; 58 had no timed practice in three months; 75 study under 10 h a week.
- **Data:** survey Q15 (64 = 34 once + 30 twice or more), REPORT-ONLY but internally consistent; interviews 27 / 21 / 17 VERIFIED (coded JSON).
- **Don't say:** "all 1:1" (not recorded), or anything about a gamified survey (no data exists).
- **Source line:** Source: Team survey, Dec 2026 (n = 92); 30 interviews, coded.
- **Q&A → A1–A6.**

#### 4 · What they use instead · 0:58–1:18
- **Title:** They patch it together from AI chat, YouTube and textbooks. None of it knows the institute.
- **Stage:** ranked bars (all grey, since this is "what is" and Plux isn't on it): AI chat 72, YouTube 63, coding sites 39, textbooks 36, seniors' notes 20, coaching 7 (of 92). On the right, three nested circles: "Your institute" (academic calendar, credit cap), "Your courses" (electives, past papers), "You" (what you know).
- **Say:** "Seventy-two of ninety-two already use an AI chat. It explains forever. It doesn't know your credit cap, your electives or your past papers, and it never checks whether you learned anything."
- **Source line:** Source: Team survey, Dec 2026 (n = 92), students using each tool.

#### 5 · The problem, in one line · 1:18–1:35
- **Title:** none. The slide *is* the line, set at 112 px: "Your marksheet says what you studied." then, in amber, "Nobody checks what you know."
- **Mascot:** enters here for the first time as host: large (≈ 380 px), bottom-right, facing the line. This is the hand-off from "what is" to "what could be".
- **Say:** "That's the problem. Every plan a student makes is built on a guess about what they know. So we built Plux."

### NOW · 1:35–5:55 · scorecard tracker on every slide

#### 6 · The product · 1:35–2:00 · S2 · tracker: Product
- **Title:** Plux keeps one plan, and changes it only when you prove something.
- **Stage (chalk):** on a board tile, the loop **Plan → Do → Prove → Adapt** drawn as four chalk rings around the mascot in the centre; "Prove" ringed in amber. Beside "Prove", one card turning from chalk to clay (`recursion` nautilus: chalk → arrow → colour). To the right, the window slot **Today view** ("Real product, 2×. Crop to the one-next-step card and the week strip.").
- **Say:**
  - "Plux knows two things a chatbot doesn't: your institute, and what you've actually shown you can do."
  - "A skill stays a sketch until you prove it. Then the plan moves." (point at the card)
- **Source line:** Plan → Do → Prove → Adapt compresses the PS's six stages.
- **Numbers on the four-speeds slide (data lead):** every answer 7 in 10 · every proof 9 in 10 · every week 40% · every semester 100% of 169 plans. No pace labels.
- **If judges ask:**
  - 7 in 10 is what we aim for when picking a question, not a test result.
  - 9 in 10 is from past course data, not Plux users. It holds for databases and algebra; programming was about 7 in 10.
  - 40% is the starting split on a normal day (the other 60% is coursework). It changes around exams and for each student.
  - The 169 plans are for synthetic students.

#### 7 · Onboarding reads your transcript · 2:00–2:25 · S2 · tracker: Personalisation · NEW
- **Title:** Onboarding starts from your real transcript: the model reads it, code checks it, and you confirm it.
- **Stage (chalk):** a four-step chalk pipeline across the top: **Upload** (PDF or photo) → **Read** (mascot as the reader: "copies what's printed, never invents a row") → **Check** (every row matched to the planner's own course list; a fuzzy title or a credit mismatch is flagged yellow) → **Confirm** (you approve rows; only confirmed rows are saved). Below: left, window slot **Transcript review** ("Real product, 2×. Crop to the rows table with one yellow-flagged row."); right, two solid stat tiles: "**0** files kept · the upload is read in memory and closed" and "**100%** of fields read on clean PDFs and phone photos · synthetic transcripts".
- **Say:**
  - "Students already have the best evidence of where they stand: their transcript. Upload it, and Plux reads it."
  - "The model only copies what's printed. Our code checks every row against the institute's catalogue, and you confirm before anything is saved. The file itself is never stored."
- **Data:** `prototype/backend/prototype/api/transcript_read.py`, `transcript_routes.py` (VERIFIED in code: 15 MB cap; PDF, JPEG, PNG, WebP, HEIC; consent line "Your transcript goes to the AI model to be read. It is not stored."; low-confidence rows shown yellow; a clean PDF falls back to local text reading if the model can't read images; traces strip grades and names). OCR robustness from `funda-interiit/evals/t205` (made-up transcripts; real receipts weaker, see A15). Model: the configured model through the model door (GPT-5.6 by default per `.env.example`); put the model name in the source line, not the stage.
- **Source line:** transcript_read.py, transcript_routes.py · OCR on synthetic transcripts, evals/t205 · configured model via the model door.
- **Q&A → A15 (OCR conditions), A38 (privacy).**

#### 8 · Data · 2:25–2:48 · S2 · tracker: Data
- **Title:** From a goal to a single skill, every link is weighted and traceable.
- **Stage:** left, a **board tile** (chalk drawing, labelled "an example"): four rows, each one path left to right: a course box with its topic underneath (Data Structures · Hashing, Databases · Joins, Operating Systems · CPU scheduling, Theory of Computation · Regular languages), a short line to its skill chip (Hash maps lit pistachio, SQL joins, Process scheduling, Regular expressions), then a "needs" line into a Goal node ("Software engineer", ringed amber) at thicknesses for weights 1.0 / 0.7 / 0.4 / 0.2, each weight written beside its skill. Right, a second board tile: one real branch of the CS graph drawn as a tree, DSA (L1) → Graphs, Hashing, Trees, then "+10 more" under Trees (L2) → Hash maps, Rolling hash, +1 more (L3), the DSA → Hashing → Hash maps path lit pistachio with arrows; each level carries its total on the left: **29** L1 areas · **473** L2 topics · **4,577** L3 skills.
- **Say:** "We split every course into topics and skills, then tied each goal to the skills it needs, weighted. So 'software job' isn't a vibe. In CS it's 527 heavy links and 187 light ones."
- **Data:** VERIFIED (seed_data/kg). Weights {0.2, 0.4, 0.7, 1.0}; CS counts 187 / 666 / 337 / 527.
- **Source line:** seed_data/kg, 7 graphs · skill names and weights in the drawing are illustrative.
- **Q&A → A9, A10.**

#### 9 · Data quality · 2:48–3:10 · S2 · tracker: Data
- **Title:** We check every answer key and every note before a student sees them.
- **Stage (deck slide 13):** one solid tile, five independent checks out of 21: Correctness · answer key passes an independent check 99.0% (16,973 of 17,147); Coverage · goal skills with practice questions 98.1% (1,727 of 1,760); Grounding · notes cite a real page >99.9% (7,051 of 7,052); Reading · words read right from scanned notes 97.5% (25 pages); Retrieval · right skill found in top 5 90.5% (42 queries). Note line: "Five of 21 tests shown. All 21 are in the appendix." Under 30 seconds.
- **Stage:** one amber line over 62 releases (x: 1, 10, 20, 30, 38, 40, 50, 53, 58, 62; y: 14.2, 29.8, 47.5, 55.3, 60.5, 62.6, 72.0, 73.8, 73.8, 74.5 %), end labelled "74.5%". **No x-axis word "release"** (it collided with the last tick); put "release" in the unit line. Under it, three small tiles: **Develop** (bank grew 7,588 → 17,147), **Measure** (two blind solvers must agree with the key; code recomputes every generated answer), **Improve** (shape failures fell 2,429 → 1,603; disagreements go to a person).
- **Say:** "We didn't trust our own questions. Two blind solvers have to agree with the key, and code recomputes every generated answer. When they disagree on a past paper, a person decides."
- **Don't say:** "6,000 human-reviewed" unless the team exports the local ratings (red flag).
- **Data:** VERIFIED (bank_v1 … bank_v62.json).
- **Source line:** Share of questions with a machine-checked key, by release, 1–6 Dec 2026 · kg/releases/bank_vN.json.
- **Q&A → A11–A13.**

#### 10 · Mastery · 3:10–3:38 · S2 · tracker: Mastery
- **Title:** A skill counts as proven only after a fresh, unaided check. That halves false proofs.
- **Stage:** three columns: "Finished the module" 7.1%, "Old score rule" 7.5% (grey), "Plux proof rule" 3.3% (amber). On the right, the card pair chalk → clay (`evaluating_model` seal), the mascot beside it, and a note: "Proven means two clean passes from two question families, then one fresh question with no hints."
- **Say:** "Finishing a module isn't knowing it. Plux asks for two clean passes from different question families, then one fresh question with no hints. On 1,261 real students, that halves the skills we'd wrongly call proven."
- **Data:** REPORT-ONLY (team experiment report; DBE-KT22 can't be redistributed). The experiment doc has 3.5% / 7.6% in an earlier run; use the report's 3.3 / 7.1 / 7.5 and say "about half".
- **Unit line:** Share of "proven" skills that then failed the next three new questions, % (n = 1,261 students).
- **Source line:** Source: DBE-KT22 public dataset; team experiment report.
- **Q&A → A22, A23.**

#### 11 · Engine iterations · 3:38–4:05 · S1 · tracker: Mastery
- **Title:** We replaced three of our own first ideas after testing them on real students.
- **Stage:** three dumbbells (log loss, lower is better, shared axis 0.40–0.67), each row taking a third of the height: Review schedule 0.645 → **0.551** · Next-question picker 0.440 → **0.428** · Difficulty calibration 0.475 → **0.440**. Legend: grey dot "our first idea", amber dot "what we ship". Three small tiles under it with the story of each.
- **Say:**
  - "In our own simulator, our review ladder beat FSRS. On real data it came last, so it went."
  - "Our old picker had a clever hand-over rule. It fired on 14 of 299,566 answers, so that went too."
- **Careful:** shipped FSRS-7 (0.5508) loses to a flat guess (0.5442) on this dataset. Never say "FSRS-7 predicts recall well". If asked, the honest answer is slide 16 / A18: these students barely forget, and the guard refused weights that switch forgetting off.
- **Source line:** Source: DBE-KT22 (1,261 students); team experiment reports. Log loss on held-out answers.
- **Q&A → A16–A21, A24.**

#### 12 · Personalisation · 4:05–4:28 · S1 · tracker: Personalisation
- **Title:** Every plan obeys every institute rule: 169 of 169 pass the verifier.
- **Stage:** left, the rules as chips (credit cap 28, contact hours 32, prerequisites first, offered this semester, one course per slot, programme core, open-elective slots, no mutual exclusions, your own requests), drawn as chalk lines converging into one node: the octopus card (`scheduling`) with "CP-SAT solver + verifier". Right, hero "**169**/169", then "plans pass every institute rule. Longest solve: 1.6 s." and a faint line: "Ask for something impossible and it names the rule, then offers the nearest valid plan."
- **Say:** "The model never writes a plan. A solver does, with the institute's rulebook as hard constraints. Ask for something impossible and Plux tells you which rule, then gives you the closest plan that works."
- **Data:** VERIFIED (SEMESTER_PLANNER_DIFF.md, macro.py).
- **Source line:** OR-Tools CP-SAT, seed 0 · 169 synthetic students · prototype_1_3/SEMESTER_PLANNER_DIFF.md.
- **Q&A → A25, A26.**

#### 13 · Adaptation · 4:28–4:58 · S2 · tracker: Adaptation
- **Title:** Across Adobe's 8 test cases, the plan changed 21 times and refused the 3 it should have.
- **Stage:** the 8 × 3 matrix. Columns headed by the three clay cards (N01 · Mech → SDE, C011 · Econ → quant, S037 · CS → founder). Rows = Adobe's cases. 21 amber cells, each with the change written in it ("8 → 4 h", "SDE → AI", "Minor joins Sem 4"…); row 8, three outlined cells: "Refused · names the rule".
- **Say:** "Same student, weak quiz: a different week. Goal changes: the semesters swap. Ask it to drop a compulsory course and it says no, and why." Then the bridge: "You'll see three of these live in the demo."
- **Data:** REPORT-ONLY (demo contract §4, API before → after). Don't cite the older 4 pass / 4 blocked run.
- **Source line:** Adobe's 8 evaluation cases × 3 synthetic students · API before → after, demo contract §4.
- **Q&A → A27, A28.**

#### 14 · The agent · 4:58–5:28 · S2 · tracker: Engineering
- **Title:** The agent proposes, code checks, and the student decides.
- **Stage (chalk + solid):** three columns drawn as a chalk flow: **Proposes** (the mascot as the node: "the model: talks, explains, proposes changes through 15 tools; never writes a grade, a credit or a plan") → **Checks** ("the code: planner, rulebook, mastery engine; every number the model writes is checked against the plan") → **Decides** (amber solid tile: "the student: small changes apply with an undo; anything big waits for a yes"). Below, window slot **Plan-change card** ("Real product, 2×. Crop to one change: what moved, why, the cost, Undo.").
- **Say:**
  - "The model talks and proposes. It can't grade, it can't touch credits, and every number it writes is checked against the plan before you see it."
  - "Anything big waits for your yes, and everything can be undone."
- **Data:** VERIFIED: 15 tools (api/plux/tools.py); 3 model calls per free-text plan, at most 1 retry each (doc).
- **Source line:** api/plux/tools.py · docs/LLM_VS_DETERMINISTIC.md.
- **Q&A → A29–A32.**
- **Agentic weight:** this slide plus A29 (one turn, step by step), A30 (the 15 tools), A31 (model vs code), A32 (context and memory), A35 (reliability). If the wins audit finds the deep pass, memory or the figure tool working, they go here or in A29–A32.

#### 15 · Engineering · 5:28–5:55 · S1 · tracker: Engineering · bento
- **Title:** It runs on one laptop, costs half a cent a turn, and gives the same plan every time.
- **Stage (bento, 3 × 2, first tile spans two rows):** **$0.0052** per real agent turn (88 turns, $0.46 total) · **3.7 s** average real turn, p95 7.1 s · **Same** plan, byte for byte, on every re-run · **20/20** side questions answered or declined, then back to the plan; 0 invented · **0** GPUs; one `docker compose up`; Postgres is the only store.
- **Say:** "Engineering is 10% of the score and most of the risk. So we measured what a judge would try: cost, latency, re-runs, and the model wandering off topic."
- **Don't say:** "237 ms" or "184 ms" (fake-model runs). Real turns are 3.7 s.
- **Source line:** evals/tool_rounds (88 real turns) · evals/out/side_questions.json · cost_latency.json.
- **Q&A → A33–A37, A40.**

### NEXT · 5:55–7:00

#### 16 · Where it still breaks · 5:55–6:28 · S1
- **Removed from the main deck.** The limits are in the appendix (A37).
- **Title:** Three things Plux still gets wrong, and what we do about each.
- **Stage:** three tiles, each: a label, a one-line fact in display type, a mid numeral with its anchor, then "Fix ·" in amber at the bottom.
  1. Cold start · "Day one is a guess." · **0.539** picker log loss before any answer, vs 0.540 for chance · Fix: a short placement check before the first plan.
  2. Forgetting · "Some students barely forget." · **0.551** FSRS-7 vs 0.544 for a flat guess on the public set · Fix: the nightly guard refused weights that switch forgetting off.
  3. Transcripts · "Blurry photos break reading." · **27.5%** of fields read right on a heavily blurred photo · Fix: ask for a re-take instead of guessing.
- **Say:** "We'd rather show you this than have you find it."
- **Team decision:** if the guardrail suites (self-harm, injection) are run before the pitch and pass, add them to slide 15; if they fail, one of these three tiles becomes that.

#### 17 · Snapshot + north star · 6:28–7:00 · S2 · bento
- **Stage (4 × 3 bento):** top row **17,147** questions · **75%** answer keys checked, from 14% · **3.3%** false proofs (amber) · **169/169** plans pass every rule. Middle row, one amber tile across all four columns: the **mascot** on the left (≈ 200 px) and the north star: "Every student knows the one next thing to do toward the life they want, and can prove they're getting there." Under it: "North-star measure · readiness gained per student per week." Bottom row **21 + 3** Adobe cases re-planned + rightly refused · **$0.0052** per agent turn · the three clay cards (≈ 170 px each) across two columns.
- **Say:** "We start with our own institute. Then any institute with a rulebook. Let us show you." → demo.
- **Source line:** Every figure on this page appears earlier in the deck, with its source.

---

## 4. Appendix (A1–A42)

Each answers one judge question. Same system, denser; titles are still findings. Built ones are marked ✓.

| # | Question | Content | Built |
|---|---|---|---|
| A1 | How did you research? | 30 interviews: coded themes (plan disrupted 21, timed practice 17, competing goals 13, active recall 13, avoided practice 9, started late 8, foundation gap 7) + findings table (made a plan 27, dropped 21, restarted 17, dropped a tool 22, paid 16 with median ₹475, ≤ 7 days prep 16, offered an intro 18) | ✓ |
| A2 | Survey details | Year 15/33/36/6; programme CS 31, Chem 17, AI&DS 10, ECE 9; goal software 29, AI/ML 19 | ✓ |
| A3 | Do goals change? | 49 changed (27 once, 22 twice+); 61 confidence 4–5; 57 follow interest over grades | ✓ |
| A4 | Electives | easy grading 33 / interest 10 / goal 9; unsure of minor rules 26; not eligible 15 | ✓ |
| A5 | Study time | <10 h 75; ≤ 2 h 25; no mock in 3 months 58; never an online course 72 | ✓ |
| A6 | Quotes | five verbatim, anonymous (the survey summary says "no quotes kept", so say "quotes kept anonymous") | ✓ |
| A7 | Personas | 169 synthetic profiles by goal; goal change 23 (under-represents the survey's 49/92); backlogs 11; outside the 4 programmes 65 | ✓ |
| A8 | KPI tree | North star → proofs that hold · plans kept · plans that fit | ✓ |
| A9 | Graph schema | 6 link kinds; 473 topics in 29 areas | ✓ |
| A10 | Graph size | the 7-graph table | ✓ |
| A11 | Question gates | G1 15,544 / 1,603 · G3 2,449 / 12 · G4 10,334 / 647 | ✓ |
| A12 | Checked by source | generated 99.8% … past papers 9.4% (the honest gap) | ✓ |
| A13 | Quality over time | release table | ✓ |
| A14 | Sources and licences | 321 rows by licence; 60+ open corpora. (Note: `data/sources.csv` in the submission has 509 rows with a different schema; reconcile or say "321 collections") | ✓ |
| A15 | Transcript reading | 10 conditions, bar 85%; add the pipeline steps and real-receipt numbers (items 71% / 50%, prices 93% / 79%) | ✓ (extend) |
| A16 | FSRS-6 vs FSRS-7 | full table with CIs | ✓ |
| A17 | Retention curves | good / one lapse / never reviewed (simulated card, labelled) | ✓ |
| A18 | Nightly refit guard | ≥ 1,000 reviews, 25% held out, min forgetting 0.05, 03:00 IST | ✓ |
| A19 | Picker vs baselines | 8 models | ✓ |
| A20 | Two bugs | the 14-of-299,566 switch; the leak that flipped the ranking | ✓ |
| A21 | Difficulty calibration | 4 methods + log loss by answers per question | ✓ |
| A22 | Proof gate | formula + evidence weights (exam 5.0, project 3.3, exercise 1.8, diagnostic 1.2, tap 0.3, module 0) | ✓ |
| A23 | Mastery simulation | 2.1% [0.6, 4.1] · 90.3% · 7 questions · 6.7% score-only; CodeBench 13.7% vs 37.0% | ✓ |
| A24 | Iteration log | belief → measurement → change (6 rows) | ✓ |
| A25 | Planner rulebook | constraint groups, objective, MUS relaxation, 35 relaxed → OK | ✓ |
| A26 | Planner performance | fold into A25 or show 169/169, median 0.0 s, max 1.6 s | (in A25) |
| A27 | Adobe cases in full | 8 × 3 table with values | ✓ |
| A29 | One agent turn | guard → context → tools → validator → reply (draw in chalk) | ✓ (restyle chalk) |
| A30 | The 15 tools | in 4 groups (read `api/plux/tools.py` L37–88) | to build |
| A31 | Model vs code | two columns | ✓ |
| A32 | Context and memory | context budget per slot (S0 1,200 · S1 250 · S2 800 · S3 600 + 200 · S4 2,000 tokens; 50k target); memory rules | to build |
| A33 | Retrieval | embedding bake-off table; hybrid + RRF k = 30; 2.5 s fallback | ✓ |
| A34 | Graph store | SQL 0.7 ms vs AGE 23.8 ms | ✓ |
| A35 | Reliability | retries, breaker, caps, template fallback | ✓ |
| A36 | Latency | 3.7 / 7.1 / 15.2 s | ✓ |
| A37 | Cost | $0.0052 / turn; $0.00017 / side call; ≤ $2.60 / day at the cap (estimate) | ✓ |
| A38 | Safety and privacy | suites + status; transcript never stored; traces strip grades and names | ✓ (extend privacy) |
| A39 | Voice | STT in the browser, TTS on CPU; WER figures from the speech doc | to build |
| A40 | Stack | compose services | ✓ |
| A41 | Limits | the known-limits table | ✓ |
| A42 | Rollout | now / next / then | ✓ |

Plus whatever the wins audit adds (`research/wins_audit.md`).

---

## 5. Fixes found in the first render review (apply first)

1. Title: use `mascot.svg` + `wordmark.svg` (done in build.py; re-render to confirm no box).
2. Slide 2: S037 label → "CS → founder" (done).
3. Slide 8 graph drawing: the four weight lines merged into one ribbon. Redraw as a chalk board (spec above) in a `GRAPH_SVG` constant. **build.py now references `GRAPH_SVG` and a `board` tile class that don't exist yet: define both before the next build.**
4. Slide 9: drop `xlab` (collides with the "62" tick); mention "release" in the source line.
5. Slide 11: dumbbell rows bunch at the top. In `charts.js` set `rowH = H / n` (no 96 px cap); make dots 12 / 14 px.
6. Slide 17: "14 → 75%" wraps. Use "75%" with the caption "answer keys checked, from 14%"; make the cards 170 px; add the mascot to the amber tile.
7. Appendix stat-only slides (A3, A5, A18, A23, A34, A35, A36, A37): tiles stretch to full height and leave the middle empty. Use a `statrow()` helper: tiles a fixed ~420 px tall, vertically centred, numeral top, caption bottom.
8. CSS to add: `--chalk`, `--chalk-soft`, `--chalk-faint`, `--good`; `.tile.board` (slate `#191918`, chalk-faint inner hairline); chalk SVG classes (`.ck` stroke chalk 2 px, `.ck-soft`, `.ck-faint`, `.ck-lit` pistachio, `.ck-mark` amber).
9. Insert the new slide 7 (transcript) after the product slide; restyle the loop (slide 6), agent (14), planner (12) and A29 as chalk drawings; place the mascot per §1.
10. Every title through the `slide-copy` checklist (period, ≤ 2 lines, one message).
11. Run `funda-interiit/scripts/anonymity-check.sh` on deck.html (no institute name), and grep for em dashes and banned words.

---

## 6. Before the pitch (team asks, from the red flags)

1. **Guardrails:** run the 31-case guard suite and the injection runner against the real model; judges may test it live. Add results to slide 15 or 16 and A38.
2. **Human review:** export the local ratings DB if you want "≈ 6,000 reviewed by people" (the screenshot shows 5,456 / 6,166). Until then the deck says 12,772 machine-checked.
3. **Cost:** a provider-dashboard screenshot for the $24 claim, or leave it out (the deck uses the measured $0.0052 / turn).
4. **Interviews:** say "30 interviews", not "all 1:1".
5. **Consent document:** not signed yet; don't mention it.
6. **Gamified survey:** no data, so it isn't in the deck.
7. **Exam-date revision plan:** built in the API, not wired end to end (0 of 132). Don't demo it as working.
8. **Screens:** capture the real product at 2× for: Today view, transcript review, plan-change card, the Board mid-lesson, the cards shelf, the Plan with the week strip. Crop to the region named in each slot.

---

## 7. Iteration plan (after compaction)

1. Apply §5 fixes 3–9, rebuild, export, review renders slide by slide.
2. Fold in `research/wins_audit.md`: main-deck swaps only if a win beats what it replaces; everything else becomes A-slides.
3. Copy pass with `slide-copy` on all 17 titles and the stage text; read the titles alone in order.
4. Timing pass: read the script aloud against §3's clock; cut words, not slides.
5. Screens: replace slots with real 2× crops as the team sends them.
6. Hand the team: deck.html, Plux_5709.pdf, this outline (the script lives in §3).

## §8 Core-loop corrections (from research/coreloop_evidence.md; these override §3/§4 where they conflict)
- Slide 10 (proof) rebuilt: left = AUC on a later graded test (748 programming students): proof 0.636 · old score 0.571 · "70% after 3" 0.558 · textbook 0.554. Right = badges not holding up: databases 3.3 vs 7.1 · algebra 4.8 vs 14.1 · programming 23.4 vs 37.0. Say "didn't hold up", never "false proofs". 13.7% is retired (wrong).
- Q&A trap: on the programming course's own independent test, "finished the work" scores 14.9% vs our 16.5%. Own it (appendix "What we can't claim yet").
- FSRS-7 0.5508 vs 0.5996 mixes two changes (model + same-day answers); model alone 0.5687. Shipped setup still loses to a flat guess (0.5442) on these students.
- 0.4278 = "after tuning", not what ships. Calibration 0.4398 = fix + retune (fix alone 0.4378; true difficulty 0.4292).
- Simulation: current proof rule catches 93.2% of masters but 6.0% wrong badges vs 1.9% for the old rule. Simulated numbers live on one appendix slide titled "Simulated", never on main slides.
- New appendix slides: warm-up of new-question difficulty, too-fast answers (2.6% flagged; 17.0% vs 70.2% right), what we can't claim yet.

## §9 Build sync (FORK B): main-deck and appendix changes now in build.py (these override §3/§4 where they conflict)
Main deck (21 slides): 1 lockup · 2 **Then** opener (mascot, center) · 3 three students · 4 two in three dropped · 5 patch together · 6 marksheet (mascot as host) · 7 **Now** opener · 8 one plan: chalk loop Plan→Do→Prove→Adapt around the mascot, Prove ringed amber, `cardflip(recursion)` + Today slot · **9 NEW transcript**: chalk pipeline Upload → Read (mascot) → Match (unsure row yellow) → Confirm → Save, "the file is never stored"; `transcript_confirm` slot; 0 files kept; 100% fields read right on clean PDFs and phone photos of made-up transcripts · 10 graph · 11 data quality · 12 proof · 13 replaced our ideas (`swap()` tiles) · 14 planner: chalk rule chips → solver → verifier, 169/169 · 15 Adobe matrix (S037 hours cell stays "8 → 4 h") · 16 agent: chalk flow, mascot = "Plux proposes", code checks (planner / mastery engine / claim check), "You decide"; tile **97/100** false prerequisite claims caught, 1 of 200 good sentences blocked · 17 bento · 18 **Next** opener · 19 still gets wrong · 20 closing (mascot in the amber north-star tile, cards 170 px).

Speaker-script updates (teammate integration guide):
- Slide 8 (one plan): "Plux gives you one next step. Your answers tell it what you're ready for. If you change your goal or lose study time, it works out what fits now."
- Slide 13 (engine): "In practice, Plux aims for a question you have about a seven-in-ten chance of getting right first time. Your answers change the next pick."
- Slide 14 (planner): "The semester solver makes sure your courses fit the institute's rules. Then Plux splits the time left in your week between coursework and your own goal. Around exams, more goes to coursework. When there's room, Goal Sprint gives more time to your goal." Q&A → A42, A43.
- Slide 15 (Adobe cases), notes only: S037 hours 8 → 4 = 480 → 240 planned minutes, 93 → 45 items (run on the core loop, synthetic students; see research/adobe_cases_coreloop.md).
- Q&A short answer: "The semester planner decides which courses fit the rules. The weekly planner gives those courses and your personal goal time on the calendar. It starts with a daily split, adjusts for academic standing and what you've shown in practice, then fits actual study blocks into the hours you have."

Appendix changes: stat-only slides use glass `statrow()` (goals move, <10 h, nightly refit, two bugs, too-fast answers, graph DB, model down (adds 34/88 turns with no model), real turns, cost). Transcript-reading slide now carries the pipeline facts (formats, 15 MB, local PDF text, confirm, never stored). Proof-gate slide now leads with the current rule (80% confidence of 70% success at reference difficulty + two first-try unaided passes from distinct families + one unseen unaided confirm; confirm source: held-back → fresh practice → wait); old evidence-weight chart dropped. Metamorphic slide carries: "The exam-timetable API builds a separate revision plan. The exam-date lever was exercised in 0 of 132 end-to-end cases." Model-vs-code slide redrawn in chalk (mascot behind a chalk wall). "Every decision" table uses old → new swaps.
New appendix: A42 split by week type (60/40, Protect CPI 75/25, Goal Sprint 45/55, exam 80/20) · A43 minutes calculation (60 +6 +10 +2.5 +4 = 82.5%; 198 / 42 target min of 240; synthetic) · A44 proof strengthens / lapses (Advanced proven: 90% sure at hard band + two distinct hard unaided passes, one timed; lapse: review due → first miss → at risk → follow-up; unaided pass keeps proof, second miss → practice) · A45 the 15 tools (attach_figure off in the shipped build) · A46 memory (0.51 → 0.975, held-out 1.00; Forget 0 of 9; 851 vs 2,120 tokens, 25/25 facts) · A47 language and voice (chat EN/Hinglish/Hindi; Hinglish command words; speech English only; read-back confirm) · A48 privacy (gateway redaction, no text in traces, provider collection deny, telemetry off, off-the-record) · A49 admin edit re-plan (343 ms median, p95 436 ms, n = 1,142; goal switch 1.39 s; one log row per edit; measured on the first prototype) · A50 time machine (60 days, 5 personas, up to 5 scenarios, no model calls, tagged Simulated) · A51 mocks, talk rooms, Studio · A52 team process (5,998 commits, 294 tickets, 81 handoffs, 32 insights) · A53 forgetting guard (0.741 → 0.800; 0.513 vs 0.544; 0.023 < 0.05 refused) · A54 history beats cold start · A55 second dataset (Brier −0.0030 [−0.0059, −0.0002], 631 answers, 69 learners) · A56 signals (10.3% → 4.8%, algebra tutor).

## v3 additions: speaker notes for the new slides

**15 · We tested our first ideas on real students’ answers and replaced all three.** Three columns, one click each. Say: "Each of these was our own first idea. We tested it on real students' answers, and each lost." Bars are log loss (how wrong a model is about the next answer), drawn from zero; shorter is better.
- Reviews: the fixed ladder won in our simulator but came last on real data (0.645), so the memory model ships (0.551). That is 15% lower error.
- Next question: an opener with a hand-over was a tie (0.440 vs 0.429). The hand-over fired on 14 of 299,566 answers, so we kept one model.
- Difficulty: a nightly reset erased what each question had learned (0.475). The whole-bank anchor ships (0.440), 7% lower error.

**Bento run (seven slides, after "One machine runs it all…").** One slide per part of the product, then Plux. Every bento has the same outer frame; only the inside changes. Don't read the tiles aloud. Name the hero tile, then one number.
- Personalisation: Today sizes tonight's step to tonight's free time. The transcript is read and then confirmed. On a normal day 40% goes to the goal. When one input changes, the plan moves the right way (97 of 97, 97 of 97, 96 of 96, 132 of 132). Cutting the week from 8 to 4 hours takes 480 min / 29 sessions to 240 min / 21 sessions (synthetic student).
- Mastery: five real card states. The proof rule is two clean passes plus one unseen question done alone. Plux's proof ranks who passes a later test right 64 times in 100; the three other rules shown, 55 to 57. Broken badges fall from 7.1% to 3.3% (databases). Reviews are timed by the memory model.
- Data: 17,147 questions across seven graphs and 4,577 skills. 99.0% of keys (16,973) agree with an independent solver. Notes cite a real page in more than 99.9% of cases (7,051 of 7,052). We asked 92 students in the survey and 30 in interviews. Weak spots are shown openly: learning objectives 0 of 132, reworded copies 7 of 10, edge cases across 2+ profiles 60%.
- Engineering: one laptop and one command, no GPU. ₹0.49 × 88 real turns = ₹43 (measured $0.462, at ₹92.5 to the dollar). The same plan comes out byte for byte. A real turn averages 3.7 s (95% under 7.1 s, slowest 15.2 s).
- Product: Today, Arena, the notebook, and the plan answering Adobe's 8 cases (18 edits applied, 6 refused with the rule named).
- Design: the student approves every change, and one tap undoes it. Voice. One card per skill. Replies say "Not from your notes" when that's true. Distress gets a fixed reply and a helpline, with no model in the loop.
- Plux: one number per area, and the north star in the middle.
- If judges ask: 40% is the normal-day split; 9 in 10 comes from past course data, not Plux users; the 169 plans are synthetic students; 0.636 is a prediction score (chance is 0.50).

**A · One north star, three measures under it.** The star, then three measures: proofs that hold (9 in 10), plans that fit (100% of 169), and plans kept (not measurable until students use it). Under each is the part of Plux that moves it: the proof rule, the planner and its checker, and Today.

**Appendix opener.** The cover again, one beat later. The proven card has gone back to its slot. Use this slide as the jump-off point for Q&A.
