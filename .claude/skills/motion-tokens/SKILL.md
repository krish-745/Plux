---
name: motion-tokens
description: Install a logo, icon or number animation the user built and tuned in Motion Token Lab (pasted component code) across the whole app, exactly as tuned. Use whenever someone pastes code starting "// Motion Token Lab ·", or asks for a Motion Token Lab animation without pasting one.
---

# Installing a Motion Token Lab animation

The pasted code's first line names what it is: "// Motion Token Lab · <name>" is a logo
animation, "// Motion Token Lab · <name> icon" is an icon animation, "// Motion Token Lab · <name> number"
is a number animation. Follow that section below, then **In this repo: app-wide** at the end.

If the user wants an animation but hasn't pasted one, ask them to build and tune it in Motion Token Lab first,
then paste the copied code. Never invent the values.

## Logo animations

The user built this animation themselves in Motion Token Lab: they picked an animation, tuned its spring,
previewed it on their own logo and copied the code. Your job is to put exactly that on their site.

The pasted code starts with "// Motion Token Lab · <name>". Treat it as final: keep the `spring` / `physics`
values, timings and effects exactly as pasted. Don't swap in CSS keyframes or easing curves, retime it, or
"improve" the motion.

1. React 18+ with `motion` (import from 'motion/react'). Keep 'use client' for Next.js App Router.
2. Save the pasted code as its own file.
3. The code ends with the logo already split: LOGO_SVG, a Mark (the symbol), a Wordmark (the text), and a
   ready-made <Logo />. Put it where the site's current logo is. Don't re-split or redraw it.
   - If the pasted logo isn't the real logo (e.g. the Logoipsum placeholder), swap LOGO_SVG for the real
     logo's inner SVG and adjust the Mark / Wordmark viewBox crops to where its symbol and text sit.
   - A logo with no separate text part comes through as Mark only; leave it that way.
   - Flare takes the whole logo as one `logo` prop (FullLogo); don't split it.
4. Size it to the existing header logo and keep the existing link and accessible name around it.
5. Click-triggered animations (Orbit burst, Flare, Spin chime, Keycap, Jelly press) inside a home link would
   navigate away: on the home page call e.preventDefault() in the link's onClick, or ask whether to trigger
   on hover instead. Hover ones need no change.
6. Orbit burst fans out up or down (BURST at the top). Keep the user's choice; a logo at the very top of the
   page keeps its particles on screen with 'down'.
7. Every component already respects prefers-reduced-motion. If the code has a `sound` prop it can be turned
   off with sound={false}; if it has none, don't add any.

## Icon animations

The user picked an icon motion, tried it on their icon set, tuned its spring and copied one `AnimatedIcon`
wrapper. Treat it as final: keep the `spring` values, timings and moves exactly as pasted.

1. Save it as its own file. It is one wrapper, `AnimatedIcon`, that works on any SVG icon.
2. It plays when its button or link is hovered or clicked (as the user chose), not just the icon.
3. Leave decorative icons (nobody clicks or hovers them) alone, and skip areas the user names. If it's unclear
   which icons to include, ask.
4. Signature code takes a `kind` per icon (search, bell, heart, bookmark, star, settings): set it to what each
   icon is; leave it out for any other icon.
5. Don't change the spring or the motion per icon: one motion across the set is the point.

## Number animations

One `AnimatedNumber` plus a `TunedNumber` with the user's settings baked in. Treat it as final: keep the
spring, motion, format and stagger as pasted. Numbers are silent on purpose.

1. trigger="appear" plays as a number scrolls into view: stats, metrics, totals, counters. Pass the real
   value; set `format` ('currency', 'percent' for 84 → 84%, 'compact' for 12.5K) to match how it's shown.
2. Skip dates, years, IDs, version numbers, numbers inside running text and dense table cells.
3. trigger="change" belongs on values that change while someone watches (points, streak, a live total).

## Background: the four starting springs

snappy (visualDuration 0.28, bounce 0), soft (0.50, 0), settle (0.42, 0.12), pop (0.36, 0.32). The user tunes
from one of these, so pasted values usually differ. Never reset them to a preset.

## In this repo: app-wide

"App-wide" means install at the one choke point each kind already goes through, so every screen gets it at
once and nothing is wrapped by hand screen by screen.

- **Setup.** `motion` is already a dependency (`frontend/package.json`). Use pnpm, never npm. Put the file in
  `frontend/src/base/motion/` (e.g. `OrbitBurstLogo.tsx`, `AnimatedIcon.tsx`, `AnimatedNumber.tsx`).
- **Only `/mvp`.** `/` is frozen. Gate the new behaviour on `useMvp()` so the prototype route is unchanged.
- **Logo → `src/base/Logo.tsx`.** Every logo in the app renders through it (header in `TopBar.tsx`, Studio,
  Welcome). Wire the pasted Mark / Wordmark into the variants there, built from the real Plux SVG (the mascot
  in a cap and the `plux` wordmark, `docs/brand/`), not the placeholder. The header already morphs braced
  (Today) ↔ lockup (elsewhere): keep that, and replace the CSS hover tilt in `mvp.css` (`.lg-brace`, mascot
  rotate) with the pasted motion, so two animations never stack. The header logo is a link to Today: a
  click-triggered one gets preventDefault there.
- **Icons → `src/base/Icon.tsx`.** Every icon goes through `<Icon>` (taste rule). Wrap there, behind a prop or
  the trigger check, so only icons inside `a`, `button` or `[role=tab]` animate (tab bar, meters, dock,
  toolbar buttons). `icons-motion.css` already gives each Plux icon one alive part on hover: the pasted
  motion replaces it for the wrapped icons (turn the matching rule off), never plays on top of it. Map `kind`
  from the concept name (`search` → search, `bell`/notifications → bell, `star`, `settings`/`cog`, `bookmark`,
  `heart`).
- **Numbers → `src/base/Count.tsx`.** It's the number used by the header meters (streak, points) and the
  Board. Swap its body for `TunedNumber` with trigger="change" for those. For appear-type stats (readiness %,
  days left, card counts), find them with `rg -n "%|days left|cards" frontend/src` and use the pasted
  `TunedNumber` with the right `format`. Skip the institute calendar dates and anything inside a sentence.
- **Check.** `npx tsc --noEmit`, `npx vitest run`, `npx next build`, then look at the header, Today, Plan and
  the Board in the browser with the pane visible (a hidden pane freezes motion, see `frontend/CLAUDE.md`).
  Confirm reduced motion shows the end state at once.
