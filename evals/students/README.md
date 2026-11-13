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

- **Count.** This follows the PRD (`scope.md:27`: "60, plus the 3"). I001 put the 3 inside the 60. The product lead decides; changing it is one line in `generate.py`.
- **Anchors.** tech-pm checks S001–S009 against the persona file outside the repo and corrects them in `anchor_specs()`, never with interview text in the repo.
- **I001 edge cases** are tagged `source: I001` and can be dropped if the product lead says no.
