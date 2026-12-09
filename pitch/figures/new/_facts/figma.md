# Figma facts (read-only, for pitch)

Sources: FigJam board `odoLAIUeEpwvHiPvsrKptQ` (node 0:1, read via get_figjam; output was truncated after roughly node 88:845, so the last sections are partial). Design file `F8FJBsLjFxtmemtw3IlWo3` (node 8:40, read via get_metadata). Sticky-note author names stripped. Board notes are research notes dated 10 to 12 Nov 2026, not verified claims.

## Competitors

| Name | Category | What the board says (node) |
| --- | --- | --- |
| Adobe Learning Manager (ALM) | Corporate LMS, Adobe | Catalogue, paths with prerequisites, skills, quizzes, analytics. 2026 AI Assistant (cites sources) and Learning Path Agent (goal + time > path). Most AI is beta or top plan. Company catalogue only, no re-plan from quiz results. Made for employees, not a semester (27:433, 27:452, 68:755 section). Closest rival (72:1045) |
| Udemy | MOOC | AI Assistant in lecture; no goal or plan; nothing knows college rules (17:117) |
| Codecademy | Coding learning | 3-question goal quiz, goals too generic; AI sits beside the exercise; message-capped free AI (17:161) |
| Brilliant | STEM learning | Tutor gives hints, not answers; XP is not readiness (17:205, 20:304) |
| Khan Academy | Non-profit learning | Per-skill mastery map, free, no paywall seen; no AI tutor for India account; not tied to a degree (17:234, 20:308) |
| LeetCode | Interview prep | Study plans, no diagnosis, AI paid (20:312) |
| StudyFetch | AI study tool | Level check > plan + cram mode; generic content; paywall (20:316) |
| StudySmarter | AI study tool | Asks uni and exam date; ~20 screens then paywall (20:320, 17:112 area) |
| Quizlet | Flashcards | Exam flashcards, no plan (20:324) |
| Anki | Flashcards | Spaced reviews, manual cards, no goal (20:328) |
| Notion | Organiser | AI drafts a planner, not a tutor (20:332) |
| Google Classroom | LMS | Institute deadlines in one list, no personal path (20:336) |
| NPTEL + SWAYAM | Govt MOOC | Courses that count for credit; no path; low completion (20:340) |
| MIT OCW | Open courseware | Syllabi with prerequisites, content only (20:344) |
| Physics Wallah | Exam coaching | Exam batches and test series; batch is the only personalisation (20:348) |
| ChatGPT | General AI | Diagnoses and quizzes on request; forgets, no institute data (20:352) |
| Gemini | General AI | Asks what you know, then guides; no plan, no record (20:356) |
| NotebookLM | AI on sources | Answers from your sources; no curriculum (20:360) |
| roadmap.sh | Learning roadmaps | Goal > ordered path; same map for everyone (20:364) |
| Wondering | AI course builder | 3 questions > first lesson; any topic, no syllabus (72:1026) |
| DataCamp | Data learning | AI chat plans by hours a week; plan not saved or re-planned; hints cost 30 XP; no syllabus or credits (68:511) |
| Sololearn | Coding learning | Daily time level (5-20 min) plus "Check with AI"; fixed course; paywall after onboarding (68:630) |
| Educative | Interview and coding | AI Tutor plans from hours + exam date; 3 free AI tries; plan is a chat reply, not saved (76:1073) |
| Mimo | Coding learning | Comeback flow, no intake on web; AI paid; leagues; timed discount (76:1180) |
| Scrimba | Video coding | Explain tool (2:380, minor) |
| Coursera | MOOC | Onboarding, personalised recommendations, AI section (2:189) |
| Duolingo | Language | Goal and commitment questions, gamified (2:239) |

## Positioning axes

The board does not draw a 2x2. Axes it implies (from the notes, node 72:1030 and 27:640):

- Generic goal vs institute rules (catalogue, prerequisites, credits, eligibility). Our side: institute rules.
- Static plan vs re-plan after a miss. Our side: re-plans, with the reason shown.
- Streaks and XP vs proof per skill. Our side: proof per skill card.
- Help free vs help paid or costing points. Our side: help is free; it weakens the proof.
- Positioning line (29:640): "Not 'AI on an LMS'. Learn anywhere, prove here: one plan built on your institute and your proof." Also 29:644: "The PS is the contract. ALM is context, not a spec."

## Feature grid

No tick grid on the board. The nearest thing is per-product Pros and Cons boxes (17:159, 17:160, 17:203, 17:204, 17:232, 17:233, 17:255, 17:256) and sticky lists with "best at / gap" (20:295 section). Treat these as the team's notes, not as a checked matrix. Recurring gaps flagged across products:

- No product tested re-plans after a miss and says why (20:226).
- Nobody uses the institute: courses, prerequisites, credit caps, eligibility (20:222).
- Mastery shown as streaks and XP (20:230, 20:282).
- Plans are chat replies, not saved or tracked (68:614, 76:1164).
- Paywall right after onboarding (20:238, 68:652).

## Journeys and personas

Journeys are screen sequences per product (frames under 17:117 Udemy, 17:161 Codecademy, 17:205 Brilliant, 17:234 Khan; 68:511 DataCamp, 68:630 Sololearn, 68:755 ALM, 76:1073 Educative, 76:1180 Mimo, 88:798 "Wondering, deep"). Pattern: onboarding (2 to 5 questions) > home > course or lesson > AI help > progress.

Wondering deep dive (88:798, 12 Nov): a student-persona walkthrough. Goal "DS mid-sem in 3 weeks", 15 min a day. The course was built around tracing and extra time on BST and hashing, but at the end it stayed the 3-week plan after the user asked for a 3-day update. Free tier hit a 10-chat-a-day wall (88:843). Use only as a negative example.

Our PRD journey as the board frames it (20:378 to 20:398, 72:1041): first proof within 10 minutes of sign-up; plan from the catalogue with the rule named; re-plan after a miss in one change card; readiness shown as proof; hint first, sources cited; plan fits exam dates and weekly hours.

Demo flows to win (27:606 to 29:634): "Why this?" (goal, card, my level, rule, source, check); weak Recursion check > prerequisite card > re-test passes; ask for an elective that does not exist > "not possible", rule named, best valid option.

User research notes (27:550 to 27:566): Capterra ease-of-use 3.9/5 for ALM; complaints about admin pain and mobile; a great resource is useless if students cannot find it; test on phones first.

## Other diagrams

- SWOT, us vs ALM (27:571 section): strength = institute's rules and proof per skill; weakness = ALM is mature, we are a prototype, and everything rests on one institute's data; opportunity = nobody plans electives and minors inside the rules; threat = judges hear "AI path" and think Adobe ships it (27:592).
- Competitive synthesis (20:215 section): six-step PS loop (Assess > Personalise > Learn > Practise > Adapt > Demonstrate mastery).
- Evidence stickies (20:404 to 20:412): RCT with 334 students, AI tutor +0.23 SD, another study (2,379) found harm, design decides; UGC allows up to 40% of credits via SWAYAM; SWAYAM completion about 4% (secondary source). Verify before use.
- What research means for the PRD (72:1030 section, 11 Nov): table stakes vs moat vs gap; "Don't copy" list (paywall, streaks as mastery, leaderboards, tour pop-ups); "Nobody does explore-then-converge. The Fork is unique but untested" (72:1065); risk that judges read "AI path" as "Adobe ships this" (72:1069).
- Code-block (61:769) and a RAPTOR embed (2:380) exist; no content for the pitch.

## Design file frames

File F8FJBsLjFxtmemtw3IlWo3, node 8:40 "Flows · Screens". Three top-level frames returned (metadata only, no screenshots taken):

- 10:2076 "06 Arena · Studio" (1920x3173). Sections: A Arena home (`#arena/...`, riff `/riffs/arena/v2`); B Studio with Sheet, Canvas, Pad; C Talk rooms (Pitch · an angel, Technical round). Footer: PLUX · V2-FINAL-DEMO. Marked "V2 · 06 DEC 2026".
- 12:2586 "04 Flows" (1920x2292). A First run > core loop: 01 Meet Plux (`riffs/onboarding/v4`), 02 Today (`riffs/today/v3`), 03 Start 10 min, 04 Work it out (`mvp#board`), 05 Proof becomes a card (`riffs/cards/v2`), 06 Ask Plux what's next (dock). B Plan, keep, show: Plan the trail (`riffs/plan/v3`), Everything you kept (`riffs/notebook/v2`), Your pass (`riffs/you/v2`).
- 12:2648 "05 Screens" (1920x2192). Spec strip (viewport 1440x900, hit target 44, focus ring 2, card radius 24, press scale .97 140ms, ease settle). Screens: Onboarding, Today, Today in session, Plux dock open, Plan, Board, Notebook, You, Cards.

Frames 01 to 03 of the design file (named in the request) were not returned as children of 8:40. Only the three frames above came back. Check the file for others if needed.
