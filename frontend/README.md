# Funda frontend

The clickable prototype of Funda, a personal professor for students. It plans toward the goal you set, teaches on a
board, and only counts something as learned once you've shown it. All the data is sample data, and nothing calls a
model yet.

## Running it

```bash
pnpm install
pnpm dev
```

Then open http://localhost:5190.

```bash
pnpm test       # unit tests and one render test per screen
pnpm typecheck
pnpm build      # production build, standalone output
```

Next.js 16 (App Router), React 19, TypeScript. Nothing is fetched at build or run time: fonts are bundled and
telemetry is off.

## What's in it

The prototype is one page. The bar at the bottom left switches screens, and so does the URL hash:

| Screen | URL | What it shows |
|---|---|---|
| Landing | `/#landing` | What Funda is, with a short exchange played on a board |
| Onboarding | `/#welcome` | Ten steps: your goal, your background, what you'd claim, and a two-question check that adapts to your first answer |
| Home | `/#today` | The one next step for the time you have, what's coming up, and the skill cards you're collecting |
| Plan | `/#map` | Your goal as branches of skill cards, your degree term by term, and one course as a skill map |
| You | `/#you` | Everything the professor knows about you, which you can edit or delete |
| Board | `/#board` | A short lesson taught out loud: it asks, waits, walks you through a wrong answer, then asks you to say the rule back |

`/lab` shows the avatar on its own, in every state and expression.

The DialKit panel at the bottom right tunes colours, motion and type live. It's there for design work and won't be in the product.

## How it's put together

| Path | What |
|---|---|
| `app/` | The two routes |
| `src/base/` | The screens and their components, plus all the CSS |
| `src/funda/` | The avatar: Funda's head and face over the engine, drawn on a canvas |
| `src/bot/` | The avatar engine. `engine.sample(t)` is a pure function of time, so pausing, jumping and testing all give the same frame |
| `docs/` | How the engine works and how the board's lessons will become generated scenes |

[CLAUDE.md](CLAUDE.md) has the rules for working on it.

## Credits and licence

The avatar engine (`src/bot/`), its translation layer and the gaze helpers come from
[bloub](https://github.com/jeremy-prt/bloub), released under the MIT licence: see [LICENSE](LICENSE). bloub
recreates the motion of x.ai's bot avatar, measured frame by frame from a video. Funda keeps that motion and draws
its own head and face on it. Funda isn't affiliated with x.ai.

The card stack, tilt card, step player, ASCII wake and play mark started as Bencho components (MIT,
bencho.dev/licence). The handwriting font is Virgil (OFL, `src/base/fonts/Virgil-LICENSE.md`).
