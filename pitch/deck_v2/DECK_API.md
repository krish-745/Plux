# Deck API: writing a slide without reading the generator

Source of truth: `pitch/deck/build/build.py` (slides), `components.py` (helpers), `package.py` (review pack). Output: `pitch/deck/deck.html`, 1920x1080 per slide.

## 1. Calling slide() and ap()

```python
slide(body, title=None, kicker=None, src='', cls='', track=None, sub=None, appx=None)
ap(title, body, src='')            # appendix: slide(body, title=title, cls='appx', appx=next(A))
```

- `body`: HTML string, placed inside `<div class="body">` (flex row/col, gap 48px).
- `title=`: becomes `<h1>` and also the key for overrides (`SMP.BODIES`, `FX.BODIES`, `V3.BODIES`). A title can be renamed by `FX.TITLES` / `V3.TITLES`.
- `kicker=`, `sub=`: optional small line above / under the h1.
- `cls=`: extra classes on `<section>`, e.g. `'opener'` (hides the top nav), `'deep'`, `'paper'`, `'appx'`.
- `track=`: scorecard tracker on the top nav. One of Product, Personalisation, Data, Mastery, Adaptation, Engineering.
- `notes`: there is no notes argument. Speaker notes live in `pitch/deck/OUTLINE.md` (section 3) and `pitch/architecture/SPEAKER-NOTES.md`.
- Page number is automatic: `data-n` is the count, or `A<n>` for appendix via `next(A)`.
- Do not write `src=` lines, paths, dates or versions on slides (build.py blanks `src`).

## 2. Skeleton build.py writes

```html
<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Plux · Team 5709</title>
<meta name="viewport" content="width=1920">
<link rel="stylesheet" href="assets/deck.css">
<link rel="stylesheet" href="assets/eras.css">
<link rel="stylesheet" href="assets/fx_loop.css">
<link rel="stylesheet" href="assets/fx_next.css">
<link rel="stylesheet" href="assets/v3/tokens.css">
<!-- V3.CSS -->
<body>CHALKY svg filter + boil script
  <section class="slide era-then [cls]" data-n="N" data-era="then">
    <header class="head"><div class="kicker"/><h1/><p class="sub"/></header>
    <div class="body">BODY</div>
    <footer class="foot">nav · <span class="mark">{<b>plux</b>}</span></footer>
  </section> ...
  <script src="assets/charts.js"></script><script src="assets/sky.js"></script>
```

Fonts: `assets/deck.css` declares `Allo` from `assets/AlloVariable.woff2` (Virgil and `fonts/AlloDeck*.ttf` are also in the folders). Asset paths are relative to `pitch/deck/`.

## 3. Images, SVG, video

- Product window (real capture, 2x): `window(label, note, style='', img='assets/shots/x.png', crop='top left', zoom=1.0, box=(x0,y0,x1,y1), video=None)`. It calls `components.shot`. Without the file it shows a labelled slot.
  - With a matching `assets/shots/<stem>.mp4` (or `.webm`) it renders:
    `<div class="win full"><div class="pane full" style="aspect-ratio:W / H"><video class="shot live" autoplay muted loop playsinline poster="...png"><source ...></video><img class="shot still print-only" src="..."></div></div>`
  - Otherwise `<img class="shot still" src="...">`.
- Team figure (SVG, sized by width): `fig('figJourney', 'width:860px')` gives `<img class="teamfig" src="assets/figs/figJourney.svg" ...>`. One column is about 545px minimum, full width 1110px.
- Chalk SVG: `ck_svg(w,h,body)` returns `<svg class="chalkboard" viewBox=...>`; add `ck_node`, `ck_line`, `ck_label` inside.
- Card art: `card(name, chalk=False, h=300)` uses `assets/cards/skills|chalk/<name>.webp`.

## 4. Components (components.py, all return HTML strings)

- `glass(inner, cls='', style='')`: glass tile.
- `oldnew(old, new, old_label, new_label, note, vertical=False, style='')`: before/after panes.
- `swap(old, new)`: inline struck old -> new.
- `cardflip(name, h, label_old, label_new)` / `cardpair(name, h)`: chalk card to colour card.
- `mascot(h=220, cls='', style='', glow=True)`: cls `host`, `peek` or `center`.
- `chip(text, kind='')`: kind `on`, `ok` or `old`.
- `statrow(items, h=420)`: items `[(num, caption, cls?)]`.
- `tile(inner, cls='', style='')` (build.py): card; cls `amber`, `ghost`, `bare`, `board`.
- `stat(num, cap, cls='mid', unit='')`, `table(head, rows, us=None, right=())`, `test_rows(rows)`: build.py.

## 5. Layout classes (assets/deck.css)

- `row` / `col`: flex direction. `grow`: flex 1, min-width 0. `center`: centre both axes, text centred.
- `tile`: 36px 40px padding, `--row` background, radius `--r`. `label` (20px faint, top), `cap` (24px, pushed to bottom with margin-top auto), `big` (128px), `note` (22px soft).
- `win`, `pane`, `bar`, `slot`: product-window frame. `oldnew`, `on-pane`, `chalkboard`, `ck`, `ck-lit`, `ck-mark`, `ck-soft`: chalk and comparison pieces.
- `kicker`, `head`, `sub`, `foot`, `mark`, `opener`, `idx`, `big-word`: slide chrome.
- `glass`: `tile glass` (the product's lit-rim style).

Common pattern: `<div class="row grow" style="gap:var(--gap)">` then `tile(...)` children with `style='flex:1'`.

## 6. Themes (assets/eras.css)

- `era-then` (chalk on dark green slate, `--accent-era #a6dcb6`). The default for main slides (`ERA = 'then'` in build.py).
- `era-now` (amber, `--accent-era #d8a25e`). Default for appendix (`appx`).
- `era-next` (dark navy, `--accent-era #96c5f9`). Horizon.
- Tokens: `--chalk`, `--chalk-soft`, `--chalk-faint`, `--ink`, `--line`, `--hairc`, `--rim`, `--raised`, `--desk`, `--key`, `--stock`, `--stock-up`, `--stock-sunk`.
- `.slide.paper` is a light background (`--paper`), set via cls. Light is not an era; it is a class.

## 7. package.py and export.sh

- `python3 build/build.py` writes `deck.html` (`DECK_OUT` env overrides the path).
- `bash build/export.sh` (zsh on Mac; Git Bash on Windows, needs Chrome) prints deck.html to `Plux_5709.pdf`, 1920x1080 per page, then `pdfinfo`.
- `python3 build/package.py`: build, export, `pdftoppm` to `review/slides/s-NN.jpg` (needs poppler), write `review/index.html` from `review_template.html` with slide list and feedback. Then zips the package unless `--no-zip` (zip needs HANDOFF.md one folder up). Use `--no-zip` for a fast loop.
- `python3 build/shot.py <deck.html> <outdir> 7 8 A2`: one PNG per slide (`?only=N`); Mac Chrome path is hard-coded.

## 8. Main slide list (deck.html; titles shortened)

| # | Purpose | Title (abridged) |
|---|---|---|
| 1 | Title | (title slide) |
| 2 | Problem: students | Each of these students wants what their branch doesn't teach. |
| 3 | Evidence: survey | 64 of 92 survey respondents dropped a study plan. |
| 4 | What they use instead | AI chat, YouTube and seniors' notes don't know the institute. |
| 5 | Section: NOW (opener) | (opener) |
| 6 | Product: plan speeds | Plux updates one plan at four speeds. |
| 7 | Today page | Today shows one next step that fits tonight's free time. |
| 8 | Skill proof | A proof can get stronger. It can also lapse. |
| 9 | Onboarding from transcript | Plux reads the real transcript, and the student confirms it. |
| 10 | Graph | From a goal to a single skill, every link is weighted and traceable. |
| 11 | Data quality | We check every answer key and every note before a student sees them. |
| 12 | Mastery rule | A skill counts as proven only after a fresh, unaided check. |
| 13 | Mastery evidence | Plux's proof predicts a later test better than other rules. |
| 14 | Arena | Arena tests the goal itself: mocks, interviews and pitches. |
| 15 | Engine iterations | We dropped our own first ideas after testing them on real data. |
| 16 | Personalisation (planner) | Plux plans within every rule, then splits the free time. |
| 17 | Adaptation (Adobe cases) | Adobe's 8 cases on 3 students: 21 plans changed, 3 refused. |
| 18 | Agent | The agent proposes, code checks, and the student decides. |
| 19 | Engineering | One laptop, half a cent a turn, the same plan every time. |
| 20 | Where it breaks | Three things Plux still gets wrong, and our fix for each. |
| 21 | Appendix opener | (opener) |
| 22 | Appendix opener | (opener) |

Appendix A1-A38 are `ap()` slides (e.g. A1 interviews, A16 FSRS-7 vs FSRS-6, A31 Adobe cases before and after, A38 agent latency). Full list: `deck.html`. Slide numbers shift when slides are added; refer to titles.

## 9. Architecture overview and sheets

- Folder: `pitch/architecture/`. Open `index.html` in a browser: overview plus 17 sheets, each card links to its sheet.
- `plux-architecture.svg`: the same diagrams as one SVG. `SPEAKER-NOTES.md`: per sheet.
- Generator: `src/plux_sheets.py` (sheets), `src/plux_overview.py` (overview), `src/plux_lib.py` (helpers). Rebuild: `python src/build_plux.py`.
- Sheet ids in `index.html`: `overview`, `all-diagrams`, `adaptability`, `citations`, `content-pipeline`, `context`, `core-loop`, `graph-sql`, `kg-schema`, `mastery`, `memory-schema`, `model-door`, `personalisation`, `profile-schema`, `retrieval`, `scale`, `tools`, `turn-flow`, `voice`.
- Link to a sheet: `index.html#<id>`.

## 10. Rules to follow

- Numbers come from `pitch/deck/research/facts.md` only.
- Use chalk for mechanism, solid tile for evidence, amber for "now", pistachio for "proven".
- Run `python3 build/build.py` after edits, then check the slide in `shot.py`.
