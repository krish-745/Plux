---
name: design
description: How we design interface, interaction and copy. Load before designing or building any screen, component, interaction, motion or in-product copy; when reviewing UI; or when choosing between chat and a structured control.
---

# design: AI-native, not a chatbot with a sidebar

UX is 15% of the score, and it's how judges see personalisation, adaptation and mastery (another 45%, `docs/PS.md` section 7). If they can't see it, it didn't happen.

## Where to look

- The brief and the rubric: `docs/PS.md`.
- Reading list and patterns: `docs/reading/design.md`.
- The product lead's taste rules: `references/taste.md`. Read it before building or restyling any screen.
- The anti-slop floor: `../impeccable/reference/craft-floor.md`. Read it yourself, unprompted, before any UI edit; nobody needs to type `/impeccable`. Its Refuse list (no eyebrows, gradient text, glow or hard shadows, icon-heading-text card grids, hero-metric templates) applies on top of `references/taste.md`; our taste and the committed look win where they differ. Never run impeccable's `scripts/impeccable` launcher (it downloads a binary); `scripts/slop-hook.sh` runs its mechanical checks after every UI edit instead.
- Direction before polish (brand, type, colour, three real options, and `pnpm shots:diff` to review the change): `references/direction.md`.
- Inspiration and reference products: `references/inspiration.md` (the reference learning app's core tabs, AI video call and newer features first).
- Copy: the `copy-voice` skill and `scripts/copy-lint.py`.
- The product itself: whatever the team has agreed so far (`docs/product.md`; PRD v2 in `docs/prd_v2/` is a draft until the product lead agrees it, D008). Ask before assuming a screen or feature exists.

## Checklist for every screen

- **Desktop only.** Funda is a desktop app: design for 1280–1920 px wide windows. No phone layouts, no mobile breakpoints, no touch-first variants, no phone shots in a walk.
- **The student can act here,** not just read.
- **Objects, not chat.** Plans, gaps, changes and beliefs are things on screen. Chat steers them; it never replaces them. Context comes from what's selected.
- **Agent changes are visible and reversible:** a diff, a highlight, one-tap undo. Ask for confirmation only on high-stakes changes (goals, constraints, sharing).
- **Evidence is one tap away,** and every estimate of what the student knows says how sure it is.
- **Think before reveal.** Predict, attempt or recall comes before any answer (`docs/reading/learning-science.md`).
- **Every state designed.** Empty, error, offline. A loading state names the step it's on. Every action is acknowledged within about 400 ms.
- **Quiet by default.** Focused work has no sidebar, feed or notifications.
- **Has a job.** Name what the student gets from it and the check that proves it, or cut it.
- **No guilt, no traps.** No streak nag, no "wait, don't go".
- **Bundled, not fetched.** Fonts, icons and scripts ship with the app (PS section 5).
- **Show it to a judge in 30 seconds,** or simplify.
- **One framework across tabs.** Every core tab shares the header, type and spacing system before any tab gets its own polish.
- **Sessions have a shape.** A voice check, mock or Just talk has an opener, free turns and a close that code triggers. Mistakes cost nothing mid-session; feedback comes after. Waits get a thinking pose, not a spinner.

## Craft rules

The exact numbers (durations, curves, hit areas, type scale, contrast, copy patterns) and the review checklist are in the `ui-craft` skill. Load it whenever you write CSS, motion or in-product copy.

- Motion under about 300 ms for frequent actions, ease-out on enter, transform and opacity only, and motion that shows cause and effect.
- One visual grammar: shape means type, colour means state, motion means cause and effect. Decoration that doesn't explain is cut.
- Labels beside icons. States are named in words.
- Progressive disclosure: each view answers one question, and groups stay around ten items.
- Everyday units ("10 min, a bus ride"), never raw numbers alone.
- Design the session's peak and its end; people remember those.
- Offer two or three variants to pick from rather than one finished answer.
- Generate bespoke UI only when a fixed layout can't serve, and budget its latency.
- Diagrams in docs and slides: Mermaid with plain-text labels, the detail in a table beneath.

## Taste reviews and data

- Taste (screens, visuals, lesson scripts, copy) is scored by the `fresh-eyes` agent against reference products, then a person signs off. Method: engineering skill `references/evals.md`.
- Bring what students did (task success, time on task, where they got stuck) to every design review, not opinions. Measure again after each change.
- Propose a 30-minute clickable prototype or a paper test with 3 students over a long debate.
- Take inspiration from shared screenshots for layout, pacing and tone only, never as a technical recommendation.

Open design questions live in `ops/status.md`. Product and UX calls go to **the product lead**; anything needing new backend state, also **the tech lead**.
