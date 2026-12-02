# Synthetic cohort v2: design (draft for review)

Owner: tech-pm (stream 2). Status: draft, 2026-11-14, revised the same day after an outside review (see "Review outcome" at the end, which wins where it disagrees with the layers above). Replaces nothing yet: v1 (`evals/students/`) stays as it is, because T010 freezes sim-1 on 2026-11-17 and `events.yaml`, `check.py` and stream 5's `pull_students.sh` pin its students.

## Why v2

v1 was built before we had read the graph, the frontend and the PRD closely. A line-by-line audit found it rests on guesses where sources exist, and in two places it breaks a rule:

| v1 does | The source says | Source |
| --- | --- | --- |
| Real course codes (fixed in v1 on 2026-11-14: aliases now) | `kg/` never holds real codes; aliases (`CSX02`) only; the build fails on a real-shaped code | 4.1 `kg/SCHEMA.md` "Course codes are aliases" |
| 14 hand-copied CSE courses; four DE courses (now `CSX31`, `CSX35`, `CSX36`, `CSX46`) marked Core | 61 CSE courses, 6 DE groups (33 courses), 3 IDE; those four are DE | 4.1 `kg/cs/cse/program.json`, course files |
| One mastery number per card | Evidence and mastery live on leaf skills (1,587 in CSE); cards roll up | D009 s.3, 4.1 `kg/SCHEMA.md`, 5.1 `engine/types.py` |
| Synthetic items `syn:<card>:NN` | 3,254 real CSE questions, each with `tests` (leaf weights) and `difficulty_weight` | 4.1 `kg/cs/cse/out/questions.json` |
| Confidence on every answer, as 0..1 | Only in the two onboarding checks, as Sure / Think so / Guessing; "Don't know" is an option and counts as wrong | systems.md ONB-07; 1.2 `OnboardingScreen.tsx` L35, L594; engineering `memory-context.md` |
| Events: practice items and checks only | The student also works the Board arc, climbs a hint ladder, ticks outside steps and returns to check them, answers change cards, takes test-outs, enters marks and grades, contests, flags | surfaces.md BRD/HOME/YOU, systems.md OUT/CHG/CAL, 1.2 `mvp/*` |
| A fixed 20-week semester, days from 0 | A calendar of phases (registration, teaching, sprint, exam, marks, results, end); multi-semester adaptation is graded | systems.md CAL-01..07, PS 2.4 and 7 |
| Minor cut-off 7.5 as a rule | No minor CPI in any source; 7.5 is only implied by Riya being "one tenth" short at 7.4 | students.md:27; 3.2 `scraping/log.md`; 5.1 `ordinance.py` |
| Grades are integer points | Ordinance: DD (4) lowest pass, F (0) not completed, CPI below 5 ends the programme; no letter map in git; frontend enters A to F | 5.1 `ordinance.py` 13.1-13.2, 19.1; 1.2 `CalendarStep.tsx` |

## Principles

1. **Every number has a source or an owner.** `sources.yaml` lists each generator constant with `source` (a PRD id, file and line, a frontend file, a graph path or an ordinance clause) and `status`: `source` (taken as is), `derived` (computed from sources, with the rule), or `assumed` (no source; names the owner who must replace it). The check fails if the generator uses a constant that isn't in the registry. The README prints the count of assumptions, so it can only go down.
2. **Read other streams; never copy them.** `pull.py` extracts what we need from stream 4's graph at a pinned commit into a git-ignored `catalogue/`, the way stream 5's `pull_students.sh` reads ours. The generator reads only that extract. The pin and its hash go in every output header.
3. **The truth is richer than anything the app can see.** Hidden truth is per leaf skill, with prerequisites, misconceptions and forgetting. Visible data is only what the UI collects, in the UI's own options.
4. **Behaviour is the hard part, not ability.** The cohort's variety comes mostly from how students use the product (hints, guessing, cramming, abandoning, claiming), because that is what breaks diagnosis and adaptation.
5. **Two simulator families.** sim-1 stays frozen for T010. sim-2 is new, leaf-level, and deliberately unlike sim-1, Elo, BKT and IRT, so it can serve as a held-out check that no strategy wins by sharing the generator's model.
6. **Dev and held-out.** The committed cohort is for development. A held-out cohort comes from a second seed with opaque ids, generated on demand and never tuned on.
7. **Gold for every judgement.** Every message, answer or event that the core must judge carries the expected outcome in `hidden/`, mapped per system through `catalogues.yaml`.

## Layers

### A. Catalogue (pulled, git-ignored)
From 4.1 `kg/cs/{cse,aids}/out/` (there is no `common/out`; common courses appear inside each programme's graph) and 4.2 `kg/me/`: courses (alias, semester, type, credits, L-T-P-C, DE/IDE group), leaf skills per course, leaf `requires`, questions (`tests`, `difficulty_weight`, `format`, `source_kind`, `year`, review status), notes per leaf (counts only), goal `needs` edges. Plus the card map: 5.1 `engine/data/cards.sample.json` topics to leaves, and the 37 cards in `cards.yaml`.

### B. Programmes and the institute (derived)
- **In the graph:** CSE and AI&DS (full plans), ME (first year real; semesters 3 to 8 known only as plan codes, so later ME courses are `outside_kb`, which is itself a case the core must handle).
- **Outside MVP:** EE, Civil, Chemical and Engineering Physics students share the first year and nothing else, because the frontend offers those chips (1.2 `OnboardingScreen.tsx` branch list) and scope says CS and ME only (scope.md:17).
- **Rules from the ordinance (5.1 `ordinance.py`):** credit load 16 to 28 credits on one scale, 1 per lecture, 1 per tutorial and 0.5 per lab hour (7.1, 8.4(b); the 16 is "normally"), at most 32 contact hours, first year passed before third-year courses (8.4a), overload from semester 5 at CPI 8.0 (8.4c), letters AA 10, AB 9, BB 8, BC 7, CC 6, CD 5, DD 4, F 0 (13.1), F counts in SPI and CPI (13.7), a repeat uses the new grade for SPI and the better for CPI (8.7, 13.5), I and X become F if not converted (13.3(c), 13.8), CPI under 5 at risk (12.1(a)); the "watch" band is 5.0 to under 5.5, the same as 5.1's prototype (its margin of 0.5 is a choice, not a clause).
- **Assumed, with owners:** the minor cut-off 7.5 (no minor cut-off in the ordinance) (product-lead: the PRD implies it), DE slots per group (tech-3), the calendar dates (tech-3; the frontend's demo calendar starts 12 Nov 2026).

### C. Hidden truth (per student)
- Ability: a general factor plus domain factors (programming, maths, systems, theory, product, design), drawn jointly so they correlate as real students do.
- **Leaf mastery** for every leaf a student could meet (courses taken, cards on their journeys, goal `needs`): course outcome sets a level for the course's leaves, and a pass in topological order makes a leaf's mastery depend on its prerequisites' (transfer), with planted violations for the "strong dependent, weak prerequisite" case.
- Forgetting since the course ended, so a semester-1 course in semester 5 has faded.
- Misconceptions on named leaves (2 to 6 per student), more likely on leaves whose questions are hard.
- Cards with no graph topics (product, design, build, interview cards) get a card-level latent from journey aptitude.
- Answer keys: every graph question is `review.status: proposed` (I-404). Truth records which items a student would answer correctly, independent of the key, so a wrong key shows as a disagreement the core must surface, not as a wrong student.

### D. Behaviour archetypes (hidden; mixed, not one each)
Each archetype is a parameter vector with its source line. A student mixes two or three.

| Archetype | What it does | Source |
| --- | --- | --- |
| steady | regular short sessions | baseline |
| crammer | quiet in teaching weeks, bursts in the ten days before an exam | CAL-03, students.md 6.3 |
| stop-start | starts strong, stops at exams, comes back | students.md 6.3 (Meher) |
| dormant | opens rarely; tests "idle vs dropped" | v1 known limits |
| hint racer | jumps to "Walk me through" or "Just show me" fast | memory-context.md (gaming) |
| hint crutch | right with help, wrong alone; in-session looks fine, unseen-alone fails | Bastani via learning-science.md |
| guesser | answers fast with low accuracy; picks "Guessing" when asked | ONB-07, PS 2.4 time signal |
| honest "Don't know" | uses Don't know instead of guessing | ONB-07, memory-context.md |
| rapid clicker | answers in seconds to skip | PS 2.4, normalizer RAPID_RATIO |
| overclaimer / underclaimer | claims above / below truth | PS 2.2, N02 |
| story intake | late joiner who tells, not tests | ONB-16, STU-06 (Kabir) |
| ticker | ticks outside steps, skips the return check | OUT-03/04 |
| rejecter | says "Not this" often, with reasons from the four the UI offers | CHG-06, 1.2 `mvp/log.ts` NOT_THIS |
| flip-flopper | changes goal, changes back | ADP-08, PS 2.4 |
| tester-out | takes test-outs on everything | ADP-01, CARD-12 |
| contester | "I know this" / "This is wrong" on cards | YOU-04 |
| over-committed | stated hours far above real hours | students.md 6.2 (Kabir) |
| CGPA guard | protects a floor; rejects risky courses | ONB-14, CAL-07 |

### E. Visible profile (what the UI collects)
Onboarding Stage A in the UI's own words and options (1.2 `OnboardingScreen.tsx`): consent ticks, goal tiles (up to three plus "not sure", one leading), sharpen votes (No / Unsure / Yes), branch chip, year chip, electives chip (None, 1, 2, 3 or more), claims (card ids), the two adaptive check answers with option chosen, "Don't know", and confidence (Sure / Think so / Guessing), the time tile (10, 20, 45 or 60+ minutes), hours a week (ONB-08; no UI yet), voice (Warm / Crisp / Strict). Stage B facts arrive later as events, not at sign-up (ONB-12): courses and grades, constraints, the longer goal answer, story intake. Every fact carries `source`, `strength`, `as_of` (PS 2.2, REC-03).

### F. sim-2 (new, leaf-level)
- An item tests several leaves with weights (`tests`). Answer model: a conjunctive-compensatory mix: the student must clear every heavily weighted leaf, plus a slip and a guess that depend on format (MCQ guess 1/k, numeric about 0). Not probit, Elo, IRT or BKT.
- Learning spreads along `requires` edges in a small dose, so practice on a dependent card partly repairs a prerequisite.
- Forgetting: a two-rate mixture (fast and slow traces), not sim-1's single exponential and not FSRS.
- Hints follow the ladder: nudge, one step, walk through, just show me (BRD-15). Each rung lowers evidence strength and raises the chance of a right answer.
- Response time: log-normal around the item's expected time, scaled by pace; rapid clickers draw from a short mode.
- Confidence is produced only when the UI asks (onboarding check).
- Validity checks like sim-1's, plus leaf-level recovery, prerequisite transfer, and format-dependent guessing.

### G. Events (what the app receives)
JSONL per student with one envelope: `event_id, student_id, at (ISO date from the calendar), day, bus (D009 name), surface, action, payload, source` (no `strength`: the core computes it; events carry raw signals only). Each `action` has a JSON Schema in `events/schema/`. Actions come from the PRD and the frontend: onboarding steps, Board chapters (your turn, walk it, on your own, say it back) with hint rung, checks, test-outs (three items), reviews, outside steps ticked and returned, change cards approved, "Not this" with reason, or undone, Fork choices, marks (0 to 30) and grades entered, hours and goal changes, contests, flags, dock questions, session start with the minutes chosen (5, 10 or 30) and session end.

The logs are produced by **ref-policy-1**, a plain implementation of the PRD's own rules (HOME-09 next-step order, STR-01..05 struggle protocol, CARD-09 bar, CARD-11 reviews, OUT-03/04, CAL phases, tier behaviour). They are replay fixtures. Closed-loop evaluation runs sim-2 live against the real core.

Two semesters, so adaptation across a semester boundary (results, registration, a backlog) is in the data.

**Chaos variants** (`events/chaos/`): the same logs with duplicated deliveries, events out of order, a grade that lands after a re-plan, an item id the graph doesn't know, a student who deletes a fact the log later implies. Each has its expected handling.

### H. Text, with gold
- Parser messages (v1's 87, moved to aliases).
- Story intake for late joiners (ONB-16): gold is the list of claims to confirm.
- Dock questions (PROF-02..10): gold is the reply type (words with citation, card, change, step, check, lesson, decline, "outside what I have on file").
- Say-back answers (BRD-08): gold is pass or fail against a rubric, with planted borderline answers.
- "Not this" free text and flags.
- Safety sets sized to the safety evals: injection, PII planted in messages, answer begging, academic integrity, distress (routed, never stored).

### I. Checks (the bar)
Determinism; no real-shaped course code anywhere; every visible option is one the UI offers; every constant registered; leaf truth consistent with grades; behaviour signatures recoverable from the logs (a hint racer's logs show it); every ADP case fires; every schema validates; held-out and dev differ only by seed; sim-2 validity.

## Open questions for the leads
1. ~~Letter-to-point grade map~~ Closed 2026-11-14: ordinance 13.1.
2. Minor cut-off (product-lead): keep 7.5 as the PRD implies, or drop the minor case.
3. Calendar dates (tech-3): the frontend's demo calendar or the institute's.
4. Hours a week at onboarding (product-lead): ONB-08 asks for it, the UI doesn't yet.
5. Session length: onboarding offers 10/20/45/60+, Home offers 5/10/30 (product-lead).
6. D016 and D018 are cited in 1.2 `mvp/evidence.ts` but exist on no branch.

Assumed answers until a lead says otherwise (the user asked to proceed on the recommended option): 2 keep 7.5, marked `derived` from students.md:27; 3 the frontend's demo calendar (day 0 = 12 Nov 2026); 4 generate hours, flagged as not yet collected by the UI; 5 both, per surface; 6 bar vectors test both rules side by side and report where they disagree.

## Review outcome (2026-11-14)

An outside review (Fable, as critic) checked this draft against the sources. What changed:

**Facts corrected in layer A.** `out/questions.json` has five fields per question (id, parent node, difficulty, format, source); option text and answer keys are not in `kg/` JSON at all (they live in `kg/cs/seed/kg.seed.gz`, per SCHEMA). Semesters 7 and 8 of the CSE plan are empty. At the pin, `pull.py` reads 66 courses, 1,682 leaves, 2,072 `requires` edges and 3,360 questions across CSE and AI&DS; 1,002 leaves have no question, 1,148 questions test more than one leaf, the longest `requires` chain is 18. Only 8 of the 37 cards are graph-backed (79 leaves, about 540 questions; `crosswalk.yaml`).

**Build order, by date.**
1. *By 17 Nov (T010 freeze):* sim-2-lite on the 8 graph-backed cards only; bar vectors run against 5.1 `engine/cards.py` and 1.2 `mvp/evidence.ts`; the Riya fixture. If sim-2-lite misses the date, every A1/A3 winner on sim-1 is reported as provisional.
2. *By 23 Nov:* the event envelope and its JSON Schemas; twins (pairs of students identical but for one trait).
3. *By 29 Nov:* two-semester calendar, ordinance rules, the Fork.
   *Decided 2026-11-14 (tech-pm): v1's 63 students stay frozen until T010 ends; v2 fixes them.* The prototype run found: transcripts missing for 33 of 63 past semester one, 228 of 837 courses ungraded, no CPI per semester, 14 of 21 plannable students on non-CS branches against a CSE-only catalogue, and 19 of 63 with no supported goal and no supported fallback (42 of 63 got empty plans in the run). v2 builds every transcript and CPI the way `evals/students/records.py` does (R001-R028), keeps most students on CSE and AI&DS, and gives unsupported goals a supported fallback or a topic map.
4. *By 4 Dec:* Professor (dock) gold, safety gold.
5. *Brought forward to 23 Nov:* the visible-only export split from the eval bundle, so a pull of `evals/students/` can't reach `hidden/`.
6. *Calibration cohort by 29 Nov, held-out cohort by 4 Dec:* the calibration cohort has known outcomes to fit the mastery constants, forgetting rate and confidence widths; the held-out one is a second seed with opaque ids, never tuned on. If sim-2-lite misses 17 Nov, every T010 result on sim-1 is reported as provisional.

**Targets for v2's students (asked by stream 5, 2026-11-14).**
- At least 80% plannable: a goal (or fallback) with a topic map in the graph. The rest are deliberate out-of-scope cases whose gold is a clear refusal. v1 had 42 of 63 empty plans in the prototype run.
- Branches match the catalogue: most students CSE or AI&DS; ME only in semesters the ME graph has; other branches few and labelled out of MVP.
- Every course on a shared transcript has a grade, every earlier semester is listed, and CPI per semester is worked out (as in `evals/students/records.py`). v1 has 228 of 837 courses ungraded.
- The check prints each share, so it can only go up.

**Design changes.**
- *Raw signals, not strength,* in every event (above).
- *Perturbed-graph truth.* Truth is generated on a perturbed copy of the graph (noisy `tests` weights, dropped `requires`; stream 5 already has `experiments/kg/variants/noisy_tags.py` and `no_prereqs.py`), so a core that reads the clean graph cannot win by sharing the generator's structure.
- *ref-policy-1 is for replay fixtures only;* it never scores a strategy.
- *Behaviour axes, not 18 archetypes.* Layer D becomes a few continuous axes (regularity, help-seeking, guessing, claim bias, follow-through, volatility), each with the archetypes above as named corners, plus code-tied cases written against today's code:
  two items on one leaf proving a 16-leaf card; engine and frontend bars disagreeing on grades; one failed leaf un-proving a card; non-default bars counting duplicate items; test-out picking the three easiest levels; small banks running out (`bank_empty`); an unknown item id raising `ValueError`; a "not sure" student reaching `journey_done`; a dormant student getting only reviews; a hint-crutch student looping below the bar; the rapid-guess discount applying only to wrong answers; `EvidenceEvent` having no hint field; an F giving a prior of 0.375; a first-year F blocking third-year courses; `Course.credits` as an int while credits come in halves; a null CGPA; a backlog surfacing after registration; under-18 consent; dock gold for PROF-05 and PROF-08.
- *What "rich" means, measured:* mutant kill rate (seeded bugs in a copy of the core that the cohort catches), branch coverage of the core under replay, twin pairs per axis, negative controls (students for whom the right answer is "do nothing"), and the cohort size, all printed by the check.
- *Keep hidden truth away from the app.* Split the PS seed export (visible only) from the eval bundle. Stream 5's `pull_students.sh` copies `hidden/` today; that is a note to its owner, not a change here. Pin every upstream (`pull.py` PINS).

