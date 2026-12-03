---
track: 02 knowledge graph (part 2 of 2)
split_from: 02_knowledge_graph.md (split by the integrator for the 40 KB doc limit; no content changed)
---

# Knowledge graph track, part 2: question library, levels, citations, decisions

## 5. Question library: grow it without losing the deterministic loop

### 5.1 The rule that keeps the loop deterministic

The live loop picks questions only from a **frozen, versioned bank release** (`bank v3`, for example). A release is built offline, checked, and loaded with `build.py --load`. Given the same student state and the same bank version, the loop picks the same question. Every answer row already stores the item and scale version (`p2_answer_log` in prototype 2), so this fits.

Questions the Professor writes during a conversation are allowed for **practice and explanation only**. They are logged with `source = live`, they move the ability estimate with a low weight, and **they never prove a unit or change a level**. If a live question passes the checks in 5.3 and students answer it well, the next release can promote it into the bank.

### 5.2 Five ways to add questions, in order of trust

| Tier | What | Answer comes from | Where it helps |
| --- | --- | --- | --- |
| Q1 | Past papers, tutorials, assignments | A model solves it, then checks G3 and G4 confirm | ME and Econ: 2,214 department questions waiting for an answer key (*computed*) |
| Q2 | **Parametric variants** of a numeric or code question: the same structure with new numbers, answer computed by code | Code, not a model | Turns one good past-paper numeric into 5 to 10 clean variants. The isomorphic-bank literature pairs the model with code because models get numbers wrong (arXiv 2602.05114) |
| Q3 | Derived from one note or one licensed resource (today's `derived`) | Model, grounded in the cited chunk | Empty units that have notes |
| Q4 | Scenario and rubric tasks for Founder and Designer: "Here is a pricing page. Which metric would you track first?", or "Critique this screen against three of the laws of UX" | Historical model-rubric proposal. E8 replaces it with fixed code marking and feedback after scoring (`04e` §9) | The 0-question goals |
| Q5 | Live, during a conversation | Model | Practice only, never proof |

**Targets per practice unit** [untested, set from the PS depth target and the 5-question floor]: 5 or more gradable questions, at least 1 per difficulty band, at least 2 auto-gradable. For the SDE and AI goal-needed units in CSE that means about 1,500 to 2,500 new or newly keyed questions, mostly Q1 and Q2. That is affordable offline on the low-effort model.

### 5.3 How to know a question is right: nine checks

Published pipelines stack a model judge, a code check where the answer can be computed, and a human sample. Studies of raw model-written questions report that many need fixing or rejecting, and that teachers still have to check them (for example arXiv 2507.05629 on data-science quizzes; a search summary put the usable share near a third, but the abstract does not give that figure, so treat it as unconfirmed). So **plan for a rejection rate near half and measure our own on a pilot** [untested].

| Check | What it catches | How | Runs on |
| --- | --- | --- | --- |
| G1 Shape | Missing options, two keys on an MCQ, bad format | `build.py` schema rules (some already exist) | All |
| G2 Grounding | Questions on things the source never says | The question cites a note chunk or resource; an entailment check passes | Q3, Q4 |
| G3 Two blind solves | Wrong keys | Two different models (for example Luna and Terra at low effort) solve without seeing the key; both must match the key | Q1, Q3 |
| G4 Code check | Wrong numbers, broken code | SymPy for numeric and symbolic answers; unit tests for code. Runs in the sandbox, offline | Q1, Q2 numeric and code |
| G5 One right answer | Ambiguous MCQs | The judge scores every option; the key must beat the next option by a clear margin and win again on a second pass (the scoring idea from a COLING 2025 MCQ paper, read from a summary only) | MCQ, MSQ |
| G6 Not a duplicate | Near-copies, the "repeats in substance" problem | Text and embedding similarity against the unit's bank | All |
| G7 Model examinees | Difficulty and discrimination before any student sees it | Run the declared models (Luna, Terra and Sol at no, low and medium effort: 9 "examinees") on every item. Items that all 9 get right are easy; items only Sol at medium gets are hard; items where weaker models beat stronger ones are suspect. A 2026 study found small-model examinee scores correlate with real student results at up to 0.59 (arXiv 2602.05114, from a summary only) | All |
| G8 Human sample | Everything the machines share as a blind spot | A stratified sample per release goes to a reviewer in the admin page; the release fails if the sample's error rate is over a set bar [untested: start at 10% sampled, 3% error bar] | All |
| G9 After launch | Items that behave badly with real students | Classical item analysis: share correct, point-biserial, discrimination. Quarantine an item with negative discrimination, or with 2 or more "this is wrong" reports from students | Live bank |

### 5.4 How good are the keys we already have? (measured, 2026-11-19)

**Method.** A random sample of 715 of the 3,416 questions that have an answer key (21%), stratified by department, question type and source, with at least 12 per group. Every item went through two passes:
1. **Haiku**, blind: solve from the question alone, then compare with the stored key. 75 items were flagged.
2. **Sonnet** re-solved all 75 flagged items, plus 100 random items Haiku had passed, with Python available for arithmetic and code.

Sonnet's verdict is final. For items Haiku passed and Sonnet did not see, the rate from the 100-item audit is applied. Rates are weighted back to the full bank. Brackets are 95% Wilson intervals. The sample, the protocol and every verdict (ids only, no question text) are in `docs/prd_v2/research/02_answer_keys/`.

**Results**

| Group | Sample | Bank size | Not usable as is | Key wrong or incomplete | Ambiguous | Needs a missing figure or earlier part, or broken |
| --- | --- | --- | --- | --- | --- | --- |
| **All keyed questions** | 715 | 3,416 | **9.3%** [7–12%] | **0.9%** [0–2%] | 2.2% | 6.2% |
| CS | 435 | 2,286 | 7.3% [5–10%] | 1.1% | 2.6% | 3.5% |
| First-year engineering (EE, ME, graphics) | 112 | 559 | **22.2%** [15–31%] | 0.9% | 1.6% | **19.7%** |
| Maths | 67 | 258 | 5.7% [2–14%] | 0% | 0.8% | 4.9% |
| Physics and Chemistry | 64 | 257 | 4.0% [1–12%] | 0% | 0.8% | 3.2% |
| Humanities | 37 | 56 | 4.7% [1–17%] | 0% | 4.1% | 0.7% |
| Objective (MCQ, MSQ) | 344 | 1,610 | 5.2% [3–8%] | 0.6% | 2.5% | 2.1% |
| Numeric | 160 | 740 | 11.9% [8–18%] | 0.7% | 1.4% | 9.8% |
| Open (short, long, proof, code) | 211 | 1,066 | 13.8% [10–19%] | 1.5% | 2.4% | 10.0% |
| Past papers, tutorials, assignments | 387 | 1,781 | **14.9%** [12–19%] | 1.2% | 2.6% | 11.1% |
| Model-written from notes (`derived`) | 328 | 1,635 | **3.3%** [2–6%] | 0.6% | 1.8% | 0.8% |
| Past-paper numeric | 69 | 305 | **24.7%** [16–36%] | 1.7% | 0.5% | **22.5%** |

**What this says**

1. **Wrong keys are rare (about 1 in 100).** Only 6 of 715 sampled keys were wrong or incomplete. One was a model-written MCQ on transistor doping with the wrong option keyed. One past-paper answer used a value from an unseen figure that contradicts the question text. One key left out a fix the question asked for.
2. **The real problem is questions that can't be answered from their text: about 1 in 16 overall, and 1 in 5 past-paper numerics.** Of the 33 such items Sonnet confirmed, 25 depend on a figure, diagram or circuit that OCR dropped, and 6 depend on an earlier part of the same question. The keys were written as if the figure existed, so they look right and still cannot be used.
3. **Past papers are less clean than generated questions (15% against 3%).** This turns the usual worry upside down. Our `derived` questions were written from one note, in one sitting, so they are self-contained. Past papers carry the exam's figures and multi-part structure.
4. **Haiku is a noisy first filter.** 24 of the 75 items it flagged were fine (it over-reads ambiguity). Of the 100 items it passed, Sonnet disagreed on 2. That is the lower bound on what a single cheap checker misses.

**Limits.** Both checkers are models, and the keys were written by a model, so errors they share can hide. No person has checked any of this. A 50-item hand check (G8) would put a real number on that blind spot. Code questions were checked by reading, mostly not by running.

**What to change**
- **Add a `needs_figure` flag**, set by a check at build time (the question mentions "figure", "shown", "circuit below" or "part (a)", and has no image), and keep those items out of proof until the figure is attached. Figures can be cropped from the source PDFs and stored locally, which is no outbound call.
- **Join multi-part questions back to their stem** before any part is served. Today 6 of 33 failures are "earlier part missing".
- **Raise G3 (two blind solves) from a nice-to-have to the release gate for past papers.** In this sample it caught every confirmed wrong key.
- **Applied to the whole bank,** this suggests roughly 300 questions to quarantine or repair [estimate from the sample rate], and about 30 wrong keys to fix.

**Anonymity finding.** One stored solution spells out the institute's original course code (as ASCII bytes in a hex dump), so some solutions were generated from text before the course codes were replaced by aliases. The seeds are gzip files, and `build.py`'s code check does not look inside them. A scan of the tracked seeds finds 15 lines with code-shaped strings, most of them likely harmless. The owner of `kg/` should run the anonymity check on the decompressed seeds before any submission. I have not written any code here.

**Trust labels come back.** Each question carries one status: `proposed` → `machine-checked` (G1 to G7 pass) → `person-checked` (G8) → `calibrated` (G9 has enough answers). Only `machine-checked` or better may prove a unit. This restores the part of D004 that was dropped on 2026-11-13, so it needs D004's owner.

**This doubles as an eval.** The checks give the admin panel a "bank health" view: per goal, the share of units at each rung. That is the hill-climbing number for content, the same way T020's scorecard is for the engine.

### 5.5 Founder and Designer specifically

These goals have no exam papers to start from, so Q1 and Q2 do not apply. Use Q3 and Q4 on the CC0 and CC-BY material already linked (design: 272 CC0 and 102 OGL records; founder: 67 CC-BY-NC-SA and 35 CC0, *computed*). Rubric tasks need a gold set of about 20 hand-scored answers per goal before the judge is trusted [untested]. The mock interview and role-play ideas in the brief are the Advanced level for these goals (section 6).

---

## 6. Mastery levels: Beginner, Intermediate, Advanced

### 6.1 What each level means

| Level | Shown as | Proven by | Question kind |
| --- | --- | --- | --- |
| **Beginner** | "You know the idea" | 2 right answers on different easy-band items | Recall and recognise: MCQ, definitions |
| **Intermediate** (= today's "Proven" under D017) | "You can use it" | D017's bar + Elo on medium-band items, one unseen and done alone | Apply: numeric, short, code |
| **Advanced** | "You can use it under pressure" | 2 right on hard-band items, at least one timed or mixed with other units (a mock test), or an explain-back in voice scored on a rubric | Transfer: past-paper long questions, mixed sets, interviews |

Keeping Intermediate equal to D017's "Proven" means no existing rule changes meaning.

### 6.2 The goal asks for a level (the useful part)

Use the `needs` weight that already exists:

| Goal weight | Level the goal asks for |
| --- | --- |
| 1.0 core | Advanced |
| 0.7 important | Intermediate |
| 0.4 useful background | Beginner |
| 0.2 marginal | Read only, no proof |

Today the engine targets a flat 0.70 for every skill, which ignores the weights. With this table, "SDE-ready" means "Advanced on 43 core skills, Intermediate on 233, Beginner on 500". That is a sentence a judge can check, and the student sees why a skill is on their plan. After a unit reaches the asked level, the next nudge is "Go for Advanced" as an optional Deeper step.

### 6.3 A difficulty scale that does not move

The stored difficulty is a 1 to 10 **rank** that the loader recomputes for every question each time questions are added (`kg/SCHEMA.md`, "Question difficulty"). If levels sat on it, adding 1,000 questions would silently move every boundary.

Recommendation:
- Store the **raw 4 to 16 rubric score** (four criteria, each 1 to 4). Today only the rank is kept.
- Bands on the raw score: easy 4 to 7, medium 8 to 11, hard 12 to 16 [untested cut points].
- Once G7 and G9 have data, replace the raw score with a calibrated difficulty, **frozen per bank version**. A new version can move an item's band. An old answer keeps the band it was given.
- "Percentile difficulty" from the brief becomes, later, the share of students like this one who got the item right. That needs real answers, so it is a G9 output, not a v2 launch feature.

### 6.4 Diagnostics are not one-time

The engine already reuses one diagnostic routine for placement, gaps and reviews (`ONBOARDING.md` on `wbs/5.1-research`). Proposed moments:

1. Onboarding: 3 items per unit, stop on a miss (as built).
2. Starting a new unit: a 2-item test-out. Pass both at medium difficulty and the unit starts at Intermediate.
3. Weekly mixed set: one item from each unit due for review (the fixed review ladder from `experiments/retention`, which beat FSRS defaults in simulation).
4. Before a mid-sem or end-sem exam: a timed mock on that course's units. This is also the Advanced proof.
5. On a goal switch: test only the units the new goal adds.

A unit drops one level when a review is missed after its due date. Khan Academy is reported to drop a Mastered skill after a low later score (a search summary of its help pages; the pages refused our fetch, so this is unconfirmed).

---

## 7. NPTEL and YouTube citations

### 7.1 What we actually have

- 579 YouTube videos in `kg/cs/ext`, all with `duration_s` and most with a one-sentence `summary`. 9 more in Founder. None in Design.
- NPTEL: 5 records in `x_links_nptel.json`, each a **course page link** with licence `proprietary`. No lecture-level links.
- **No transcript, chapter marker or segment timestamp in any branch.** `kg/SCHEMA.md` says a transcript was turned into each video's summary, so transcripts probably sit in the gitignored scrape folder. The source-registry rules (`ScrapMethods.md` on `wbs/3.3-source-registry`) say videos are links only and MIT OCW transcripts are kept when present.

So the policy below can be used once the timed transcripts are found and their licence is clear.

### 7.2 Policy

**When to cite a timestamp, when a whole video:**

| Situation | Cite |
| --- | --- |
| The student got a question wrong and the unit's video explains exactly that step | **Timestamp**, a 1 to 4 minute segment |
| The Professor answers "where did that come from?" | **Timestamp** for the one sentence it rests on |
| A revision card | **Timestamp**, the shortest segment that covers the card |
| The plan's "watch this" step for a whole unit | **Whole video**, with its length, or a chapter if one exists |
| A general claim the whole lecture is about | **No citation**, or the whole video |

**How a timestamp gets shown:**
1. At index time, cut each transcript into short overlapping windows with start and end times (20-second windows with a 10-second stride [untested]; the one lecture-video benchmark that reported such settings has since been withdrawn) and tag each window to skills, like notes.
2. At answer time, show a timestamp only when the cited window **entails** the claim. Use ALCE's citation recall and precision idea (Gao et al., EMNLP 2023: a citation counts when an entailment model says the cited text supports the claim), run by a small local model, not an outside service.
3. Start the link 5 seconds before the window [untested], as `youtube.com/watch?v=ID&t=NNNs`.
4. Show the transcript line next to the link, so the student checks the claim, not just the link. A 2025 study found citations raise trust even when they are random (arXiv 2501.01303), so a citation must be checkable.
5. At most 2 citations per answer.
6. If the entailment check fails, fall back to the whole video. Never show a timestamp we have not checked.

**PS section 5.** Store video ids, times, titles and our own summaries. Open the link in the student's own browser tab. **Do not embed a YouTube player in the app**, because the page would then call out to YouTube. YouTube's developer policies forbid storing copies of its audiovisual content without approval; they do not name transcripts, so storing full transcript text is a grey area. NPTEL's site footer says CC BY-NC-SA (non-commercial, share-alike), while our own records say `proprietary`. Fix the record, and keep any NPTEL-derived summary non-commercial and attributed.

**Eval.** A 50-claim gold set per journey with a correct segment for each. Bar: 90% of shown timestamps fall inside the gold segment [untested].

---

## 8. Ideas past the brief

- **Model examinees as a free calibration panel (G7).** Nine combinations of the three declared models and three efforts give every question a difficulty and a discrimination estimate before a single student sees it. That is a benchmark judges can re-run on the same models, and it fits the brief's "hill-climb with evals".
- **Bank health as a headline metric.** Report the share of goal-needed units at R3 and R4, per goal. It turns "how good is our data" into one number that climbs release by release.
- **Unmatched questions as a gap finder.** The 94 CSE and 163 ME questions that fit no skill are a free list of missing skills. Each one is a skill the graph should have.
- **Past-paper marks as weights.** The skill's share of past-paper marks already sets `part_of` weights. Use it to order units inside an exam sprint: what is worth the most marks comes first.
- **The goal trail shows rungs honestly.** A Founder unit with no questions can say "Read and reflect: no test yet" instead of pretending to measure.

---

## Recommended decisions

1. **Keep every micro-skill in storage, and prove at a computed practice unit (floor 5 gradable questions, 6 skills at most).** Proof is impossible on 67% of CSE leaves today, and units keep micro-skills visible. (Changes D018 point 6.)
2. **Bring CSE/AI&DS → SDE and AI to R3 first, then ME → SDE.** They are the most ready, and ME → SDE is the PS's own persona and our weakest route.
3. **Keep Econ, higher studies and UPSC out of v2 journeys.** No goal, no answer keys, HSS electives are stubs.
4. **Tie the level a goal asks for to the existing `needs` weight (1.0 Advanced, 0.7 Intermediate, 0.4 Beginner, 0.2 read only).** It uses data we have and makes "ready" checkable.
5. **Make Intermediate equal to D017's "Proven".** No existing rule changes meaning.
6. **Store the raw difficulty score and freeze bands per bank version.** The rank moves whenever the bank grows.
7. **The live loop picks only from a frozen, versioned bank. Live questions never prove.** That keeps the core loop deterministic.
8. **Bring back trust labels on questions (`proposed`, `machine-checked`, `person-checked`, `calibrated`), and only `machine-checked` or better may prove.** No answer has been checked by a person today. (Touches D004.)
9. **Key ME and Econ past papers before writing any new ME questions.** 2,214 authentic questions are waiting for an answer key.
10. **Cite a timestamp only when an entailment check passes, otherwise the whole video. Use links, never an embedded player.** Unchecked timestamps break trust, and an embed is an outbound call.
11. **Flag and hold back questions that need a missing figure or earlier part, and attach cropped figures from the source PDFs.** They are 6% of the keyed bank and 22% of past-paper numerics, and their keys look right while being unusable.
12. **Make core branch → AI or data the second persona after CS → SDE/AI.** For a Mechanical student it is the only goal our graph can partly cover with credit-bearing courses (36% against 23% for SDE).
13. **Run the anonymity check on decompressed seeds.** One stored solution encodes an original course code, and the current check does not open `.gz` files.

## Requirements

| ID | Priority | Requirement | Acceptance criterion a judge could check |
| --- | --- | --- | --- |
| KG-01 | P0 | Every goal-needed skill belongs to one practice unit, and the student can open a unit to see its micro-skills | Pick any skill on the SDE trail. The admin page shows its unit, and the unit view lists the skill with its own status dot |
| KG-02 | P0 | Proof and level are computed per practice unit, from gradable questions only | In the admin page, a unit with fewer than 2 gradable questions shows "can't be proven yet", never "Proven" |
| KG-03 | P0 | The live loop selects only from the loaded bank version | Two runs with the same student state and bank version select the same next question. The answer log shows the bank version on every row |
| KG-04 | P0 | Each goal shows its readiness: the share of goal-needed units at each rung R0 to R4 | The admin page shows a table per goal. The numbers change after a bank release is loaded |
| KG-05 | P0 | Every question has a trust status, and only `machine-checked` or better can prove | Filter the bank by status in the admin page. Proving a unit with only `proposed` questions fails |
| KG-06 | P0 | Each goal-needed skill carries the level its goal asks for, from the `needs` weight | Open a core SDE skill: it shows "Goal asks for Advanced". A 0.2-weight skill shows "Read only" |
| KG-07 | P1 | A bank release runs checks G1 to G7 and writes a report of pass and fail counts per check | The release report lists each check with counts. A planted wrong key in a test fixture is rejected by G3 or G4 |
| KG-08 | P1 | Numeric and code questions have their answer checked by code (G4) | A numeric item whose key was changed by hand fails the release |
| KG-09 | P1 | Parametric variants: a numeric past-paper question can produce variants with code-computed keys | The admin page shows a past-paper item with its variants and their computed answers |
| KG-10 | P1 | Difficulty bands use a stored raw score, frozen per bank version | Adding 100 questions does not change the band of any existing item in the same version |
| KG-11 | P1 | ME → SDE plans list the external and CSE-course skills a Mechanical student needs, each with practice | Create an ME semester-4 profile with goal SDE. Every core SDE unit on the plan has 2 or more gradable questions |
| KG-12 | P1 | Students can report a question as wrong, and 2 reports quarantine it | Report one question twice from two profiles. It disappears from selection and appears in the admin review queue |
| KG-13 | P1 | Video citations show a timestamp only after an entailment check, otherwise the whole video | On the 50-claim gold set, 90% of shown timestamps fall in the gold segment, and failed checks show the whole video |
| KG-14 | P2 | Model-examinee calibration (G7) gives each item a difficulty and discrimination before launch | The release report shows, per item, how many of the 9 model and effort combinations answered it right |
| KG-15 | P2 | Founder and Designer open work uses fixed code marking (E8, M1) | Check agreement with team marks before freezing thresholds (`04e` §9) |
| KG-16 | P2 | A unit drops one level when a review is missed | Skip a due review in the admin time-travel control. The unit's level drops by one |
| KG-17 | P0 | Questions that need a figure or an earlier part are flagged at build time and never served without it | In the admin page, filter by `needs_figure`. None of those items appears in a student's practice unless a figure is attached |
| KG-18 | P1 | Each profile shows its branch-to-goal fit: the share of the goal's weighted skills its own timetable can teach for credit | Create an ME and a CSE profile with the same goal. The admin page shows different fit numbers, and the plans differ in self-study share |
| KG-19 | P0 | The bank's measured quality is reported per release: key error, ambiguity and missing-context rates by department and type | The release report shows the table in section 5.4 for the new bank version, from a fresh sample |

## Questions for the person

1. **Where are the timed NPTEL and YouTube transcripts?** None are in git. If they are in the gitignored scrape folder, can I see their format (do they have per-line times)? NPTEL's site says CC BY-NC-SA, but our records say `proprietary`, so that also needs fixing.
2. **Is moving proof from the micro-skill to a practice unit OK** for the product view? It changes D018 point 6, so tech-1 and the tech lead also need to agree.
3. **Should Econ stay in v2?** Only if it serves a UPSC economics optional. If not, it is effort with no journey.
4. **Who can spend a few hours a week on the human sample (G8)?** Without a person checking some answers, every key in the bank is model-written. A first hand check of 50 items from `02_answer_keys/` would show what the two model checkers miss together.
5. **Chemical → SDE:** is it fine to say ME stands in for "any non-CS branch" in the README, or do we need a Chemical curriculum?

## Sources

**Repo** (branch and commit in the table at the top)
- `kg/SCHEMA.md`, `kg/goal-kg-architecture.md`, `kg/KG_SPLIT_PLAN.md`, `kg/me/COVERAGE.md`, `kg/econ/COVERAGE.md`, `kg/cs/skill_same.json`, `kg/*/goals.json`, `kg/*/out/*.json`, `kg/*/seed/kg.seed.gz` (`wbs/4.1-knowledge-graphs`)
- `ops/decisions/D016-goal-graphs.md`, `D017-engine-picks-t020.md`, `D018-three-levels-view.md`, `D019-proof-rule-until-the-bank-grows.md`; `docs/product/scope.md`, `docs/product/journeys.md` (`origin/main`)
- `experiments/prototype_1/realdata.py`, `kt_engine.py`, `prototype/api/retrieve.py`, `ops/handoffs/2026-11-16-tech-pm-fishbone-loop-review.md`, `ops/handoffs/2026-11-17-p11-build-pause.md`, `ops/insights/2026-11-16-meeting-kg-source-mastery.md` (`wbs/2.5-prototype-1-1`)
- `experiments/prototype_2/ONBOARDING.md`, `item_params.py`, `schema.sql`, `experiments/retention/REPORT.md`, `ops/insights/I-502-tier12-recommendations.md` (`wbs/5.1-research`)
- `docs/sources/rawData/ScrapMethods.md` (`wbs/3.3-source-registry`)

**Outside** (several read from summaries only, marked in the text)
- Gao et al., "Enabling Large Language Models to Generate Text with Citations" (ALCE), EMNLP 2023. https://arxiv.org/abs/2305.14627
- Ding et al., "Citations and Trust in LLM Generated Responses", AAAI 2025. https://arxiv.org/abs/2501.01303
- Retrieval-practice MCQs for data science, 2025 (abstract read; the usable-share figure is unconfirmed). https://arxiv.org/abs/2507.05629
- NPTEL site footer (licence). https://nptel.ac.in
- Isomorphic physics question banks with model examinees, 2026. https://arxiv.org/abs/2602.05114
- Automatic MCQ generation and evaluation with LLMs, COLING 2025. https://aclanthology.org/2025.coling-main.154.pdf
- Khan Academy mastery levels (page refused our fetch; unconfirmed). https://support.khanacademy.org/hc/en-us/articles/115002552631
- Math Academy, how the system works (encompassings, implicit repetition). https://mathacademy.com/how-our-ai-works
- Guo, Kim and Rubin, "How video production affects student engagement", L@S 2014. https://up.csail.mit.edu/other-pubs/las2014-pguo-engagement.pdf
- YouTube player parameters and developer policies. https://developers.google.com/youtube/player_parameters, https://developers.google.com/youtube/terms/developer-policies
