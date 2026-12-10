# v3 redesign brief (every fork reads this first)

The user's verdict on v2: "box box card card big numbers", overengineered, boring, glassy-ish, colours not matching
grounds, appendix half goldmine half nonsense. This is their last shot at winning. v3 is designed **from the message
down**: for each slide, first write the one thing a judge must get in 3 seconds, then pick the visual form that makes
that thing *visible without reading*, then add only the words the picture can't carry.

## Laws (break one and the slide is wrong)
1. **No layout boxes.** A rectangle with a fill or a border is allowed only when it is a *real object*: a product
   card/creature card, a product window or screen crop, a key/button/chip from the product, a chat bubble, a paper
   document. Never to group text. Never three equal cards in a row. Group by whitespace, alignment and hairlines.
2. **Variance.** Adjacent slides never share a form. Forms to draw from: chalk drawing, tally/pictogram, typographic
   scale (size = data), single statement, orbit/loop, annotated real UI (pins + leader lines), object-on-desk
   (paper/card laid out), transformation (before → after of the same object), network/constellation, barcode/strip
   (one mark per item), event timeline, number line, slope chart, dot matrix, swimlane/sequence, flow on the desk
   (no frames, just labelled strokes), map/plan grid, bento (ONLY where Apple would use one: a recap where every
   tile is a tiny *visual*, never a big number alone).
3. **Big numbers are rationed**: at most 4 hero numerals in the whole main deck. A number otherwise sits *inside*
   the picture as a label (on the bar, at the end of the line, next to the dot).
4. **Every mark means something** and the meaning is obvious: amber = Plux / the student's step, `--good` =
   proven/passed, `--bad` = failed/broke, `--mute` = the old way / baseline / others. If a colour or icon can't be
   explained in one word, remove it. Legends only when unavoidable; label directly.
5. **Colours come only from `assets/v3/tokens.css`** (`--ink --ink-2 --ink-3 --hair --mute --accent --good --bad
   --stock --stock-rim --shadow --ground`). No hex literals in lane CSS/SVG except inside product screenshots/assets.
   That is how components match each ground (chalk era, walnut desk, next, appendix).
6. **Matte, product-made.** Surfaces are the product's matte stock/paper (look-desk/look-ascii), no glass, no blur
   panels, no glow on text. Product icons via `SMP.icon()`, product nav via the footer (already there), creature
   cards from `assets/cards/` and `assets/cards/states/`, mascot from `assets/brand/` or `SMP.chalk_mascot()`.
7. **Words**: one-line title (≤ 60 chars, spoken English, full stop). Stage text ≤ 7 words per label. No version
   labels, dates, "Source:", file paths, persona codes, "her". Numbers must come from `deck/research/facts.md`,
   `pitch/figures/new/_facts/resolved.md` (repo clone at ~/funda-interiit-presentation) or the existing slide.
8. **Pixel perfect.** 1920×1080. Title block and footer are fixed by the template; the stage is the area between.
   Align to a 24px grid, side margin 112px. Optical centre. Nothing touches the footer, nothing clipped, no
   orphaned single words, no label crossing a line. Render and LOOK at every slide you touch (see below) before
   reporting; fix until clean.

## Eras (decided)
Then (1–5) = product Chalkboard sky, everything drawn in chalk (`filter:url(#chalky)` on strokes). Now = product
Walnut desk, matte paper/walnut objects. Next (limits, vision, close) = **no dawn**: near-black with the product's
ASCII light (chalk → paper → light). Appendix = flat product ground, no sky, no glow, quiet reference pages.

## The tech lead's figure library
`~/funda-interiit-presentation/pitch/figures/new/<family>/{l1..l5,lens-*}.svg` (+ `_facts/`). Families: core-loop,
knowledge-graph, engineering-flow, guardrails-privacy, groundedness, student-memory, data-quality, evidence-field,
plan-field, journeys, survey, competition, bento. Contact sheets: `/tmp/deckwork/figs/<family>.png`. The user wants
these **in the main deck**, restyled to our system: take the *structure and the facts*, redraw them as our own
SVG/HTML on the slide's ground with token colours (not their Swiss paper/boxes; strip boxes to labelled strokes,
nodes, real objects). Pick the level that fits 3-second reading (usually l1–l3); deeper levels go to the appendix.

## How to work
- Your lane file: `build/v3/<lane>.py` with `BODIES/TITLES/CLS/TRACK/AFTER/SKIP` keyed by the slide's **current**
  title (list: run the title dump in BRIEF footer). CSS: `assets/v3/<lane>.css`, every selector scoped under a
  lane class you add via `CLS` (e.g. `.v3a`). Only touch your lane files (Lane A also owns tokens.css, eras.css,
  sky.js, deck.css template bits). Helpers you can import inside your lane: `import samples as SMP`
  (`SMP.icon(name,size,stroke,cls)`, `SMP.chalk_mascot()`), `from components import fig`.
- Build to your own file: `cd deck && DECK_OUT=$PWD/_<lane>.html python3 build/build.py`
  Render: `python3 build/shot.py _<lane>.html /tmp/deckwork/<lane> 7 8 A2` → PNGs; Read them. Contact sheets help.
- Do not run export.sh, sync_repo.sh or git. Do not edit build.py/fixes.py/samples.py (ask the orchestrator).
- Report: slide → form chosen → one line why; doubts; anything you need from another lane.

Title dump: `python3 -c "import re;s=open('_<lane>.html').read();[print(m.group(1),'|',m.group(2)) for m in re.finditer(r'data-n=\"([^\"]+)\"[^>]*>.*?<h1>(.*?)</h1>',s)]"`

## Motion (the user wants it now: tasteful, thoughtful, from the house motion doctrine)
Runtime: `assets/v3/motion.js` (read its header). Press **Q** in the deck (or open `deck.html?present`) to present.
Seams between slides are handled for you (cut-the-curve LEFT; inverse zoom at era changes; add class `seam-up` via `CLS`
for an elevation beat, `seam-pull` for an arrival). Inside a slide you only add attributes:
- `data-step="N"` = held back until the presenter's Nth click (staged reveals are the default route: the speaker
  paces the slide, the frame keeps gaining information). No data-step = arrives with the slide.
- `data-m=` `rise` (default) · `words` (waterfall title/hero line) · `draw` (chalk/SVG strokes write themselves, labels land
  after) · `grow`/`grow-y` (bars from their baseline) · `count` (a number ticks to its value) · `place` (a real object set
  down on the desk) · `in-l` (rides the current in from the right) · `mark` (an amber ring/highlight lands with a little
  overshoot) · `fade` (quiet: axes, hairlines only).
- `data-d="ms"` delay. Use **300–750ms of stillness before a payoff** (the dramatic comma). `data-cascade="rise"` on a parent
  = its children arrive as a wave (gaps shrink ×0.84).
Laws: motion must MEAN something (cause → effect: the card walks through the gates, then becomes Proven; the dot
travels to 0.636; the bar grows to its value). Every slide has at most ~3 beats. No idle loops, wobble, float, pulse or
glow. No bounce/elastic. One direction per cascade. Similar elements share one motion. Print/PDF/PNG = final frame, so the
static design must stand on its own. Verify: build, then `python3 /tmp/deckwork/motion_frames.py <html> <outdir> <prev slide n>`
freezes the seam into that slide's first frames; for builds, open `?present#N` and step with →.
