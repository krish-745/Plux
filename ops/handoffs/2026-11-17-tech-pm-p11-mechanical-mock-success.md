---
handle: tech-pm
date: 2026-11-17
branch: wbs/2.5-prototype-1-1
feeds: [5, 7, product-lead]
---

# Prototype 1.1: Mechanical, mock test, new look, success you can see

Asked for by the product lead on 17 Nov. Commits 498cb92e through 1242a80a on `wbs/2.5-prototype-1-1`.

## What changed

- **One command.** Running `docker compose up` at the repo root starts prototype 1.1, because the root file now includes `prototype/compose.yaml`. This replaces the phase-0 scaffold in stream 7's file, at the product lead's request; stream 7 owner, please confirm.
- **Mechanical students get their own curriculum.**
  - The planner graph merges CSE and Mechanical. Each student is planned against their own programme's courses: 13 Mechanical seed students now get mostly ME courses and a full week. CSE students are unchanged.
  - Onboarding now offers Mechanical. Earlier core courses, the subjects checked and the profile all follow the chosen programme.
  - Students on programmes with no curriculum in the knowledge base keep the CSE catalogue, as before.
- **Timed mock test (PS 2.4).**
  - One question per screen, with a timer, and the result shows question by question. It is 20 minutes, one question from each practised topic, up to 8.
  - It unlocks after 3 practised topics. Answers are graded on the server and recorded as `final_exam` evidence, the engine's heaviest signal, followed by one re-plan.
  - Skipped questions record nothing. A test finished over time counts at practice weight.
  - The Path has a "Mock test" stop.
- **New look.**
  - Dark navy and lime theme, with dark as the default and a light mode.
  - Bundled Nunito font, headings at weight 600.
  - In light mode the primary colour is darkened to pass AA contrast.
- **Fundu, the study buddy.**
  - Original SVG art with five moods. It appears on home, the finish screens, loading states, onboarding's reveal and the mock test.
  - Its lines are fixed templates. A test checks them for guilt words.
- **Success you can see.**
  - When a submit proves a topic, the student gets a "Topic proven" moment.
  - Each topic shows its road to proven in words, e.g. "Left to prove: 1 more check".
  - New "Closest to proven" card.
  - The readiness ring and bar show work in progress beside proof.
  - Eight milestones, computed from the answer record. Nothing new is stored.
- **Diagnostic.** It now shows "Question n of at most 8" with a progress bar, and one line explaining why it ends early.

## Stream 5 owner: please read

`prototype/api/programmes.py` wraps four planner functions at startup, the same way the belief variant does: `macro.requirements`, `macro.solve_macro`, `verify.verify_plan` and `micro.build_week`. The first three get a view of the graph holding only the student's own programme's courses.

`build_week` drops reading-only blocks into `deferred` when a week falls under the 60% active-practice share. Some Mechanical topics have notes but no questions, which is why this is needed.

If you would rather have these as engine parameters, file a task and I'll move them.

## What we found

- **The proof bar is hard to reach in one week.** A strong simulated week (112 answers, most right) proves 0 topics, and readiness reads 0%. One topic has 14 of 15 right and ability 0.82 against a bar of 0.85. The screens now show how close each topic is. Whether the bar or the ability prior should change is a stream 5 and tech lead call; I did not touch it.
- **Mechanical gaps.** `kg/me/goals.json` is empty, and many Mechanical topics have no auto-gradable question yet.

## Not done or not verified

- A real 390 px phone check. Headless Chrome can't go below about 500 px; 520 px looks right.
- Light-mode screenshots.
- A /humanizer pass on the new student copy: the buddy lines, the celebration, the mock test screens and the milestone names. Product lead, over to you.

## First thing next time

Check the full test and `cost_latency` result for 1242a80a; it's in the session notes. Then rebuild the stack at seed.

## Update (end of session, 7da6f52c)

- **Checks.** Full suite: 248 passed and 1 failed. The failure was the admin credit-edit test, which edited a CSE course on S010, a Mechanical student. It's fixed in 7da6f52c and the test file passes now. `cost_latency` passes.
- **Root compose.** `docker compose up --build` at the repo root starts the stack, and every page answers.
- **Proof is reachable.** One block of right answers proved both 99% topics on the live stack, and `proven_now` named them.
- **Mock test is locked on the server too.** It returns 409 until it unlocks, and only the questions it served count. Ungradable questions are never offered; one had been recorded as an exam miss.
- **Light-mode proof colours** now pass AA as text.
- **Still not done:** a real phone check (the Chrome extension wasn't connected) and the product lead's /humanizer pass.
