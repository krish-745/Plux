# Motion review: /mvp on main, 2026-11-30

The dock icons never moved because the app shipped the old icon set; that and an invisible always-on loop are fixed. The real motion debt is the Ask bloom and the dock, which animate layout instead of transforms.

Ready to ship: yes, with fixes (2 fixed, 5 should-fix, 4 notes, 4 questions for a person). Motion feel and frame rate were not judged; see Gaps.

## Review record
- Source: main at 735111a plus uncommitted work, `http://localhost:5191/mvp`, built-in browser pane, 1280x800, ASCII look with the Chalkboard defaults.
- Criteria, in order of weight: the house rules (`.claude/skills/ui-craft/references/motion.md`, `.claude/skills/design/references/taste.md`), then `review-animations/STANDARDS.md` and `animation-performance`. Where they disagree, the house rule is cited and the conflict is listed under For a person.
- Method: a static scan of every tracked CSS file; a live inventory of `document.getAnimations()` per interaction (property, duration, delay, easing); real pointer hovers on the dock; SVG attribute counts for Kubai icons, which animate in JavaScript; and source reads for the pack and card timers.
- Checks: `tsc --noEmit` exit 0; `vitest run` 316 passed; `scripts/taste-lint.py` 0 findings.
- Purpose (assumed): the dock moves between places and opens Ask; Ask is used tens of times a day.

## Gaps and corrections
- **No frame-rate or feel verdicts.** The session wasn't open in a window, so the pane was throttled: the idle control read 29 fps and some windows recorded 1 frame per second. Every performance finding below is marked *from code* and needs watching on a real screen.
- **Correction:** an earlier message said live numbers counted and that Plan froze for over a second. Both were wrong; the freeze was throttling. Measured directly, a warm screen switch costs 3–16 ms of React work and about 2 ms of style and layout in the dev build.

## Fixed
1. **Dock and nav icons never moved on hover** (taste.md > Motion: "Nav and dock icons react"). The default set was `mx`, which the code labels "old". It has no `data-ic` hooks and no Kubai runtime, and every visit saved `mx`, so nobody saw the two-tone set the lead chose. Before: hovering Plan, Board, Arena, Notebook and You started only `color 120ms` on the label. After: Kubai is the default (`src/base/look.ts`), and the old saved choice is cleared once (`plux-icons-v` = 2). Hovering each tab drew 33–252 SVG attribute updates, and the unhovered Today tab drew 0. Evidence: live probe; 6 `svg.kubai-icon` in `.tabbar`.
2. **The Ask wash looped forever while invisible** (animation-performance: no hidden work). `veil-drift` ran on `.veil-tint` and `.veil-page`, one of them full-screen, at opacity 0 on every place. Fixed in `base.css:987-998`: the loop is paused while closed. Evidence: `playState` reads paused when closed, running when open and paused again after closing.

## Should-fix
3. **The Ask bloom animates layout on a huge blurred layer** (STANDARDS 7; *from code*). `.veil-pool`, `.veil-tint` and `.veil-rise` (`base.css:984-986`) grow `width` and `height` from 0 to 500vw by 400vh over 1000 ms, and `.veil-pool` carries `backdrop-filter: blur(6px)`. That's layout plus a backdrop repaint of a layer five times the screen, on every frame. Fix check: opening Ask starts no transition on `width` or `height`. Size the layers once and grow them with `scale` from about 0.02, keeping the same mask. Owner: session B (dock).
4. **Opening the dock starts 66 transitions, 7 of them layout** (STANDARDS 7; *from code*). On open: `width` on `form.dock`, 4 `button.tool` and `.dock .end`, plus `padding-left` on `.field` (`base.css:923-937`), all at 460 ms. Fix check: opening Ask starts no `width` or `padding` transition on the dock. Use `scale` or `clip-path` for the tools, and a fixed track with `translate` for the field. Owner: B. Feel needs watching.
5. **Board's side panel reflows the whole stage** (STANDARDS 7; *from code*). `.stage` transitions `margin-left` over 460 ms (`base.css:567`) when `.boards` opens. Fix check: opening the boards panel starts no `margin-left` transition; move the stage with `translate`. Owner: B.
6. **Onboarding cards grow by width and flex-basis** (STANDARDS 7; *from code*). `.ob-card` uses `width 500ms` and `.ob-stage` uses `flex-basis 400ms` (`base.css:778-780`). Fix check: opening an onboarding card starts no `width` or `flex-basis` transition. Owner: session A.
7. **Onboarding's demos loop forever** (motion.md: anything moving on its own for more than 5 s gets a pause control). `mv-coach` (1.6 s, on the ghost button) and 13 `mv-wave` voice bars (1.1 s) are infinite (`mvp.css:896-916`). Fix check: after 6 s on #welcome, no running animation has infinite iterations. Stop after 2–3 cycles, or loop only while the step is in view. Owner: A.

## Notes
8. **Four motion vocabularies in the design system.** `base.css` has `--ease-*`, `--press`, `--morph` and `--dur-*`. `transitions.css` has `--duration-*`, `--ease-smooth-out` and others. `ui.css` uses `--m-*`. Session A's branch adds `--dur-tap/swap/enter/exit/turn` and two new curves. The curve `cubic-bezier(0.22, 1, 0.36, 1)` has nine names: `--ease-settle`, `--ease-smooth-out`, `--m-out`, `--page-slide-ease`, `--page-fade-ease`, `--shake-ease`, `--morph-close-ease`, `--learn-ease` and `--avatar-ease-in`. `--ease-spring` equals `--ease-bounce`, and A's new `--ease-out-strong` (0.23, 1, 0.32, 1) is a near-twin of `--ease-settle`. `mvp.css` has 49 raw motion values against 29 token uses. Fix check: one canonical set, with every other name an alias of it (`var(...)`), and no new raw `cubic-bezier` outside the token block. Owner: A, as the only token editor.
9. **Ask's timing is long for something used tens of times a day** (motion.md: modals and screen changes 300–500 ms; exits faster than enters). The bloom opens over 1000 ms after a 90 ms delay, and the page wash waits 340 ms. Closing takes 600 ms, longer than the dock's 460 ms open. Proposal: open in 500 ms or less, close in 250 ms or less. The bloom is a signature moment, so this is the lead's call.
10. **Time chips re-stream the whole label.** Each click restarts 7 `t-stream-w` words with blur and opacity over 350 ms (motion.md: small swaps 200–300 ms). Fix check: a chip click animates only the words that changed, in 300 ms or less.
11. **Reduced motion still grows the bloom.** The reduced block (`base.css:1007-1011`) stops the drift and dust but leaves the 1000 ms `width`/`height` growth. Fix check: under reduced motion, opening Ask only fades opacity.

## Passes
- The pack tear and card flip wait for the student. Pack and OpenCard timers only finish a landing or a close (`OpenCard.tsx:169-178`, `Pack.tsx:75-78`). From code.
- Press feedback came in under 16 ms on Today's time chips (earlier audit).
- Icon motion is hover-only, 180–320 ms on the settle curve, and off under reduced motion (`icons-motion.css:1-8, 58`).
- Canvas loops (Sky, AsciiField) skip drawing when hidden or settled and respect reduced motion (`Sky.tsx:127-140`).

## For a person to decide
- **The bloom's length** (note 9): keep 1 s as a signature moment, or bring it to the 500 ms house limit?
- **Keep `mx` as a choice in the switcher?** It's still selectable; it just isn't the default.
- **House rules vs the Emil standards.** Screen changes: house 300–500 ms vs Emil under 300. Stagger: house about 100 ms vs Emil 30–80. Press scale: house 0.96 vs Emil 0.97. We followed the house rules; say if you want them changed.
- **Watch the bloom and the dock on a real screen.** Frame rate wasn't measurable from this session.

Coverage: /mvp #welcome, #today, #map, #board, #arena, #notebook, #you at 1280x800, ASCII look with Chalkboard; live animation inventory for the time chip, Ask open and close, screen changes and dock hovers; static scan of all tracked CSS. Not covered: frame rate and feel at a real refresh rate (the pane was throttled), the Board lesson player, the Arena voice states, the pack and open card live, and 1440 width.
