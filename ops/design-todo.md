# Design to-do

The product lead's list of what's left in product design on `/mvp`, and the skills we'll apply. Each item says what to build and why, so a fresh thread can pick it up without the earlier chats. Last updated 2026-11-14.

Check an item off when its screenshots have been reviewed, not when the code lands.

**Where each branch stands (2026-11-14):**
- `wbs/1.3-holo-card` (5ecd20f): H6, H3, H5, the pack polish and the Core tag are done. The hand-over is `frontend/src/mvp/holo/HANDOVER.md`.
- `wbs/1.2-plan-you-screens`: the ring and locked tiles are done.
- `wbs/1.1-ui-prototype`: paused by the product lead. Phone and Landing are later.
- Nothing is merged to main. Holo and the UI thread both edit `CardFront`, `CardBack` and `mvp.css`, so merge holo first, then rebase the UI thread.

## Ground rules for every item

- **Desktop first (product lead, 2026-11-14).** Work on desktop /mvp only, on the core screens: Board, cards, Home, Plan and Fork. Phone layouts and the Landing page are **later**. Skip any phone or Landing item below until the product lead says otherwise.

- **`/` stays frozen.** Everything new goes on `/mvp`, behind `useMvp()`, styled in `src/mvp/mvp.css` with `mv-` classes.
- **Build on the original Board look.** Extend it; never rebuild it.
- **Review rules R1–R7:**
  - R1: no stacks of identical dark rows for fewer than 5 items.
  - R2: give a reason once.
  - R3: tappable things look tappable, with one main action per view.
  - R4: one left edge.
  - R5: show objects (cards, drawings, rings), not text rows.
  - R6: no thick coloured stripes on the left edge.
  - R7: check details zoomed in at 2x.
- **Hover** lives inside `@media (hover: hover)` and takes 150ms. Press shrinks to 0.96, and icons use a 1.5px stroke.
- **A card has 5 states**, one of which is "You said so".
- **Small card, big card.** The small card is `CardFront`. The open card is `CardBack` (`src/mvp/CardBack.tsx`): the bar, evidence, courses, resources and the next check.
- **Home caps:** 4 Coming up rows, 5 cards in the hand, 3 change cards.
- **Before calling it done:** run `pnpm typecheck`, `pnpm test` and `pnpm build`, and take screenshots at 2x on desktop and on a phone.
- **Every thread works on its own `wbs/` branch.** Nothing merges to main without the product lead.

## Skills to apply

Install by cloning the repo and copying the markdown into `.claude/skills/`. Never run `npx skills add`: CLAUDE.md doesn't allow running downloaded code. Read each skill before copying it.

| Skill | Source | What we use it for |
|---|---|---|
| tactile-design | github.com/kosta4a/tactile-design (MIT) | Small, crisp shadows (on dark: a step lighter with a hairline edge), press amounts (0.97 buttons and pills, 0.99 cards and rows, 0.94 round icons), hover that only changes colour, 44px tap targets, 16px text in inputs, dialogs that become bottom sheets on phones, one focus ring |
| emil-design-eng | github.com/emilkowalski/skills | The base layer. Decide whether something should animate at all (the more often people see it, the less it moves). Custom ease-out `cubic-bezier(.23,1,.32,1)`, tooltips that wait only for the first one, Before/After/Why reviews |
| animate | same repo | Each new animation. Never scale from 0 and never ease-in. Closing is faster than opening (e.g. 300ms in, 150ms out). Interruptible, with a reduced-motion version |
| choreograph | same repo | Things that move together. Each element is the lead, support or a detail. Staggers of 30–80ms, under 300ms in total |
| apple-design | same repo | Dragging that follows the finger 1:1 and responds on pointer-down. A flick carries its momentum (deceleration 0.998). Springs that pick up from where the element is now |
| find-animation-opportunities | same repo | A read-only audit: where motion explains a change, and what should stay still because people see it often |
| learn-taste | same repo | Turns the product lead's corrections into rules with reasons. Point it at `.claude/skills/design/`, not a new DESIGN.md |

**How they fit with ours.** Where one disagrees with Funda's look or our `design` and `ui-craft` skills, ours wins. Keep Funda's fonts, dark ground and type weights, and skip the light-mode rules. Tactile says hover only changes colour, but our hover chip stays as a shortcut. The same information also appears on the card back and on focus.

**Order.**
1. Run find-animation-opportunities over every `/mvp` screen and get the list.
2. Do the tactile pass across `mvp.css`.
3. Use animate for each new motion.
4. Use choreograph for the card flip, the pack opening and moves between screens.
5. Use apple-design for dragging and flicking cards in the hand and the pile.
6. Run learn-taste at the end of each review session.

## Holo card: 3D, flip and opening

Branch `wbs/1.3-holo-card`. Cards fly from their slot into an open view with a holographic foil. The flight, the foil and a dashed outline left in the empty slot are done. The reference for the feel is holo.yashb.xyz.

- [ ] **H6, 3D icons.** Done in dc74a9f: a clear lift, a silhouette shadow, ease-out both ways, a crisp 1.5px stroke, and faded art lifts with no shadow. Still open:
  - On Recursion, the tilted outer square looks stepped at 2x in headless Chrome. Check it in a real browser. If the steps are real, draw that square as a filled path instead of a stroke. Leftovers:
  - The dead `.mv-open` CSS in `mvp.css` goes to the UI thread.
  - No phone capture or 20-card performance trace yet.
  - Wrap the drawing in the middle of a card in a `<HoloDepth>` wrapper. On hover and on keyboard focus, the drawing lifts off the card face.
  - How it's built: a perspective parent and layers pushed forward in 3D. Pointer parallax follows the card's tilt, and a shadow underneath grows as the drawing rises.
  - Where: the board grid, the Week strip and the pile.
  - Split each drawing into a back and a front layer where its art allows.
  - Reduced motion: no lift, only a slight brightening.
- [ ] **H2, readable text.** The foil runs under the text and makes it dirty. Keep the foil off the text area, or put a plain plate under the text. Report contrast numbers of at least 4.5:1.
- [x] **H3, flip to the back.** Done in 3785a84, with the back polished in 2b28299: Resources section, plain dot chip, no Core tag, "See front".
- [x] **H5, pack opening.** Done in acebd78: a foil pack, a tear you can drag (or it tears itself), the ribbon, 36 confetti pieces, the card rising and turning to its back. Skip with a click or Esc, and reduced motion fades in instead. Polish left:
  - Done in 0be6ef6:
    - the drawing is embossed on the pack;
    - the auto-tear waits 250ms, so the whole sequence takes about 1.85s;
    - skip snaps the flight.
  - Left: no reduced-motion capture yet.
- [x] **Core tag hidden on fronts.** Done in e87d1c7. The row keeps its height, so cards line up. Possible follow-up: use the empty top space for something useful, or let the art move up.
  - The open card flips from `CardFront` to `<CardBack skill={skill} proof={proof?} />`. CardBack fills its holder with `position:absolute; inset:0`.
  - Point `openSkillCard` at `openSkill` and remove `OpenCardStatic`.
- [ ] **H4, background.** The background behind an open card is too weak. Make it darker with an 8px blur. Esc and a click outside close it, and focus goes back to the card you opened.

## Home, Board, cards, Fork, Admin, onboarding

Branch `wbs/1.1-ui-prototype`. This thread owns `mvp.css` and `shots.mjs`. The latest hand-over note is `side-session-notes/…/ui-prototype-handover.md`.

**Leftover review fixes**
- [ ] BP4, B8–B10 and HP1–HP3. Their details are in the hand-over note.
- [ ] **Core tag.** Hide the default "Core" tag. Only Supporting, Stretch and Milestone get one, since a tag on every card says nothing.

**Board**
- [ ] **Picker.** The Board's picker becomes a hand of the new `CardFront` cards, fanned like a hand, not a list.

**Fork**
- [ ] **Contrast.** "Shift to product engineering" is hard to read.
- [ ] **Dock.** The dock overlaps or misaligns. Fix it.

**Landing**
- [ ] **Toolbar.** The toolbar is cut off at the edge.

**Onboarding**
- [ ] **Screenshots.** Add onboarding to `shots.mjs`, so every review covers it.
- [ ] **Steps.** Ask for the semester and the hours per week. A student who leaves part-way comes back to the step they left.

**Empty and first-time screens**
- [ ] Every screen needs a state for a new student with no data. Show one ghost card or drawing and one action, never a blank area or a "No data" line.

**Change cards**
- [ ] **What a card shows.** When Funda suggests a change, the card shows the before and after: readiness % and hours per week.
- [ ] **"Not this".** It asks why, with 3–4 quick reasons. The reason feeds the next suggestion.
- [ ] **Cap.** At most 3 change cards at once.

**Journeys**
- [ ] **A ring for each journey.** Each journey gets its own readiness ring, with a small trend arrow showing up or down since last week.
- [ ] **"Counts for 2 goals".** A tag for a card that moves two goals forward at once.

**Admin**
- [ ] **Preview before saving.** Before saving a change, show how many students it touches and how their plans shift.
- [ ] **Phone layout.**

**When things go wrong**
- [ ] **Offline.** A banner, while what's on screen stays usable.
- [ ] **Failed save.** It says what didn't save and offers to retry.
- [ ] **Lesson not ready.** It says when the lesson will be ready, plus something to do meanwhile.

**Streaks**
- [ ] Wording for streaks and freezes, kind rather than guilt-making. A freeze is something the student uses, not a failure.

**Milestone cards**
- [ ] **Card backs.** Milestone cards get their own card back, saying what the milestone unlocks and which cards led to it.

## Plan, Journey, Degree, History, You

Branch `wbs/1.2-plan-you-screens`. The Today tab is gone, the header is compact, the Week strip shows piles of cards, and the Journey connector and line art are in. The hand-over note is `side-session-notes/plan-you-judgment-calls.md`.

**Ring and Journey**
- [x] **Ring.** Done in 2fef65b. It reads as a ring now. The track is still faint at 1x and could go a little brighter. Before: the progress ring still looks like a loading spinner. Draw a full track at about 20% paper colour with a 3px arc, so it reads as "x of total".
- [x] **Locked tiles.** Done in c47e7c4. Locked Journey tiles use the locked `CardFront` at 120px, not a grey box.
- [ ] **Connector polish (optional).** Redraw the connector as one SVG path: no seams, no overlapping strokes.

**You**
- [ ] **Tabs and space.** You uses the same underline tabs as Plan and loses its empty space.
- [ ] **Phone.** The avatar card pushes the title off the screen. The title must be visible first.
- [ ] **"How you work" settings group.**
  - Hours per week and session length.
  - Pace: Steady or Sprint.
  - Support: Guided or Free.
  - Each one shows a line on what changing it does, and every change is logged to History.

**Degree**
- [ ] **Value tags.** Tags on each course that say what it's worth.
- [ ] **CGPA note.** A note when the student is near the minimum CGPA.

**Plan**
- [ ] **Provisional.** Journey styles the steps that are provisional (not confirmed yet), so students know they may change.
- [ ] **Empty states.** Plan gets empty states.

**Goals**
- [ ] **Switch.** For a student with two goals, a switch between the two journeys, plus a link to Fork for comparing them.

## Checks

Branch `wbs/1-slice1-checks`. Results are in `checks-7eee548.md`.

- [ ] **S4–S12.** These haven't been judged, because the test stalls typing the say-back. Fix the input step, then judge the rest. 6 of 24 pass so far.
- [ ] **Phone screenshots.** Welcome, Fork, Admin and lessons are still missing.

## Also worth doing (added by the orchestrator)

- [ ] **Keyboard and screen readers.** Every card, chip and sheet can be reached with Tab and shows one visible focus ring. Card states carry a word as well as a colour.
- [ ] **Contrast.** All text on the dark ground is at least 4.5:1, and large numbers at least 3:1.
- [ ] **Loading.** Placeholder cards keep the card shape while things load, never a spinner.
- [ ] **Error wording.** Every error says what happened and what to do next, in one line.
- [ ] **Copy.** All in-product words go through `/humanizer`.
- [ ] **Undo.** Reversible actions (moving a card, "Not this") show a short "Undo" toast instead of asking first.
- [ ] **Phones.** Check every screen:
  - dialogs are bottom sheets;
  - tap targets are 44px;
  - input text is 16px;
  - nothing hides behind the dock.
- [ ] **Judge demo path.** One scripted walk through the 5 strongest moments, with the sample data set up so each one lands, and a screenshot of each. Candidates:
  - the hand of cards;
  - a card flipping to its back;
  - the pack opening;
  - a change card;
  - Fork.
- [ ] **Sound.** Decide once whether Funda makes any sound (pack opening, proven). Off by default, with one switch in You.
- [ ] **Blind review.** Run `fresh-eyes` on the finished screens before the submission freeze.

## Not design work: for the tech lead

- Live lesson generation (BRD-10/11), grading several answers (BRD-13), and the support flow for a student who's struggling (STR).
