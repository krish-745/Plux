# The chat layer's motion

Measured off three reference recordings, frame by frame, then turned into the numbers in `chat.css` and `Chat.tsx`.
The recordings were jump-cut and some were sped up, so read the measurements as ratios and order, not as exact ms.

## What the references do

**Form onboarding (45 s, 30 fps, sped up).** The composer becomes the form; the conversation never jumps.
- A form enters in 100–130 ms: out of a blur and a fade, no travel.
- On Send, the answered form collapses at once into a one-line record ("Your workspace: Eno"). The next form follows
  about one frame later (≈33 ms) with the same 100–130 ms blur-in.
- Order: worked steps ("Thinking", then "Worked for a few seconds"), one field, a logo, a searchable multi-select with
  Skip / Continue, a question stepper ("1 of 3", numbered rows, "Type your own", "↑↓ to navigate", Next becomes
  Submit), a skeleton while matching, a summary with removable chips, a progress card with per-row
  Importing / Waiting / counts, then the composer comes back.

**Mascot onboarding (55 s, 30 fps).** The character is the constant; everything else moves around it.
- The mascot comes out of a blur over ≈1.15 s, ease-out, most of it in the first ≈180 ms.
- On Continue the button dims at ≈100 ms, the content fades out over ≈450 ms, the mascot stays at full opacity.
- The next scene fades in over ≈500 ms. Entry order: character, heading (+≈200 ms), body, card (+≈130 ms), ornaments
  popping ≈70 ms apart over ≈300 ms. Exit fade ≈380 ms.

**Tool calls (11 s, 60 fps).** One quiet group under the reply, never a card.
- Header: "Using N tools", then "Waiting for approval", then "Used 4 tools 3.0s" with "1 failed" in red while one is.
- Each line arrives on its own, ≈0.3–0.5 s apart. The running line's label shimmers and has a spinner; a finished
  line shows what it found and how long ("4 results · 1.2s"), a tick, a chevron.
- A failed line holds the group with Retry; a line that needs the person holds it with Deny / Allow.
- When the last line is in, the lines fold up (≈300 ms) to the header alone, then the answer arrives word by word,
  each word fading in, ≈1 s for two lines. "Run again" appears last.

## What we use

| Moment | Value | Where |
|---|---|---|
| A message or card arrives | 260 ms, opacity + 8 px rise + 3 px blur, `--ease-settle` | `.cht-msg`, `.cht-a-body > *` |
| Plux's words | 280 ms each out of a 4 px blur, 22 ms apart, stagger capped at 800 ms | `.cht-said` |
| Composer to form (the morph) | the dock's height animates 380 ms, `--ease-settle` (WAAPI) | `MORPH_MS` in `Chat.tsx` |
| The old layer leaves | 140 ms, opacity + 4 px blur, no travel | `OUT_MS`, `.cht-layer.leaving` |
| The new layer's rows | 240 ms rise, 100 ms after the morph starts, 40 ms apart | `--cht-row-lag` |
| Typing before a beat | 360 ms + 7 ms a character, at most 880 ms; a card 280 ms | `typingFor` in `runtime.tsx` |
| Streaming a line | one word every 60 ms (adaptive sources: 40–120 ms a word) | `STREAM_MS`, `cadenceFor` in `wait.ts` |
| The dots | nothing under 400 ms; past 4 s the step and the time it has taken | `waitStage` in `wait.ts`, `TypingDots` |
| A line in the work group | its own `ms` (0.5–0.9 s in the demo); the group folds 420 ms after the last | `CallsCard` |
| Folding the group | 320 ms, grid row to 0, nothing measured | `.cht-tb-body` |
| Running label | a lighter band through the words, 1.6 s a pass; 700 ms spinner | `.cht-shine`, `.cht-spin` |
| Worked steps | a line every 560 ms | `StepsCard` |
| Progress | a tick every 120 ms, 6 ticks a row | `ProgressCard` |
| Did | doing to done after 900 ms | `DidCard` |

Why these and not the references' raw numbers: the form onboarding's 100–130 ms is a sped-up recording; at real speed
a form that size reads as a snap, so the morph takes 380 ms and the rows follow it. The mascot onboarding's 450–500 ms
fades are for full-screen scenes; a chat turn is smaller, so a message lands in 260 ms.

## Choices worth knowing

- **The dock animates height.** It's the one place the layer animates a layout property, on one element, for 380 ms,
  because the composer and the form have different heights and the eye has to follow the change. Nothing inside it
  animates layout; rows use opacity, transform and blur.
- **No page ripple when a form opens.** An earlier pass rippled the page (`gatherPage`) every time a form opened; it
  played on every turn and drew the eye away from the words. It's gone.
- **The work group and the cards are flat.** No card stock, no shadow, a thin rule on the left: they're margin notes
  to what Plux says, not the main thing on screen.
- **Reduced motion** turns every arrival into a 200 ms opacity fade, stops the shimmer and the dots, slows the spinner,
  and keeps the fold as an opacity change.
- **Pace.** `ChatProvider pace` scales every pause; `pace={0}` lands everything at once (tests).

## Scroll and wait (after Chloé Maillot, "Designing the scroll" and "Designing the wait")

The numbers and rules are in `wait.ts`, locked by `wait.test.ts`.
- **Who scrolled is a gesture, never a `scroll` event.** assistant-ui stops following on any upward scroll; `LineBand`
  follows again only when a reader scrolling down comes within one line (22 px) of the end.
- **Following re-aims every time the content grows** (assistant-ui scrolls to the current end on each resize), never a
  smooth scroll to an end that has since moved.
- **Jump to latest** shows only when something arrived below the reader, just above the composer, and says what
  ("Plux is still writing", "New message"). It rides a zero-height sticky rail, so it never moves the bottom.
- **A line wraps plainly while it streams** and settles to `text-wrap: pretty` once done, so shown words never jump lines.
- **The reply's actions wait for the turn to end** (`hideWhenRunning`); Stop sits where Send was and keeps what arrived.
