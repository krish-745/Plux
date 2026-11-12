---
stream: 1
owner: product-lead
sections: "§13, §14, §15"
read_when: "You write an eval (13 measures), weigh a risk, or settle an open decision"
depends_on: "scope"
---
<!-- prd:17 -->
## 13. Measures

All targets are [untested] until we have runs or real students.

**M-01** **North star.** Readiness gained per student per week, on open journeys.

| ID | Measure | Target | How we check |
| --- | --- | --- | --- |
| M-02 | Time from sign-up to first proof | Under 10 minutes | Hallway tests with 5 students |
| M-03 | Plans valid against every rule | 100% | All 60 synthetic students, every run |
| M-04 | Recommendations that exist in the knowledge base | 100% | Same |
| M-05 | Mastered content reassigned | 0 | Same |
| M-06 | Same input, same plan | 100% | Re-runs |
| M-07 | Questions to a usable diagnosis | 12 or fewer | Simulated students with known ability |
| M-08 | Same answer, same grade | 10 of 10 | Re-grading |
| M-09 | Events in section 8.5 that produce a change with a reason | 11 of 11 | Time machine script |
| M-10 | Changes approved without "Not this" | Report it; no target yet | Hallway tests |
| M-11 | Students following their plan for 4 or more weeks | Report it (PS example metric) | Needs real users |
| M-12 | Student-rated usefulness of recommendations | Report it (PS example metric) | Hallway tests, survey |

**M-13** **Guardrails.** Share of next steps the student chose over the suggested one (autonomy); share of sessions ending in a check (it should not become a reading app); flags per hundred lessons.

We do not use streak length or time in app as a success measure.

---

## 14. Risks

"It is demo day and it failed. Why?"

| Risk | Cheapest protection |
| --- | --- |
| A judge adds a course in admin and the plan ignores it | Make this a scripted demo beat from slice 2 onward, tested on every build |
| A live lesson is poor or slow in front of the panel | Stock scenes for all 12 deep cards; component answers computed by code |
| The Board absorbs the whole team | Depth is capped at 12 cards. Slices 1 to 3 need one card type working, not twelve |
| Non-technical cards (Product, Designer) cannot be graded as firmly as technical ones | Use computed checks wherever a rule exists (contrast, spacing, target size); lean on keyed questions and milestones elsewhere; be open that rubric-graded evidence is medium strength |
| Design content sits mostly outside the institute's catalogue | Openly licensed design guides already in the data plan; links with our own summaries for the rest; the partial route, stated honestly, is what Adobe asked for |
| A design journey reads as flattering a panel that builds design tools | It is one of four journeys on the same loop, and the demo leads with the student's problem, never the tools |
| Explore then converge has no outside evidence | Section 5.9; the Fork is required by the PS regardless |
| Points and streaks read as unserious to the panel | Points come only from proof; lead with readiness, not points |
| Thirty-five cards is too much question-writing | Trim list in the card-list question, `ops/status.md` |
| Anonymity slips in a screenshot or seed file | Run the anonymity script on every shipped artefact; check images by eye |

---

## 15. Open decisions

Moved out of the PRD (T011 idea 7). The one settled row is D012 (`ops/decisions/D012-third-goal-family-design.md`): the third goal family is Design and UX. The open ones, each with the default this document assumes, are in the open questions of `ops/status.md`. Wing owners are settled by D007's streams.

---

<!-- /prd:17 -->
