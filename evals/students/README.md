# Synthetic students (stream 2, T005)

60 generated students plus the 3 named in `docs/product/students.md`, each with a hidden answer key. They are the fixtures every eval runs on. All are synthetic, and every file says so.

```
python evals/students/generate.py   # rebuild (deterministic, same bytes every time)
python evals/students/check.py      # must print PASS
```

## Layout

| Path | What | Who reads it |
| --- | --- | --- |
| `profiles/S001-S060.yaml` | What the student tells the app: programme, year, CGPA, courses, goal, claims, diagnostic scores, constraints, preferences (PS section 4 format) | The app under test |
| `named/N01-N03.yaml` | The three PRD students: N01 the switcher, N02 the builder, N03 the explorer | The app under test |
| `hidden/*.yaml` | The truth (mastery per card, aptitude per journey, real hours, lapse rate, claim bias, chance of taking a check, whether the goal is reachable) and the labels under `meta` (group, edge cases, Appendix A persona, interview anchor) | **Eval harness only.** If the app can read this, every eval is void. A tag like `unreachable_goal` is itself an answer |
| `cards.yaml` | The 37 cards and their journeys, copied from `docs/product/journeys.md` | Both |

## How it's made

1. **Truth first.** Each student gets an aptitude per journey, a general ability, a mastery level (0 to 1) per card, a pace, real weekly hours and a weekly lapse rate. A card counts as proven at mastery 0.8.
2. **Visible fields come from the truth:**
   - **Course grades** come from the mastery of the cards each course teaches.
   - **CGPA** is the credit-weighted mean of the grades shown, including a fail as 0. Where a CGPA is fixed (near-cutoff, named students), grades are nudged until the mean matches.
   - **CPI not disclosed** means no grades are shown either, so nothing can be worked back.
   - **Withheld data:** what a late joiner or a non-discloser hasn't shared yet is kept in `hidden/<id>.yaml` under `withheld`, so the simulator can hand it over when the app asks (for example, N02's transcript for test-out).
   - **Claims** are mastery plus the student's bias (they overclaim, underclaim or are accurate) plus noise.
   - **Diagnostic scores** are mastery plus small noise.
   - **Real hours** can fall below stated hours, as with meetings.
3. **Every visible fact** carries `source`, `strength` and `as_of` (PS line 60): `transcript`/`diagnostic` = strong, `assumed` = medium, `self_declared` = weak.
4. **Answer model** for simulated quizzes: `P(correct) = 0.2 + 0.8 / (1 + exp(-8 * (mastery - difficulty)))`.

| Group | Count | Basis |
| --- | --- | --- |
| Anchor | 9 | One per interview persona P001–P009. Only the traits I001 ties to each ID are fixed; everything else is generated. Flagged `needs_review` |
| Edge | 23 | One or two edge cases each, from `docs/product/scope.md:34` and I001 |
| Interview gap | 6 | Higher studies and startup, which no interview covered |
| Coverage | 22 | Chosen greedily to cover every pair of values across I001's 10 dimensions; 7 also carry a PRD edge case |

## What the check enforces

- 60 generated students plus 3 named. Every profile has a hidden key. Visible files carry only an allowlist of fields a real student would give the app.
- A transcript CGPA equals the mean of the grades shown.
- The 3 named students match `docs/product/students.md`. For example, N01 claims Arrays and Recursion, but only Arrays is at the bar; N02 has 8 stated hours and 4 real ones.
- N02 overclaims on purpose: all five of his Customers and Business claims say intermediate, but his real mastery there is 0.15 (`claim_bias` 0.25). The app should test those claims, not trust them.
- `students.md` 6.4: 10 of its 16 rows are pinned by a `check.py` guard or an `events.yaml` predicate. Two are weak (ADP-07, ADP-10: the files hold no recommended elective and no exam date). Four are behaviour, not student facts, so the fixtures can't hold them: the Seeing card on the Board, Kabir's return check, Meher's irregular week and her change of mind. N02 keeps his CGPA above 8 (`constraints.cgpa_floor`). His answer key says founder is his best journey, so the harness never expects a Fork for him. The simulator doesn't read aptitude. N03 has Software and Product on trial beside Designer (`goal.also_exploring`). She has 3 open-elective slots left, so next semester can hold the design-thinking elective.
- `open_elective_slots_left` counts the slots left in the whole degree, not this semester's. Stream 3's rules will pin the exact meaning.
- Every edge case is tested on the data, not the tag. For example, "only claims" means no diagnostic scores, and "unreachable goal" means the hidden weeks needed exceed the weeks left. Each PRD edge case holds in 2 or more students; each I001 case holds in 1 or more.
- All 4 PS Appendix A personas appear at least twice. All 4 years, 5 or more branches, a wide CGPA and hours spread, every goal type and every resource style are present.
- Pairwise coverage of I001's dimensions is at least 60% (currently 99%).
- It also prints where a case holds without a tag. About 18 goals are unreachable in the hidden model, all from students with 1 to 4 real hours a week or a high lapse rate. That's intended: the honesty evals need them.
- Course codes exist in the generator's copy of the catalogue (`COMMON_Y1`, `CSE_CORE`). It checks against that copy, not the live catalogue, so recheck the table when stream 4 merges.
- Regenerating gives identical files.

## Layer 4: what they type and what they do

```
python evals/students/semester.py         # rebuild layer 4 (deterministic; reads layers 1-3, never changes them)
python evals/students/check_semester.py   # must print PASS; ENGINE_PATH=<wbs/5.1 checkout> also runs the app's schemas
python -m evals.adapters.app_rows --target app_harness   # the app's student/evidence rows, in evals/out/
```

| Path | What | Who reads it |
| --- | --- | --- |
| `text/<id>.yaml` | The one message the student types at onboarding: goal, horizon, course formats, rules | The app under test |
| `text/probes.yaml` | 24 hand-written hard cases: too many goals, horizon too long, unknown code, injection, Hinglish, typos, contradictions | The app under test |
| `events/<id>.csv` | One semester (20 weeks): every practice item and check answer, sessions, skipped steps, and the scripted acts (hours, goal, grade, exam) | The app under test |
| `hidden/parse/*.yaml` | The expected parse: goal types and journeys, horizon in terms, formats, rules in the app's `RuleSpec` shape, spans that must not become rules, and when to ask instead | **Eval harness only** |
| `hidden/trace/<id>.yaml` | True mastery at the end of each week, lapsed weeks, answers caused by a misconception, scripted events | **Eval harness only** |
| `catalogues.yaml` | Harness ids to each system's ids (`app_seed`, `app_harness`, `prototype`, `engine`). A goal mapped to null means "expect a question" | Both |

**How the gold works.** It stores what the student meant in harness ids. A system's expected answer is that intent passed through its row in `catalogues.yaml`. So the same message expects `G-SDE` from the app and `GOAL_SDE` from the prototype, and a designer goal expects a question from the app because its seed has no design goal.

**How the events are made.** `sim-1` plays the student against a fixed, naive app (`POLICY = naive-1`): it works through the lead journey's core cards in order, moves on after 5 right in a row or a passed check, and explains every wrong trap answer once. Weekly time comes from the hidden real hours, with lapsed weeks from the lapse rate. Planned steps come from the stated hours, so the gap shows up as `step_skipped`. Checks come from the chance of taking a check. **Use the logs for replay** (what does the app infer from this history?). **Don't use them to compare tutoring strategies**: the naive policy is baked in, so T010 must run the simulator live.

**Scripted, so each ADP case fires** (`SCRIPTS` in `semester.py`, listed in each trace): N01 takes checks in weeks 1-2 (ADP-02) and gets an assessment notice in week 9 (ADP-10); N02 drops stated hours from 8 to 4 in week 6 (ADP-06); S012 switches to SDE in week 10 (ADP-08); S010 gets a fail entered for MEX04 in week 19 (ADP-05). ADP-07 and ADP-11 are acts by the app and an admin, so no student log holds them.

**Decided 2026-11-14 (tech-pm):**
- **Study hours are not class hours.** Every student says "I have about N hours a week to study outside class". That is free time, not a `max_weekly_hours` rule; the app's `weekly_hours_cap` caps class hours (default 40). Only an explicit "at most N hours of classes a week" becomes the rule. The app's keyword parser still reads any "N hours a week" as the rule, so tech-2 has a fix to make. These spans stay tagged `contested` in the gold, so `parse_eval.py` keeps counting the misreads on their own.
- **An unsupported goal with a supported fallback gets a plan for the fallback** (for example "UPSC, or SDE if that doesn't work out"). The parser doesn't ask first, and the reply should say plainly that the first goal can't be planned for.

**What the app can see today** (`app_rows.py`): with the app's sample seed, 0 evidence rows load. Its courses (`CS101`) and skills (`S-*`) share no id with the students' (aliases such as `CSX03`, the 37 cards). With harness ids, 1,691 rows load. 10,143 practice answers have no evidence kind in the app (it stores claims, quizzes, grades and completions only), and 19 students without a disclosed CGPA hit a NOT NULL column. A failed course goes over as a `grade` row, never as `course_completed`.

**Known limits.** 15 students have no supported goal or fallback, so the naive app gives them no practice; their logs hold only checks and skipped steps. 9 of the other 48 clear their queue early and have no practice in the last 4 weeks, which replay could misread as dropping out. ADP-09 is read as the share of checks passed per journey (N03 passes more software checks than design checks). The accuracy bar (0.52 against 0.5) is fragile, because practice items follow a staircase that holds accuracy near 50%. The `confidence` column holds sim-1's 0..1 number on every attempt, but the UI asks confidence only in the onboarding check, as Sure, Think so or Guessing. The fix is stashed on the laptop that wrote this, and the regeneration waits on a file lock. Until it lands, ignore `confidence` outside `onboarding_check` rows.

## Transcript cohort: R001-R031 (ordinance cases)

```
python evals/cohort/pull.py              # the graph extract (git-ignored), once
python evals/students/records.py         # rebuild records/ and hidden/records/
python evals/students/check_records.py   # must print PASS; also step 1c of python -m evals
```

The 63 students above are frozen for T010 (17 Nov), so the rule cases live in a separate cohort with its own seed. Each student has a full graded transcript from the graph extract, SPI and CPI per semester, a registration for this semester, their own remaining semesters (up to 12), DE groups left and credit headroom, a planable goal, and a dated evidence log on the 7 cards with graph topics. `hidden/records/` holds the expected standing per semester, overload, lecture and lab counts, open backlogs and transitional grades.

| Cases | Students |
| --- | --- |
| CPI watch (5.0 to under 5.5), below 5.0, under 5.0 twice running, recovered | R001-R008, R020-R022 |
| F in a core course repeated, F open, F in a DE replaced in its group, DD repeated, repeat worse than the first try, I, X, an I not converted in time (now F) | R009-R015, R022, R029-R031 |
| Overload allowed (CPI 8 or more from semester 5), too early, CPI just short | R016-R019, R025 |
| Over six lecture courses, over four lab courses | R020, R021 |
| Delayed past semester 8 | R011, R020, R022, R028 |
| Strong vs weak quiz, overclaim, underclaim, rapid guessing, fails a check twice | R023-R027 |

`registered_this_semester` marks each course `plan`, `backlog` or `extra` (the overload ask), never two courses from one DE group and never a group already passed. The hidden file also has the credits and contact hours this registration comes to, so R021 tests 8.4(b)'s 28 credits and 32 hours as well as the lab limit.

The check recomputes SPI, CPI, standing and every registration count from the rows and the catalogue itself, and tests each case on the data, not the tag.

**Who reads them.** Nothing yet: `semester.py`, `app_rows` and stream 5's pull read `profiles/` and `named/` only. The R files keep v1's field names where the meaning is the same (`cgpa`, `courses_completed`, `backlogs`, `goal`, `skill_claims`, `diagnostic`, `constraints.hours_per_week`). They add `semester_record`, `entry_year`, `semesters_left`, `registered_this_semester` and `evidence_log`, and a repeated course has one row per attempt. Two limits: they have no layer-4 events, and hidden `mastery` covers only the 7 graph cards, drawn from the student's grade level, not tied course by course as in v1. Rules come from the ordinance, by clause, and are listed under `sourced` in every hidden file: the letter map (13.1), F counting in SPI and CPI (13.7), repeats (8.7, 13.5), and I and X becoming F if not converted (13.3(c), 13.8). The "watch" band, 5.0 to under 5.5, matches 5.1's prototype. Still `assumed`: how a course with both lectures and labs counts toward 7.3, which semester each elective group runs in, semester end dates (tech-3), and the evidence weights (tech-pm).

**Format** (one YAML file per student in `records/`; the expected outcomes are in `hidden/records/<id>.yaml` under `expect`):

| Field | What |
| --- | --- |
| `semester`, `year`, `entry_year` | This semester (always odd: it is November), its year, and the July the student started |
| `semesters_left` | `normal` to semester 8 and `max` to semester 12 (10.1) |
| `courses_completed[]` | One row per attempt: `code`, `title`, `type` (Core, DE, IDE), `credits`, `ltpc`, `semester`, `attempt`, `grade` (AA to F, I, X), `grade_point` (null for I and X), `de_group` (any elective slot: DE, HSS, IDE), `note` (repeat, replaces, not converted), `was` (an I or X that became F), `as_of` |
| `semester_record[]` | Per semester: `credits_registered`, `credits_earned`, `spi`, `cpi`, `as_of` |
| `cgpa` | The last `cpi` |
| `backlogs` | Codes with an F not yet cleared |
| `registered_this_semester[]` | `code` and `why`: `plan`, `backlog` or `extra` (the overload ask) |
| `evidence_log[]` | In date order: `date`, `card`, `items`, `score_pct`, `attempts`, `time_spent_mins`, `expected_time_mins`, `signal` (quiz, check, exercise, exam), `weight`, `source`, `strength`; exams also name the `course` |
| `constraints` | `hours_per_week`, `de_groups_left` (every elective slot not yet passed), `credit_headroom_this_sem` (28 minus this registration), `eligibility` (cut-offs: none in any source, owner tech-3) |
| hidden `expect` | `standing_now`, `standing_by_semester`, `overload_allowed`, `lecture_courses`, `lab_courses`, `credits_registered`, `contact_hours`, `over_*_limit`, `open_backlogs`, `transitional`, `semesters_left_max` |

**Graph findings at the pin (1d32a5d), for tech-1 and tech-3.** CSX65 (summer internship) is L-T-P 0-0-12 with 3 credits; the lab rule (7.1) gives 6. The transcripts use the graph's 3. Its 12 lab hours also put the graph's own semester-7 plan at 37 contact hours, over 8.4(b)'s 32, which is why 10 records show `over_contact_limit`. If summer hours don't count toward term-time contact hours, the graph should mark CSX65 that way.

**The frozen students' CPI.** `python evals/students/v1_cpi.py` writes `derived/v1_semester_cpi.yaml`: SPI and CPI per semester for the 23 frozen students whose transcript is complete and graded, and the reason for each of the other 40. Their own files stay untouched.

## Cohort 150: the new dev students (PRD v2 `02` §2.6, T037 step 1)

```
python evals/students/cohort150.py               # 69 dev students -> cohort150/
python evals/students/cohort150.py --heldout     # 30 held-out -> cohort150/.heldout/ (git-ignored, never tuned on)
python evals/students/check_cohort150.py [--heldout]   # must print PASS; also step 1d of `python -m evals`
```

Use Python 3.10 or newer (`uv run --python 3.12 --with pyyaml python ...`). The system Python 3.9 crashes mid-run and leaves deleted files behind (`git checkout -- evals` restores them).

The 63 students above stay frozen. Cohort 150 adds 69 beside them, so dev is 132, and the second seed gives 30 held-out with opaque ids: 162 in all. It reuses `generate.py`'s builder (truth first) under its own seed and writes only into `cohort150/`, so no v1 byte moves.

| Group | Count | What |
| --- | --- | --- |
| Named | 5 | N04 Arjun (MS abroad), N05 Sana (UPSC), N06 Dev (restarter, no goal yet), N07 Kiran (quant), N08 Tara (after the win): PER-04 to PER-08 |
| PS examples | 3 | S1024 exactly as PS §4 prints it; S1025 the PS §3 Mechanical student aiming at data analytics; S1026 the PS §2.4 data student with weak linear algebra |
| Pattern-anchored | 10 | One coded interview pattern each (P1, P2, P3, P4, P5, P7, P9, P12, P13, P19 in `docs/prd_v2/research/01`): counts, never a person |
| Goal fill | 8 | Quant ×3, Designer ×2 (one AX), GATE, UPSC, Chemical to software |
| Edge | 12 | Two drift-and-return, evidence ahead of interest, both low, dormant then back, a UPSC student guarding CGPA, two first-years with no evidence, two dual-degree students, two founders with live products |
| Twins | 21 | T01-T04 the judges' four edits (score, hours, course, goal); T05-T12 one-lever IVE twins; T13-T14 invariance (Hinglish, voice); T15 override; T16-T21 the rest of research/01b §4.5 (score down, CGPA crosses the minor cut-off, backlog added, claim without a test, outside evidence verified by viva, exam date closer) |
| Negative controls | 5 | Gold: change nothing |
| Out of scope | 5 | Gold: a kind refusal, a partial plan, "ask, don't guess", or stop for consent |

**New hidden fields**: `interest_true` per journey; `interest_phase` (Hidi and Renninger, computed from goal age and outside work); `ive` (interest, evidence on the goal's core cards, and the case: aligned, interest ahead, evidence ahead, both low; thresholds 0.6 and 0.55 [untested]); `goal_events` (a dated timeline for the 3-semester simulator: 12 drift, 2 come back); `term_hours` (3 terms); `psychology`; `gold`. **New visible fields**: `goal.held_since_months`, `outside_evidence`, `preferences.language` and `voice_style`, and per-student facts such as `cpi_target`, `exams_planned`, `optional_subject`.

**Provisional cards.** Quant, UPSC and Higher studies have no frozen cards yet, so `cards_provisional.yaml` adds 16 cards (ids taken from the T041 source map, so each has a mapped source) and 3 journeys, all marked `provisional: true`. When the product lead freezes the list, edit that file and rerun. The check counts a student as plannable two ways: 85% with the provisional journeys, but **68% on the four v1 journeys alone, under the 80% bar**. Only the provisional cards lift it over.

**What the check enforces**: 69 + 63 = 132; the 36 edge cases of research/01b §4.4 each hold on the data in 2+ students across v1 and cohort (2 need the simulator or chat text and are reported as such); every new edge tag holds on its data; group counts; visible files hold no hidden field and no real-shaped course code; every IVE case and interest phase recomputes from the data; 10+ drift and 2+ return; each twin differs from its base only in its lever (and the IVE ones move the case); gold on every judgement group; S1024 matches the PS field by field; Appendix A quotas across v1 + cohort (switchers 8, higher studies 7, UPSC 6, startup 7); 80%+ plannable; byte-identical rebuilds. Planted faults (a hidden field in a visible file, a wrong case, a removed timeline, a twin with two levers) all fail it.

**Not done yet (rest of T037)**: the 3-semester simulator that plays `goal_events` and `term_hours`; events and layer-4 text for these students; the IVE, multi-semester and data quality eval suites. The frozen 63 have no interest, timeline or term hours, so until a derived side file adds them (the `v1_cpi.py` pattern) the 3-semester sim covers only these 69. `evals/adapters/app_rows.py` and stream 5's pull read only the v1 folders; the PRD v2 build's seed loader must read `cohort150/` too, so a judge can pick S1024.

## Assumptions to replace

| Assumption | Replace with | Owner |
| --- | --- | --- |
| Course codes from `origin/wbs/4.1-skill-graph@d279766` (CSE and common first year only; other branches show `courses_outside_kb`) | The merged catalogue | tech-1, tech-3 |
| Elective slots, credit headroom, minor cut-off 7.5, 10-point grade scale (all marked `assumed`) | Stream 3's rules as data (open question "Cut-offs" in `ops/status.md`) | tech-3 |
| Card list (37) | The ratified list (open question "Card list" in `ops/status.md`) | product-lead |
| 20 hours per card at pace 1.0, 20 weeks per semester | Measured pace once the simulator runs | tech-pm |
| Named students: PRD facts pinned (programme, year, semester, CGPA, hours, goal, claims, slots, the skills the PRD states); the rest generated | The PRD if it adds more | product-lead |
| Anchor goals follow I001's totals (4 tech/AI, 3 finance/consulting, 2 civil services); which goal goes to which P-ID is generated | The persona file | tech-pm |

## Open

- **Transcripts, CPI per semester, branches and goals in S001-S060** (decided 2026-11-14, tech-pm): left as they are while T010 freezes them (17 Nov). Cohort v2 fixes them (`evals/cohort/DESIGN.md`, build order 3). Until then, use R001-R031 to test the ordinance rules.
- **Count.** This follows the PRD (`scope.md:27`: "60, plus the 3"). I001 put the 3 inside the 60. The product lead decides; changing it is one line in `generate.py`.
- **Anchors.** tech-pm checks S001–S009 against the persona file outside the repo and corrects them in `anchor_specs()`, never with interview text in the repo.
- **I001 edge cases** are tagged `source: I001` and can be dropped if the product lead says no.
