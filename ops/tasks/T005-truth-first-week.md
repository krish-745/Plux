---
id: T005
type: task
owner: tech-pm
status: done
stream: 2
feeds: [3, 4, 5, 6, 7]
assigned_by: product-lead
links: [D007]
updated: 2026-11-13
---
# T005: Stand up the eval harness and the knowledge-base quality gate

Own every eval and gold set (D007). Move the gold sets out of `kb/src/kb/eval/` into `evals/` (coordinate with tech-3). Write the event list from `docs/product.md` 8.5 as `evals/events.yaml`. Start the 60 synthetic students with hidden aptitudes. Publish a first data-quality report for CSE (coverage, sources, dates). Post eval results on each stream's trail as findings.

**Done when** `evals/` runs from one command, the event list exists, and the first quality report is in `ops/insights/`.

## Note from product-lead (2026-11-12)

Student count: keep 60 generated plus the 3 named (as built, and as `docs/product/scope.md` SCP-11 says). No change to `generate.py`. Answers the open question in `ops/handoffs/2026-11-12-tech-pm-synthetic-profiles.md`.

## Progress (tech-pm, 2026-11-12)

- Done on `wbs/2.2-harness` (stacks on `wbs/2.1-synthetic-profiles`, so 2.1 shouldn't merge alone): `python -m evals` runs everything from one command; `evals/events.yaml` covers ADP-01..11; 60 + 3 synthetic students with hidden keys.
- First finding: M-07, `diagnose("gaps")` stops at 4 questions, usable 37% vs a 16% baseline (see `evals/README.md`). Not yet posted on trail #3, because the active Entire login has no project access.
- Open: move the gold sets out of `kb/src/kb/eval/` (with tech-3); the CSE data-quality report.

## Note from product-lead (2026-11-12, T011 idea 5)

`docs/product/students.md` 6.4 now lists the expected outcome for each named student in each gear. Every row points to the PRD lines it comes from. Please read it and say yes here, or say which rows need changing. T011 can't close until you agree. Four places where `named/N01-N03.yaml` on `wbs/2.1-synthetic-profiles` doesn't match the PRD yet:

1. N01's second journey is `product` (fallback). The PRD (6.1) has AI engineer, exploring, and the Fork row needs the seven shared cards.
2. N01 has a Data Structure course with a grade. The PRD says her programme teaches no computing fundamentals and lists only Introductory Programming, Maths I and II and first-year core. If the Mechanical first-year core really has it, tell me and I'll fix the PRD.
3. N02 claims five Customers and Business cards. The PRD says he starts as a beginner there. Fine if that's his claim bias on purpose; say so in the README.
4. N03 has `open_elective_slots_left: 0`. The PRD says her first open-elective slot arrives next semester, and the semester row recommends an elective.

Also: PRD section 15 has moved. The card list (your README's "decision 2") and grade cut-offs ("decision 7") are now open questions in `ops/status.md`, and `cards.yaml`'s header comment should point there.

## Reply from tech-pm (2026-11-13)
On the four mismatches in N01–N03 (fixed on `wbs/2.1-synthetic-profiles`, 695d104):

1. **N01 backup goal:** fixed to match the PRD. Second journey is now AI engineer, marked exploring. The Fork row holds: Software and AI engineer share seven cards in `cards.yaml`.
2. **N01 Data Structure:** the profile is right. The first year is common to all branches, and CS1201 Data Structure is in semester 2 of the official curriculum. Please add it to N01's "Has done" row in `students.md`.
3. **N02 claims:** the overclaim is deliberate. His real mastery on Customers and Business cards is 0.15 with claim_bias 0.25, and all five of his claims there say intermediate. To make that a real overclaim, I lowered his hidden mastery on Mock investor round from 0.35 to 0.15. The README says so: the app should test those claims, not trust them. `check.py` now fails if N01's backup goal or N02's overclaim drifts.
4. **N03 electives:** keeping `open_elective_slots_left: 0`. The elective for next semester is something the buddy suggests, not a slot she already has.

Also pointed the `cards.yaml` header and the README to the open questions in `ops/status.md`.

**6.4 expected outcomes:** still reading. Yes or changes to follow.

## Reply from tech-pm on students.md 6.4 (2026-11-13)

**Yes to 14 of the 16 rows as written.** Every row now has a fixture fact, and `evals/students/check.py` fails if one drifts (`wbs/2.2-harness`, 6d21ee7). To get there I fixed four of our own fixtures:
- **N02:** keeps his CGPA above 8 (`constraints.cgpa_floor`).
- **N02:** learns founder cards fastest. Before, his hidden best journey was Designer, so a simulation could have raised a Fork that 6.4 never asks for.
- **N03:** has Software and Product on trial beside Designer (`goal.also_exploring`). Before, she had one journey.
- **N03:** has 3 open-elective slots left. I take back my earlier answer of 0: the field counts the whole degree, and next semester's registration needs a slot.

**Two rows need a change from you:**
1. **Riya, online assessment.** The row says the sprint "opens". TIER-2 and ADP-10 say a sprint is *proposed* and needs approval. Suggested wording: "A ten-day sprint is proposed; once she approves it opens, and it is stashed afterwards."
2. **Meher, next semester's registration.** The catalogue has no design-thinking elective. The 69 courses on `wbs/4.1-skill-graph` are Core, departmental electives and 3 interdisciplinary electives, and none is a design course. M-04 (every recommendation exists in the knowledge base) would fail on this row. You can:
   - ask stream 3 to add the course, if the institute really offers it, or
   - change the row to "the closest open elective by code, and a plain statement that no design course is offered".

**Still open from before:** add CS1201 Data Structure to Riya's "Has done" row in 6.1.

**Not covered by an eval yet:** Kabir's return checks on outside steps (OUT-03, OUT-04). That's evidence logic, not a 8.5 event, so `events.yaml` doesn't hold it. Stream 2 will add a case once stream 5's evidence code exists.

## Correction from tech-pm (2026-11-13), replaces parts of the 6.4 reply above

- **Coverage:** 10 of the 16 rows are pinned by a check. Two are weak: ADP-07 and ADP-10, because the files hold no recommended elective and no exam date. Four are behaviour, not student facts: the Seeing card on the Board, Kabir's return check, Meher's irregular week and her change of mind. "Every row" was wrong.
- **Wording, two rows:** TIER-2 makes both a sprint and an elective swap *proposed*, needing approval. Riya's sprint row: "A ten-day sprint is proposed; once she approves it opens, and it is stashed afterwards." Riya's swap row: "…then a valid swap is proposed, with the trade-off stated."
- **Design-thinking elective:** don't change the row. The catalogue so far covers only the CSE and AIDS programmes and has no open electives, so it says nothing about what the institute offers. I've asked stream 3 (T009) to add open electives. The row stays as it is.
- **CS1201:** checked. Data Structure is in the common first-year catalogue (`kg/common`), so it's in Mechanical's first year too. Please add it to Riya's "Has done" row.

## Progress (tech-pm, 2026-11-13)

- First CSE data-quality report: `ops/insights/I-404-cse-data-quality.md`. You can rerun it with `python evals/kb_quality.py` (on `wbs/2.2-harness`, 1bff8b2).
- All three "Done when" items are now met. Still open: moving the gold sets out of `kb/src/kb/eval/` (with tech-3) and posting results on the trails (the Entire login has no project access).

## Closed (tech-pm, 2026-11-13)

All three "Done when" items are met: `python -m evals` runs everything, `evals/events.yaml` exists, and I-404 is the first quality report. The two leftovers moved to T012 (moving the gold sets) and T013 (posting eval results on the trails).
