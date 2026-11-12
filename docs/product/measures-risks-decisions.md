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
| Thirty-five cards is too much question-writing | Trim list in section 15 |
| Anonymity slips in a screenshot or seed file | Run the anonymity script on every shipped artefact; check images by eye |

---

## 15. Open decisions

For the product lead and tech lead. Each has a default this document assumes.

| # | Decision | Default assumed here | Cost of the other choice |
| --- | --- | --- | --- |
| 1 | The third goal family | **Decided 2026-11-11 by the product lead: Design and UX.** | Given up: the PS's own civil-services worked example, and Appendix A coverage is two of four. Civil services is sequenced in Later |
| 2 | Card list (Appendix A) | 37 listed, about 35 after two cuts | Dropping Working in a design tool, Networks, Picking a segment, Getting users and Statistics leaves 32, close to the PS's indicative 20 to 30, at the price of thinner journeys |
| 3 | AI engineer as its own journey | Yes, sharing 7 cards with Software engineer | Folding it into Software engineer removes the cheapest explore-then-converge demo |
| 4 | Which 12 cards go deep on the Board | The list in section 10.1 | None; a choice for the product lead |
| 5 | Medium evidence earns half points | Yes | The prototype pays 10 either way |
| 6 | Mock rounds in the MVP | Text-based, rubric-scored | Leaving them out weakens the PS's placement-readiness example |
| 7 | Cut-offs for strong and medium grades | To be set from the institute's grading scale | none |
| 8 | Build-order dates | Section 10.2 | none |
| 9 | Wing owners | Not set | Nobody can start |

---

<!-- /prd:17 -->
