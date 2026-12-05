# Funda frontend: notes for agents

The product's UI prototype. Next.js 16 App Router, React 19, TypeScript strict, pnpm. The decision is D011
(`ops/decisions/`). The repo-wide rules in the root `CLAUDE.md` apply here too.

## Commands

```bash
pnpm dev        # http://localhost:5190
pnpm test       # vitest: logic in node, screen renders in happy-dom
pnpm typecheck  # tsc --noEmit
pnpm build      # next build, output: standalone
```

No ESLint and no Prettier. Run `pnpm typecheck`, `pnpm test` and `pnpm build` before calling something done.
Style: 2 spaces, single quotes, no semicolons.

## Where things are

| Path | What |
|---|---|
| `app/` | Routes. `/` is the frozen prototype, `/mvp` the PRD's MVP on sample data, `/lab` the avatar lab. All load a client-only root (`next/dynamic`, `ssr: false`) |
| `src/riffs/` | **The current screens.** The pinned entries in `src/riffs/versions.ts` are what we go ahead with (onboarding `/riffs/onboarding/v4`, Today `/riffs/today/v2`, Plan, Notebook, Arena, You). Show and screenshot these, not the `/mvp` hash screens |
| `src/base/` | Shared components, tokens and the older `/mvp` hash screens (`#welcome`, `#today`, …), which the pinned riffs replace |
| `src/base/*.css` | All styling: `base.css`, `transitions.css`, `bencho.css`, and `dialkit.css` (vendored, see below) |
| `src/funda/` | Funda's avatar: `FundaAvatar.tsx` draws the engine on a canvas, `register.ts` swaps in Funda's head and face, `FundaLab.tsx` is the lab |
| `src/mvp/` | What `/mvp` adds, behind `useMvp()`: the change log (`log.ts`), the next-step rule (`next.ts`), the institute calendar, the dock's sample replies (`professor.ts`), the Fork and Admin screens |
| `src/studio/` | Dev only (`?dev` on `/mvp`): the switcher (bottom left), the Studio (`#studio`: design system, experiments, cards, design plan) and the briefs for views PRD v2 still needs (`#todo/<id>`, from `plan.ts`) |
| `src/base/ui.css` | ui-sdk parts in Plux's look. ui-sdk (`@ui-sdk/react`, pinned) ships behaviour only; style its parts here by `data-slot` and state attributes, from base.css tokens |
| `src/scenes/` | The Board's generated lessons: the scene contract (`types.ts`), eight components that compute their own answers, the validator, stock scenes and the player. Framework-free except the `.tsx` files |
| `src/bot/` | The avatar engine from bloub (MIT, `LICENSE`). Framework-free |
| `src/i18n/`, `src/ui/` | bloub's translation layer, gaze and storage helpers, still used by the engine and the lab |

## How the React code is built

- **Shared state lives in valtio stores** (`journey.ts`, `theme.ts`, `lesson.ts`, `skyDials.ts`). Mutate them like
  plain objects. A component that reads one calls `useTrack(store)` (`store.ts`) to re-render on change.
- **`Transition` and `TransitionGroup` (`Transition.tsx`) apply Vue's class names** (`name-enter-from`,
  `-enter-active`, `-leave-to`, `-move`) at the same moments, so the CSS in `transitions.css` and `base.css` is
  written against them. Keep using those names for new motion.
- **The lesson board (`LearnBoard.tsx`) keeps its script in one store per board**, so the async teaching loop reads
  pause, speed and side questions live. Change it the same way: write to `S`, never to captured React state.
- **Canvas, WebGL and timers run outside React renders** (`FundaAvatar`, `Sky`, `ASCIIWake`, `StepPlayer`). Props
  reach their frame loops through a ref.
- **`reactStrictMode` is off.** A second development mount would lose the sky's WebGL context.

## The MVP route

- **`/` stays exactly as it is.** Everything new is on `/mvp`, read through `useMvp()`, styled in `mvp.css` with `mv-`
  classes, and `[data-edition='mvp']` for page-wide rules such as the phone layout.
- **Rules live in code and have tests.** The next step (HOME-09) is `rank()` in `next.ts`; readiness, the calendar,
  the week and the dock's replies are pure functions. No model decides any of them.
- **A lesson is a scene, not a script.** A model will write the JSON; code lays it out, works out every answer and
  rejects a scene that disagrees (`validateScene`). Don't add a component without its own `answer`, `why` and
  `walk`, and a stock scene that passes the validator. The frontend never calls a model.
- **Craft numbers come from the `ui-craft` skill** (`.claude/skills/ui-craft/`). Load it with `design` before
  writing CSS, motion or copy, and run its review before calling UI done.

## Riffs (design versions)

`visual-riffs` (dev only, mounted in `app/RiffsMount.tsx`) shows a pager bottom left for flipping between versions
of a design. The list is `src/riffs/versions.ts`; the last entry is the latest.

- **A new riff or version:** copy the latest version's folders (`src/riffs/<thing>/vN/` and `app/riffs/<thing>/vN/`)
  to `vN+1`, append one entry to `versions` (short label, one-line note, its url), and make the change only in the copy.
- **Never edit an existing version.** They are the archive. Shared code a riff needs goes in the copy, not in `src/base/`.
- **Don't use git branches or commits to represent versions.** Versions are folders.
- Config stays: `theme: 'dark'`, `mode: 'popover'`, `search: true`, `quickLinks: false`, `showPagination: true`, pager
  in its default bottom-left corner. Add `actions` only when the product lead asks.

## No outbound calls (PS section 5)

- Fonts come from `@fontsource` packages and `src/base/fonts/`. Never `next/font/google`.
- `src/base/dialkit.css` is dialkit's stylesheet with its Google Fonts `@import` removed. Re-copy it the same way
  after a dialkit upgrade.
- `NEXT_TELEMETRY_DISABLED=1` is in every script. The Docker image needs it too.
- The standalone build leaves out `public/` and `.next/static/`: copy them next to `server.js`.

## The bot engine: the most important rule

**The engine's numeric constants are measurements taken off a reference video, not settings.** Gaze angles, eye
sizes, timings, curves: don't round them or swap in tidier values. The motion is tuned to them. Funda changes only
the head shape and the resting face, in `src/funda/register.ts`.

The verified traps are in [docs/measurements.md](docs/measurements.md). Read it before touching a number in
`src/bot/`.

## Engine invariants worth knowing before editing

Details and the reasoning behind each are in [docs/architecture.md](docs/architecture.md).

- **`src/bot/` has no framework and no clock.** `engine.sample(t)` is a pure
  function of time. That's what makes `frozenAt`, the lab's frozen thumbnails
  and the DOM-less tests work. No real-time state, no `Date.now()`, no React import. And
  **`sample()` must not mutate**: purging a stale previous state during playback
  makes the engine non-replayable (there's a dedicated test). UI code more than one
  component needs goes in `src/ui/` or `src/base/`.
- **A cycle holds or cuts, it never scales time** (`cycles.ts`). Hence
  `MIN_BLOCK` (0.6 s) and `StateDef.minDuration`, which is read off the state's
  `pose()` constants. Fill it in for any new narrative state.
- **All silhouettes share the same angular sampling** (`PROFILE_SAMPLES`), which is
  what makes morphing a linear interpolation of radii. A new shape must go through
  a radial profile, or `profileFromPolygon`.
- **The eyes are holes in a `<mask>`**, not white shapes on top. That's what makes
  them clip against the silhouette on their own.
- **The render frame lives in `src/bot/repere.ts`**: `RAYON` (100) and `DEMI_VIEWBOX`
  (158) define what `sample()` returns, so they live where anything can import them.
  `FundaAvatar.tsx` is a client of the engine, not its definition.
- **Anything sitting "on" the body must follow its real radius**: `radiusAtAngle`
  (defined in `shape.ts`, applied by `engine.ts`) for the eyes and the notification
  pastille. A new element anchored to the outline needs the same treatment.
- **That pro-rata places the eye's centre, not the eye.** Since the margin in front of the
  edge is multiplied by the same factor, a narrow shape pushed the eye out through the mask.
  `src/bot/eyefit.ts` adds a **common offset to both eyes** — a translation, so an isometry —
  only on a customiser shape. **It is a table built at import, not a solver in the render
  loop**, and that distinction *is* the fix: seven per-frame versions all trembled, because
  everything they read (gaze drift, pointer, expression mid-morph, which edge is nearest)
  moves every frame. The engine reads the table on the **boundaries** of each morph and
  interpolates with that morph's own curve — never on the interpolated value, which has no
  identity and exists in no table. `docs/architecture.md` lists the six variants that were
  measured and rejected; don't re-try them. `skins.test.ts` locks the lot, and it sweeps
  **time as well as combinations** — one instant per combination is what let
  `capsule` + `effraye` through.
- **States declare `ArcSpec`; only the engine rasterises.** Don't call `arcRender`
  from `states.ts`.
- **A state change landing inside a fade blends from the FROZEN composite pose**
  (`setState`), not from the full pose of the state being left — the engine has one slot of
  history, and using it naively jumped 26–43 px where a spaced change moves 10–14. It
  freezes **only** when a fade is in progress: doing it always would halt the outgoing
  state's own animation for the whole fade. Spaced playback is byte-identical, and a test
  locks both halves.
- **Transitions are exponential ease-outs and the body never overshoots.** The one
  spring is the notification pop (`NOTIF_POP = 1.14`). There is deliberately no
  spring engine. A new bouncing effect belongs in the state that needs it.
- **Two sources of shapes, not to be mixed.** `profiles.ts` is generated from the
  video and drives the animated states; `skins.ts` holds the customiser's shapes,
  built analytically. A user's shape only replaces the body on `baseBody` states
  (`idle`, `wink`, `wide`, `notify`, `swirl`); elsewhere the silhouette IS the
  animation.
- **Among catalogue states only `idle` carries `baseFace: true`** (`swirl` does too,
  but it isn't in the catalogue). The other face states have an expression measured
  off the video. That's the point.
- **A tilt is only visible on an elongated eye.** `expressions.test.ts` enforces it:
  width/height outside `[0.6, 1.7]` for a tilt of 20°+, outside `[0.8, 1.25]` below.
  Already went wrong once.
- **Labels don't live in `src/bot/`.** The catalogues carry ids and the display
  resolves `t('states.orbit')`. Their ids are **literal unions** so the compiler
  checks that every entry has a label in all three languages. Adding a shape
  without its label doesn't compile.
- **One state isn't measured: `swirl`**, bloub's settings-view entry. It's
  deliberately outside `SEQUENCE` (a test locks that) and carries both `baseBody`
  and `baseFace`.
- **`Look` aims in ABSOLUTE terms on both axes, and the engine does the mixing**:
  only it knows the pose at instant t. `mix` and `wander` are distinct, and drift is
  added *after* the mix. **`setLook` refuses a non-finite target**: the engine keeps
  the last one, so a single `NaN` would settle in forever.

## Where to read more

| | |
|---|---|
| [docs/architecture.md](docs/architecture.md) | The engine, morphing, mask eyes, `Look` |
| [docs/measurements.md](docs/measurements.md) | What was measured, the traps, regenerating `profiles.ts` |
| [docs/i18n.md](docs/i18n.md) | The translation layer |
| [docs/genui-scenes.md](docs/genui-scenes.md) | How the board's lessons become generated scenes |

## Tests

`pnpm test` runs in `node` by default. A file that renders a component asks for a DOM on its first line
(`// @vitest-environment happy-dom`), as `src/base/screens.test.tsx` does. Keep the DOM per file.

## Generated files

`src/bot/profiles.ts` is produced by `tools/extract-profiles.py` (see [docs/measurements.md](docs/measurements.md)).
Don't edit it by hand; regenerate it.

`public/favicon.svg`, `favicon.ico` and `apple-touch-icon.png` are the Plux brand icons, copied from `docs/brand/` (`08_favicon.svg`,
`png/favicon.ico`, `png/07_app_icon_180.png`). Re-copy them when the brand set changes.

## The browser pane

When the pane is hidden it suspends `requestAnimationFrame`, clamps `setTimeout` to about 1 s and freezes CSS
transitions. Canvases then stay blank and timings read wrong. Show the pane before judging motion, or assert on
state instead of timing.
