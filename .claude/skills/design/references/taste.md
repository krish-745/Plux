# Taste rules

The product lead's corrections, turned into rules. Each rule comes from something they said. A why marked *inferred* is our best reading of their reason, not their words. Read this before you build or restyle any screen.

`scripts/taste-lint.py` checks the rules that code can catch.

## Surfaces

- **Desktop only. Never design, build or screenshot a phone layout.** The app is used on a laptop or desktop; design for 1280–1920 px windows. Phone media queries, touch-first variants and phone shots are wasted work.
  Why: their correction, more than once.
  <!-- 2026-12-04: "please DO NOT design for phone ... we're making desktop only app" -->

- **The warm sky glow rising from below is the base of the look. New styles (ASCII, new type, motion) go on top of it and never replace it.** Try a new idea on one screen or one element first, behind a URL flag that is never saved.
  Why: the glow, especially on onboarding, is the part of the look they love. A redesign that swapped it out was rejected outright.
  <!-- 2026-11-29: "where is that glow that was there before you started working I loved that... especially in the onboarding" -->
- **Surfaces are matte, not glassy or shiny: real material and real shadow, no gloss.** The default look (`look-ascii.css`) sets `--glass-blur: none` and draws "glass" as a lit rim on card stock. Never hard-code a blur to get around it.
  Why: their correction while the look was being built.
  <!-- 2026-11-29: "the glassy is very weird rn" ; 2026-11-30 (recorded in look-ascii.css): "not glassy, not shiny, not this dark" -->
- **New styling reuses the app's own surfaces, tokens and type. A new screen should look like it was always part of the app.** Extend the original Board UI. Don't rebuild it, and don't drop effects it already has (like the holo rainbow).
  Why: work that doesn't match the rest of the app reads as cookie-cutter, not designed.
  <!-- 2026-11-29: "it's not BLENDING with the app right? It should feel like a designer's taste... very cookie-cutter work" -->
- **Glass panes blur with `--glass-blur`, and full-screen backdrops (an open card, a pack) with `--scrim-blur` (both in `base.css`). Never write a raw `backdrop-filter: blur(Npx)`.** Checked by `taste-lint.py`.
  Why: one blur everywhere keeps the glass consistent. Mixed values (8, 16, 18px) are a likely reason it looked "very weird".
  <!-- 2026-11-29: "the glassy is very weird rn" → "its a lot less glassy now" -->

- **Every control, badge, count, tag, status and meter is a design-system part. Before writing a new class, look in the Studio (`/mvp?dev#studio/system`, `src/studio/SystemLab.tsx`, `GlassLab.tsx`): `GlassBadge` for a corner count, `.pill.small` for a tab, `Count` for a changing number, `.ui-status` for a state, `.ui-pill-meter` for a count with progress. The rest: `.pill` (accent, matte, `.ghosted` for quiet; `.ghost` is the round icon button), `.tick`, the glass kit, ui-sdk. Never hand-roll a button, checkbox or chip in a screen's CSS.** Check new screens for `<button className="xx-…">` without `pill`.
  Why: "why does just a guess and other buttons in the diagnostic not use the design system?? cmon bruh silly mistakes".
  <!-- 2026-12-04 ; again on Today's packs: "why aren't you using our design system?? we already have badges and other stuff" -->
- **Anything chat-shaped runs on assistant-ui through the chat kit (`src/base/chat`): a list of chats or boards is `ThreadList` (grouped with `groups`), typing is `ComposerPrimitive` with `SendKey`, and replies and side questions are thread messages drawn by the kit's `UserMessage`/`AssistantMessage`, with `ContextChips` for what Plux can see and `CitedText`/`Cite` for sources. Keep the screen's own layout (the Board's dock, its drawer); put the kit's parts inside it. Never a hand-rolled list, input or reply bubble.**
  <!-- 2026-12-05, the Board: "make sure the sidebar (along with the board) is following assistant-ui" -->
- **Our own things look like our product: dark matte stock, Allo, the braced mark, amber as the one accent. No skeuomorphic props like stamps or rubber-stamp captions.**
  <!-- 2026-12-04, the onboarding pass: "it should look and feel like our own products. the stamps and all are super cringe" -->
- **Never lay a screen out around dev tools** (the riff pager, DialKit). They float over the product; the product's spacing ignores them.
  Why: "maybe you hardcode and later we run into issues".
  <!-- 2026-12-04 -->

- **The prompt bar is mostly prompt: the bell with a small `GlassBadge` count on its left, the ask in the middle, on a solid matte surface. No wasted chrome, no logo, and nothing shifts or flickers when it opens.**
  <!-- 2026-12-04: "its too wasteful also this logo is bad.... and 1 change it too big ... it shouuld mainly be the prompt bar and when I press on the prompt bar when it comes it glitches" -->
- **A faded or past object stays opaque: dim it with `filter` (saturate, brightness), never `opacity`, so lines and ground behind it never show through.**
  <!-- 2026-12-04, the trail line visible through a faded card: "all this type of issues shouldn't happen" -->

## Colour and emphasis

- **The ground is /mvp's own (`<div className="app-stage"><Sky /></div>`), never a blue-tinted one. Keep `--c-blue` off large areas.**
  <!-- 2026-12-04, Today: "use the same background as /mvp#today ... right now everything is TOO much blue" -->
- **A count with a goal (3/4, 7/12) shows its progress as a green stroke round the tag's own outline (`.ui-pill-meter`), tracing the real rounded rectangle, never an ellipse.**
  <!-- 2026-12-04: "3/4 7/12 these types of tags should have a progress stroke green" ; "it's literally an ellipse ... why isn't it tracing the actual rounded rectangle" -->

- **Each view has three emphasis levels: one main thing at full strength, supporting things quieter, background things faint. Never put everything at full strength.**
  Why: most things on screen don't need the student's attention.
  <!-- 2026-11-29: "NOT everything will require user's attention so much" → "Much much better... Perfect" -->

## Layout

- **Show objects (cards, drawings, rings), not paragraphs. Cut text until the screen still works without it.**
  Why (*inferred*): the Board and its cards are what make Funda feel like Funda; walls of text make it look like a template.
  <!-- 2026-11-30: "Layout of home, spacing, heirarchy a little, to much text" -->
- **No stacks of identical dark slab rows for fewer than 5 items. Say a reason once. Tappable things look tappable, with one primary action per view. One left edge per view.**
  Why: slab stacks read as a generic template, not Funda.
  <!-- 2026-11-13: "This doesn't look good bro there are many sections like this in the UI... we can do SO MUCH better" -->
- **No thick left-border accent stripes on cards, chips or rows.** Checked by `taste-lint.py`.
  <!-- 2026-11-13: "This too I don't like this kind of design... the left line" -->
- **Check pixel detail at 2x zoom before calling a screen done:** no seams, overlapping strokes, blur or clipped ends.
  Why: the product lead zooms in.

- **Secondary detail sits behind a one-line link and opens in a popover (`.ui-pop`), never as a block on the page.** The page keeps one line ("3 things slip").
  <!-- 2026-12-04, slammed week: "this is too big isn't there any other way to show this? its really bad ui taste" -->
- **A row's detail opens in a side sheet from the right (the wires Plan sheet: `Drawer side="end"`, 480 px, 16 px inset, radius 24). Hover fills the whole row, with no hairlines cutting through it.**
  <!-- 2026-12-04: "it could open a sidebar ... wires for the plan" ; the hover glitch screenshot -->
- **One line for a subtitle under a hero heading. If it wraps, cut words.**
  <!-- 2026-12-04: "this whole ... base case ... one line" -->
- **A state after the moment (a pack opened, a card put back) is simple and centred: the object, then quiet `.pill.small.ghosted` buttons right under it. No glowing buttons.**
  <!-- 2026-12-04: "the opened state is really bad ... make sure its really simple, centered, and no glowing button" -->
- **The page never scrolls sideways** (`overflow-x: clip` on /mvp), unless a part needs it.
  <!-- 2026-12-04: "disable horizontal scrolling on ... any page right.. unless it needs it" -->

- **Beside an object on a map or trail, a name and one proof word; the longer why waits in a hover tip (`data-tip`). Facts go on the object as small marks (a tick, "2d"), not in sentences next to it.**
  <!-- 2026-12-04: "Make all of this Trial.... more and more visual please" ; "too much text here" -->
- **No "You're here" chips. Where you are shows by the object itself: larger, outlined, loudest.**
  <!-- 2026-12-04: "You’re here -> remove this please..." -->
- **Fixed slots: a row whose content swaps (a picked time, a step's title, "fits" or "over") keeps its height and always renders its line, so nothing below it moves.**
  <!-- 2026-12-04: "improve the cards and tags... too much layout shift happening" -->
- **The same action is the same part on every page.** Minutes and Start are Today v2's sunk `SegmentedControl` then `.pill.matte.accent` "Start · N min", wherever a step is started.
  <!-- 2026-12-04: "This should be for today time + start type thing... why are we making it diferent here" -->
- **Going to another page or section lands at its top.** Only a step back from the next section lands at the end.
  <!-- 2026-12-04: "When i'm switching to other pages... it should scroll back to the top" -->
- **Content uses the width it's given; a view that hugs the left edge with empty space on the right is wrong at 1280 and 1920 alike.**
  <!-- 2026-12-04: "The layout is fucked here.... More towards teh left idk why" -->

## Icons

- **Use the Plux icon set (ours) everywhere. Draw each icon for the idea it stands for, and don't restyle the old one.** Always render through `<Icon name=…>` (`src/base/Icon.tsx`). A missing icon gets drawn into the Plux set with `draw-icons` against `frontend/icons.yaml`: never a Kubai, mx or inline SVG stand-in. Give the set even visual weight, so icons look the same size to the eye, not just in pixels.
  Why: they said it directly. Kubai was the default for a day; the Plux set replaced it on 2026-11-30.
  <!-- 2026-11-29: "you should rethink what the icon could like like FOR the concept" ; 2026-11-30: "we're using the plux icon set" -->

## Plux

- **Inside the app, Plux is the mascot (the ink face in the cap). The braced `{plux}` wordmark appears only as its name tag (`PluxTag`, under the mascot, the mascot overlapping the pill's top a little) and on the pass. Never as a plain logo, never as background decoration, never with an "AI" tag beside it.**
  Why: the mascot is the character; the braced mark is its name. A logo as wallpaper or an "AI" label is "super bad and cringe".
  <!-- 2026-11-29: "Plux's logo in Plux is super bad and cringe make sure we just use the mascot itself" ; 2026-11-30: "remove the plux thing you did in the background" ; 2026-12-04: "you're not using the plux branding like the logomark and all with the braces... (and dont write AI like that please)" + the Dot reference -->
- **Plux is "it". No gendered words for Plux anywhere** (copy, docs, prompts). The AI disclosure is said once, in a sentence ("I'm an AI"), never as a badge.
  <!-- 2026-12-04: "avoid genered words, nothing is female or something just scrap it" (T235) -->
- **No mascot beside Plux's replies.** In a chat, Plux's messages are its words alone; the mascot lives once, in the screen's header with its name tag. Never a face per message or beside the typing dots (`src/base/chat`).
  <!-- 2026-12-04: "I can see two plux back to back when its responding and typing... I don't need any plux mascot when responding. Fix this in the design system." -->
- **What Plux is doing shows in its name tag** (`PLUX_STEPS`: Reading, Thinking, …), morphing with the motion primitives, not as a spinner. **When Plux is large, its words go in a `PluxThought` bubble off its upper right, in Allo, sized to its text.**
  <!-- 2026-12-04: "morph into different things like status of the agent... like claude code does" ; "the bubble width should be according to the text" -->

## Motion

- **When something overlaps a set of objects (Plux over the wheel's cards), its outline is a knockout: a gap cut out of the objects behind it, only where they are. No ring, no dark base, nothing on plain ground. Edges are traced at full resolution, never jagged.**
  <!-- 2026-12-04: "it's not making the whole border black ... it is just taking some kind of subtraction" ; "it's basically jagged" -->
- **Plux in 3D turns like a ball: the face rides a sphere and wraps out of sight. Never an extruded slab or a coin.**
  <!-- 2026-12-04: "it's spinning right now like paper" → "you are making a cuboid-type thing or a pin ... I want it to be like an actual sphere" -->
- **Loops are seamless: a looping strip never shows the same item twice at once and has no visible seam. Add real content (the week's cards) rather than repeat.**
  <!-- 2026-12-04: "at the end it's disappearing and on the left it's coming ... it should be seamless" -->
- **Celebrations are half as loud as a first draft: smaller hop, fewer confetti, softer.**
  <!-- 2026-12-04: "the agent animation is a little too explosive ... make it 50% less explosive" -->
- **Things dealt onto a stage come from the screen's centre and break out of their container's clip; nothing pops out of a clipped box.**
  <!-- 2026-12-04: "it should feel like it has broken its clipping" -->
- **A scroll between a hero and the sections under it snaps and eases (about 720 ms, ease-in-out) instead of resting halfway.**
  <!-- 2026-12-04: "it should just snap and it should ease in and snap properly" -->
- **A pressed prompt bar warms from below: a subtle orange subsurface glow, not a ring.**
  <!-- 2026-12-04: "when I click on it, it should have a subtle glow ... orangish ... subsurface effect" -->
- **A reference is copied 1:1 in its motion and numbers, but the lead's sketch decides the parts: their sketch beats the reference's look** (agentiquette's chapter-end pill became a ring on our own nav tile).
  <!-- 2026-12-04: "make this 1:1 but instead of [the pill] do it like this" (IMG_3054) -->

- **A hand-over between two screens blends them: the first screen's ground mixes in the next one's colour, and the exit uses the system's own transition (the glass toast ripple), so the next screen doesn't arrive as "too different".**
  <!-- 2026-12-04, splash → hero: "we want the splash screen to be a mixture of that blue and green so it doesn't feel too different" -->
- **Text Plux says on its own big screen types in softly (ASCII glyphs settling into letters, `TypeOn`), and the controls for answering appear only after the line lands.**
  <!-- 2026-12-04: "should animate with the motion primitives... soft typing type ascii animation and then the prompt bar should appear" -->
- **When Plux asks for a fixed answer (a pick, a list, a slider), the composer morphs into that form and back (`src/base/chat` dock, MOTION.md). Free text stays a composer.** Easing follows the taste reference recordings, not defaults.
  <!-- 2026-12-04: "the chat becomes a eliciation form, but beautiful... thats a much better way for fixed inputs" -->
- **Tool calls look like the reference recording (`tool_call.mp4`): one bordered box, the tools' icons stacked in its head ("Using 3 tools", "Waiting for you", "Used 4 tools · 3.0s"), a row per call with what it found, its time, a tick, and its own chevron to the request and result; Retry and Allow sit in the row.** The box is open only while it works or waits on the student, and folds once done; nothing opens by itself after that (`src/base/chat/tools.tsx`).
  <!-- 2026-12-04: "I don't like how tool calls are automatically expanded" ; "THEY SHOULD BE STYLED LIKE THIS" + the recording -->
- **The send key is the design system's round tinted GlassButton (`SendKey`), in every composer, the hero's too.** A screen that uses a glass part gets the kit's styles from `@/base/glass` itself.
  <!-- 2026-12-04: "fix the send button (it should be like the design system)" -->
- **Nothing visual needs a GPU.** Canvas effects are WebGL 1/2 with a CPU-safe fallback, never WebGPU (PS section 6).
  <!-- 2026-12-04: "It should run on CPU that's it... if we're not using webGPU to make sure we're super safe" -->

- **Delight in a line or diagram is one grammar and one useful interaction, never stacked effects.** The trail: walked is solid and inks in on arrival, ahead is dashes that dim with distance; hovering a card lights the dashes from you to it. No halos, rings, gradients or coloured dots layered on top.
  <!-- 2026-12-04, after amber dots + glow + ring + gradient: "Please make it with much better taste its so weird" -->

- **A motion the design system has (the glass ripple `gatherPage`, the sweep, the toast) is called, never imitated in CSS.** When the kit can't picture something (a WebGL canvas), change the page around the call (portal the live part above the field, flatten what it can't paint), not the motion.
  <!-- 2026-12-04, the onboarding splash's CSS ripple: "why is the ripple still not fixed yet??? there is ripple ALREADY in the design !!!!!" -->

- **A reveal the student is meant to do (tearing a pack, flipping a card) waits for their gesture. It never plays by itself.**
  Why: doing it yourself is the reward.
  <!-- 2026-11-14: "I will tear the card it should not happen on its own... it should just show the pack, then I'll tear it" -->
- **Nav and dock icons react when you hover or press them.** Use the motion skills (`animate`, `choreograph`, `emil-design-eng`) for this.
  Why (*inferred*): icons that never move make the app feel dead.
  <!-- 2026-11-30: "There are icons that don't really animate (example board)" -->
