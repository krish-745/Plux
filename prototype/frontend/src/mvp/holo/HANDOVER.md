# Holo card hand-over (wbs/1.3-holo-card, latest commit)

All of it is committed and pushed to `wbs/1.3-holo-card`. Nothing is merged to main. On the latest commit: tsc is clean, vitest passes 278/278 and `next build` passes.

## Done

| SHA | What |
|---|---|
| b13a4a4 | H1. An open card leaves an empty outlined slot behind and fills it on close. |
| babca9c | H2–H5, first pass. The foil sits under the text. The open card turns to a `back` slot. A backdrop with an 8px blur. `openPack()` with the tear. |
| 3d49184 | Merge of `wbs/1.1-ui-prototype@17f03fa`. SkillCard renders CardFront (small) and CardBack (big). `openSkillCard()` in `src/mvp/openCard.tsx` calls `openSkill`. OpenCardStatic is deleted. |
| d1c4133, 4902edb, dc74a9f | H6, `src/mvp/holo/HoloDepth.tsx`: `<HoloDepth back front shadow/>` and `<ChalkDepth …ChalkArt props/>`. Details below. |
| 3785a84 | H3. A timed turn: 400ms over and 250ms back, both on cubic-bezier(.22,1,.36,1). Foil on the front only. A 150ms cross-fade for reduced motion. Focus moves to the back's `header`. |
| 2b28299 | Back fixes. A Resources section (the skill's courses, at most two, shown as small sheets). The branch chip gets a dot instead of the ring. No Core tag. "See front" on the back. |
| acebd78 | H5. See the pack details below. |
| 0be6ef6 | The pack shows the card's drawing as an emboss. The auto-tear is down to 250ms. A skip cuts the card's flight to about 150ms with `rushCard()`. |
| e87d1c7 | Card fronts hide the Core tag. The tag's row keeps its height, so the art doesn't move. |
| cd3f8c3 | The pack's "Tear here" label fades out in 120ms as the tear starts, so the tear never cuts through it. |
| (this commit) | The product lead's call: **the pack never tears by itself.** The auto-tear timer is gone. The pack flies in, then sways gently (transform only) until the student drags across the top. Past 60% of the width the tear finishes on its own. A plain mouse press only jiggles it. Enter or Space on the focused pack plays the tear, as the keyboard path. With reduced motion, a press or Enter opens it with the fade. Nothing happens without input. Esc still skips to the card. |

**H6 details.** The drawing lifts off the card on hover (pointer devices only) and on focus-visible.
- Depth: the back layer is at Z22 and the front (the picked-out stroke) at Z40. Each layer is scaled back so the stroke stays 1.5px.
- Shadow: the drawing's own outline, blurred, offset toward the pointer. Faded cards have no shadow.
- Easing: 200ms out and 140ms back, both on cubic-bezier(.23,1,.32,1).
- Reduced motion: no lift, only a slight brightening.
- Splitting: all 29 drawings split into back and front layers. `ChalkArt` has a `layer` prop for it.

**H5 details.**
- `openPack(skill, { home? }): Promise<void>` in `src/mvp/holo/Pack.tsx`. It resolves once the pack has gone.
- `celebrate(card, home?)` in `src/mvp/ProvenReveal.tsx` waits on it. It has an "Open it" pill.
- The sequence:
  1. The pack flies in.
  2. The student drags across the top and the tear follows the pointer; past 60% it finishes on its own. Enter or Space plays it. It never tears by itself.
  3. The torn strip slides off.
  4. The card rises out with 36 pieces of DOM confetti in the card's colours, gone by 0.9s.
  5. The card turns to its back.
- From the tear finishing to the card on its back takes about 1.4s.
- Skip: Esc.
- Sound is off. The `sfx()` hooks stay in `pouch.ts`.
- Reduced motion: the card fades in under a "Proven" stamp.
- The demo's 35-ribbon SVG fan is off by default. `fan: true` brings it back.

## Open

- **Stepped edge on Recursion at 2x.** The faded art's tilted outer square looks stepped when lifted, in headless Chrome. I tried `will-change: transform`, a transparent outline with `backface-visibility`, and fading the stroke colour instead of the whole layer. None helped. Arrays looks smooth in the same capture, so check in a real browser before going further.
- **No phone or reduced-motion captures yet** for H3, H5 or H6.
- **The tear redraws `clip-path`** every frame while it runs (about 0.4s). A tear can't be a transform. It's the one non-compositor paint left in the holo code.
- **Dead `.mv-open*` CSS** in `src/mvp/mvp.css`, left over from OpenCardStatic. The orchestrator is passing it to the UI thread.
- **Resources** use the skill's courses because the skill data has no resource links.

## Files shared with stream 1 (UI thread)

| File | My changes |
|---|---|
| `src/mvp/CardFront.tsx` | Renders `<ChalkDepth>` in place of `<ChalkArt>`. |
| `src/mvp/ChalkArt.tsx` | A `layer?: 'back' \| 'front'` prop. |
| `src/mvp/CardBack.tsx` | The Resources section, the dot in place of the ring, no Core tag, a `.hug` class. |
| `src/mvp/mvp.css` | `.mv-cb-reads` and `.mv-cb.hug`, and `.mv-cf.core .mv-cf-weight { visibility: hidden }`. |
| `src/mvp/ProvenReveal.tsx` | `celebrate()` and the "Open it" pill. |
| `src/mvp/openCard.tsx` | Now three lines that call `openSkill`. |

## How to run the shots

The capture scripts are in `frontend/src/mvp/holo/shots/`: `hover.mjs`, `flip.mjs` and `pack.mjs`. Each drives headless Chrome over CDP at 2x. The browser pane is no good for this: it suspends rAF while it's hidden.

```bash
cd frontend && NEXT_TELEMETRY_DISABLED=1 ./node_modules/.bin/next dev -p 5197
```

Then, from the worktree root:

- `node frontend/src/mvp/holo/shots/hover.mjs "http://localhost:5197/mvp#map" .shots/holo` takes the H6 grid at rest, the grid hovered, the card tilted left and right, and a 4x edge crop. Set `PICK=Graphs TAG=-graphs` to pick another card.
- `node frontend/src/mvp/holo/shots/flip.mjs "http://localhost:5197/mvp#map" .shots/holo` takes the open card mid-flip and the open back.
- `node frontend/src/mvp/holo/shots/pack.mjs "http://localhost:5197/mvp?dev#dev/holo" .shots/holo` checks the pack is still whole after 1.8s, drags across its top (taking the tear midway), then takes the confetti and the settled card.

To freeze a frame, the scripts set `window.__holoClock.scale` to 0. `.shots/` is untracked; shots are never committed.
