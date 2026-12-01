# Research 07: a product built around the data

Written 2026-11-21 for the product lead. The lead then accepted it for every programme, in product and tech alike. The PRD version is `03e-data-first.md` (DAT-00 to DAT-10, DSY-01 to DSY-10; R-229 to R-245), and the per-programme measurements are in `03e` §1. This file keeps the CSE method and the reasoning.

**The ask.** The product should feel like it grows out of our data, not like data added to a chatbot.

**The test for every screen.** If a general chatbot could say it without our graph, the screen isn't data-first yet. "Recursion is important for interviews" fails. "Recursion feeds {n} of your cards, and our papers asked it {k} times" passes.

**What I measured.** The CSE programme graph on `wbs/4.1-knowledge-graphs` at `cb07478` (`kg/cs/cse/out/graph.json`, `questions.json`, `kg/cs/goals.json`). Figures marked *computed* come from that parse. "Tagged questions" means questions tagged to a skill. I didn't recount *gradable* ones (those need a row in `kg_answers`, which only the seed has), so the gradable numbers come from research 02. Every `requires`, `tests` and `needs` edge is still `proposed`. Sections 1 and 2 use CSE; `03e` §1 repeats the counts for AI&DS, ME, Econ, Founder and Designer.

---

## 1. What the data holds that a chatbot doesn't

| Asset | Size (*computed*, CSE) | What it knows | Used in PRD v2 today |
| --- | --- | --- | --- |
| `requires` edges | 1,950 between 1,583 skills; 614 cross a course boundary; chains up to 17 deep | What leans on what | Planner prerequisites (R-011, JDG-04/05), recall order (DLY-01), `explain_path` (AGT-02, R-193) |
| `needs` weights | 1,328 SDE and 1,400 AI skill links (1.0 / 0.7 / 0.4 / 0.2) | How much a skill matters to a goal | Level a goal asks for (MOD-01), the fit band (DEMO-22, KG-18) |
| Multi-skill `tests` edges | 1,323 of 3,922 tagged questions test more than one skill, weights summing to 1 | One answer is evidence for several skills | Not used |
| Past-paper year, exam, marks | 1,740 CSE past-paper questions, 1,128 dated, 120 papers (I-404) | What this institute actually asks | EXM-01, R-165, NB-08 |
| Marks-based `part_of` weights | Every skill's share of its topic's past-paper marks | Which part of a topic is worth the most | Not used on screen (research 02 §8) |
| Shared skills (`ref`, `same_as`) | 132 skills sit in more than one course; 40 duplicate groups | One proof counts in several courses | Not used on screen |
| Elective slots and LTPC | Every DE, IDE and HSS slot with its options | Which choices a student actually has | Planner only |
| Resources with role and duration | 980 practice sets, 579 timed videos (`kg/cs/ext`) | Where to go outside, and for how long | Outside to-dos (research 02 §3.6) |
| The holes | 917 of 1,583 skills have no tagged question; Founder and Designer have none | Where we can't measure | Admin readiness only (KG-02 in `04`) |

The PRD already uses the first two rows well. Rows 3, 5, 6 and 7 are data we've built that a student never sees. The last row is where the product promises more than the data can back.

## 2. Ideas, tagged by where they stand

**Tags:** *PRD* means it's already in PRD v2 (ID given). *Research 02* means it's proposed there but not in the PRD. *New* means it's in neither.

### 2.1 The card says what it opens (*new*)

**Data.** Direct `requires` edges into a skill, weighted by the student's goal. *Computed* top skills by direct dependents: graph terminology (22 skills lean on it, 28 tagged questions), matrix operations (17), expectation and variance (13), hash functions (12).

**What the student sees.**
- A card label: "Opens {n} cards".
- Today and Plan order unproven cards by how much goal weight they open, not by syllabus order.
- Plux: "{skill} opens {n} of your cards. Start here?"

**Gate.** Direct edges only, never the transitive count. Taking the transitive closure makes epsilon-delta "open" 247 skills, and one chain runs Dijkstra back through freeing memory: an artefact of unchecked edges compounding. Stream 4 spot-checks 50 direct edges first, the way EXM-01 gates on 18 of 20. My own eyeball of 15 random direct edges: 13 sensible, 2 doubtful [untested beyond that].

**Cost.** One column in `levels.json` (direct dependents per skill), plus a sort key in the planner.

### 2.2 A miss walks back to its cause (*new*; `explain_path` only walks forward)

**Data.** The same direct `requires` edges, read backwards, against the student's proof words.

**What the student sees.** After two misses on a skill, code finds the weakest unproven direct prerequisite: "Two misses on {skill}. It leans on {prereq}, still In progress. Fix that first?" One tap inserts a short repair (one recall and one question) before returning to the skill.

**Why it's ours.** A chatbot can guess a cause. We can name the student's own weak prerequisite from their evidence. It's the same move as JDG-05 (a falling quiz score inserts a prerequisite), done per question instead of per plan.

**Gate.** As in 2.1. Never suggest a prerequisite that's Proven.

### 2.3 One answer, several skills (*new*; research 02's implicit credit runs through `requires`, this runs through `tests`)

**Data.** 1,323 tagged questions already split their weight across 2 or more skills.

**What the student sees.**
- A label on those questions: "One question, {n} skills".
- After a right answer: "One answer, {n} skills moved."
- The engine logs evidence per skill at the `tests` weight.

**Why it beats implicit credit.** The weights already exist and sum to 1, so no new edge has to be trusted. Proof stays per practice unit (KG-01).

**Gate.** A tag spot check, the same one EXM-01 needs, so one check pays for both.

### 2.4 Each course and elective, priced in goal skills (*new* at course level; the fit band is per programme)

**Data.** `needs` weights summed per course, plus `kg_programme_slots`. *Computed* for SDE: Data Structures defines 10% of the goal weight, Algorithms 7%, Databases 6%. Courses that teach a skill through `ref` carry more than they define.

**What the student sees.**
- Plan course rows carry "Teaches {n} skills your {goal} goal needs".
- At each elective slot, Plux compares the real options: "For {goal}, {course_a} teaches {a} skills you need and {course_b} teaches {b}. Pick one?"

**Why it's ours.** Elective choice is the most common "which course?" question, and only we know the slot options and the skill overlap.

**Gate.** `needs` weights are model ratings. Show counts of skills weighted 0.7 or more, not raw weight sums, so a 0.2 "marginal" rating never tips a choice.

### 2.5 Honest cards where the bank is empty (*half in the PRD*: MOD-06 says "not checkable yet" but gives no next move)

**The promise.** MOD-08's words run from Not started to Proven, and the goal trail shows every card on that ladder. But 917 of 1,583 CSE skills have no tagged question, and Founder and Designer have none. MOD-06 says such a card shows "not checkable yet", but gives the student no next move and doesn't say how it counts toward readiness. Without that it sits at Not started forever, which looks like the student's fault.

**Proposal.** No fifth proof word. Such a card gets the evidence line "No test for this yet. Teach it back in two lines?", running the DLY-07 teach-back. A Founder or Designer card that can only be read is labelled "Read only: no test yet". These cards count toward goal progress as read, never as Proven. That is research 02's KG-02 ("can't be proven yet", admin only), brought to the student.

**Cost.** One rule in MOD-08 and one MOD-01 row. **This is the one I'd fold in first.** A judge editing a Founder profile will hit it in under a minute.

### 2.6 Students grow the bank (*new*; flagging is in research 02 as KG-12)

**Data.** Teach-backs (DLY-07), Notebook questions (§3.15) and flags.

**What the student sees.** A student can mark a question they wrote in Notebook "share as practice". It goes into the QB-02 gates and the admin review queue. If it passes: "Your question passed review. Others practise on it now. Write another?"

**Rules.**
- It never counts as proof for its author (the Notebook rule in brain fact `e14ede1e`).
- It's opt-in per question.
- It carries no name.

**Why.** The 917 empty skills shrink because students use the product, and our data gets better every week the product runs.

**Cost.** A review queue and a privacy check: Notebook content is private by default, so sharing must be explicit and nothing else leaves it.

### 2.7 Show the neighbourhood, not the whole graph (*new*)

**Data.** The `requires` edges around one card.

**What the student sees.** A "Show its neighbours" button on a card. It opens a small map: the skills that feed this one, the skills that lean on it, each drawn with its proof word. Plux: "{before} skills feed this one and {after} lean on it. Want the map?"

**Why.** The data and knowledge-base line is 15% of the rubric (`07`), and a judge should see the graph doing work, not read that it exists. A two-step neighbourhood stays readable. The whole graph is a hairball.

**Cost.** One screen. It depends on the 2.1 spot check.

### 2.8 Already proposed, worth pulling forward

| Idea | Where it lives | Why now |
| --- | --- | --- |
| Past-paper marks order an exam sprint | Research 02 §8 | Sits next to EXM-01 and EXM-02; uses `part_of` weights we already compute |
| Unmatched questions as a gap finder | Research 02 §8 | 94 CSE questions fit no skill: a ready list of missing skills for stream 4 |
| Outside practice sets as plan steps | Research 02 §3.6 | 980 practice resources, tagged to skills, unused on screen |
| Bank health as a climbing number | Research 02 §8, KG-02 in `04` | Make it the admin page's first line, release by release |

## 3. Where the product promises more than the data holds

| Promise | Data reality | Fix |
| --- | --- | --- |
| Every card can reach Proven (MOD-08) | 917 of 1,583 CSE skills have no tagged question; Founder and Designer have 0 | 2.5 |
| "Explain the path" sounds certain (AGT-02) | Every `requires` edge is `proposed` | Show direct edges only, after the 2.1 spot check; Plux says "the syllabus links these", never "you must" |
| ME → SDE is the PS persona | 64 of 276 SDE skills sit in ME's own timetable, all first-year (research 02 §3.3) | Already in research 02 recommendation 12: lead the non-CS demo with core → AI |
| Past-paper counts on cards (EXM-01) | Tags `proposed` | Already gated (R-191) |
| Difficulty bands | The 1 to 10 value is a rank that moves when the bank grows | Already in research 02 recommendation 6 |

## 4. Work this asks of stream 4 (tasks for its owner, not edits)

1. Spot-check 50 random direct `requires` edges; the bar is 45 sensible. This gates 2.1, 2.2 and 2.7.
2. Add direct dependents and gradable-question counts per skill to `levels.json`.
3. Reuse the EXM-01 tag spot check for multi-skill `tests` weights (2.3).
4. Write the 94 unmatched CSE questions up as a list of candidate missing skills.

## 5. Recommendation

**Obvious answer:** keep growing the graph and the bank (QB-01 to QB-06). It's needed, but it doesn't change what a student feels.

**Sharper option:** make the graph visible at three moments: when a card is picked (2.1), when a student misses (2.2), and when a card can't be tested (2.5). **Cost:** one spot check by stream 4 and about three small screens. **Saving:** the "a general chatbot could say this" gap closes on the screens a judge touches first.

**Top 3:** 2.5 (honest empty cards), 2.2 (a miss walks back), 2.1 (opens {n} cards). **Pick 2.5 first.** It's cheap, it fixes a promise we can't keep, and it needs no new edge to be trusted.

**What I trust least.** That direct `requires` edges are good enough to show students. 13 of 15 is my eyeball, not a measurement. If stream 4's spot check comes in under 45 of 50, ideas 2.1, 2.2 and 2.7 wait, and only 2.3, 2.4 and 2.5 go ahead.

## Copy

Every string above passes `scripts/copy-lint.py` (15 strings with `03e`, 0 errors). None has been scored blind yet.
