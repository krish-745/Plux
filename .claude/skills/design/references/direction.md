# Direction: brand, type and colour, before any polish

Polish skills (`impeccable`, `emil-design-eng`, `ui-craft`) make a screen better inside a direction. This page is for deciding the direction first, so a revamp doesn't polish the wrong thing. Run it before restyling a screen or a whole area, and once more when a screen "feels generic".

## What is already decided (don't reopen)

- Brand marks, spacing and the Allo type face: `docs/brand/notes.md`.
- Dark matte stock with amber as the one accent: `taste.md`.
- Tokens: `frontend/src/base/base.css`. Components: ui-sdk parts in `src/base/ui.css`, shown in `#studio/system`.
- Icons: the Plux set (`icons.yaml`, `draw-icons`).

A direction pass works inside those. It never swaps them (see the "build on the original UI" rule).

## The pass, in order

1. **Name the job and the feeling in one line each.** "Pick up where you left off, calm." If the feeling is "clean" or "modern", it isn't named yet.
2. **Pull three references that already match the feeling** from `inspiration.md`, with one sentence on what each does that you'll borrow. Borrow a decision, never a look.
3. **Type.** Pick sizes from the existing scale, then say what carries the hierarchy (size, weight, or position). One face (Allo). If you reach for a second, say why.
4. **Colour.** Say where amber appears on this screen, and where it doesn't. Name the ground (`app-stage`, `Sky`) and the one accent. Everything else is neutral. Check contrast with `ui-craft/references/colour-copy.md`.
5. **Three directions, not three skins.** Each differs in layout, the main object, or what is loud. Show them with `/prototype`. Name the cost of each.
6. **Choose, then write the choice down** with its why through `/learn-taste`, so the next screen starts from it.

## Checks

- Squint test: blur the screenshot. The one thing you want first is still the first thing.
- Remove the accent: does the hierarchy survive? If not, colour is doing layout's job.
- Swap in the worst-case data (`/break-ui`). The direction has to hold, not just the demo content.
- Compare before and after with `pnpm shots:diff` (below) so a direction change is a visible, reviewed diff.

## Seeing the change

```
pnpm shots                                  # captures every screen at 1440x900 to e2e/out/shots/<hash>/
pnpm shots:diff e2e/out/shots/<before> e2e/out/shots/<after>
```

`shots:diff` lists changed, added and removed screens and writes a side-by-side page. It needs only Playwright, which the repo already has. It never calls impeccable's launcher.
