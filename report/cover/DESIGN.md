# Report page design system

Every page of the end-term report follows this file. The reference build is `build9.py` (round 9). Follow the rules rather than copying a page by eye, and any new page comes out right.

## 1. Fixed choices

- **Type: Allo only.** It is the brand face, in every role: body, headings, numbers, figure labels and the equation's text. Do not set any other family.
- **Light mode only.** The paper is light; only the head, the foot strip and the screen stage are dark.
- **Size floor: 10 pt for all text,** including figure labels, captions, the folio and table cells. In SVG that is a `font-size` of 3.6 at a 1:1 mm scale.
- **Body text: 10 pt with 1.15 line spacing.**
- **Units: mm.** The page is A4, 210 × 297. The side margins are 17 mm, so the text block is 176 mm wide.
- **Corner radii:** screens 1.4 mm; callouts and stages 1.4–2.4 mm. No pills, except the one Hackathon label in a diagram.

## 2. Palettes (pick one per report)

| Token | Warm | Chalkboard (the app's sky) | Use |
| --- | --- | --- | --- |
| `--paper` | #fbfaf7 | #f8f9fb | page |
| `--ink` | #16171a | #141b26 | body, headings |
| `--ink2` | #5a5d63 | #566273 | captions, labels, secondary |
| `--rule` | #e2ddd3 | #dfe4eb | hairlines (0.2 mm) |
| `--acc` | #c2611a | #b8792f | the one accent: heading numbers, first stat |
| `--accD` | #eda461 | #d8a25e | accent on dark (the lede's coloured phrase) |
| `--headbg` | #1c1d16 | #101a2b | dark head |
| `--s1` | #d9874a | #2f66b8 | data, "after" |
| `--s2` | #5a82bd | #a9b7c9 | data, "before" |
| `--wash` | #ece6dc | #e8edf4 | tracks, quiet fills |
| `--callout` | #f4ede3 | #edf1f7 | Open/Note boxes |

The chalkboard palette is taken from `frontend/src/base/base.css`: `--sky-0` #0a1020, `--sky-1` #14305f, `--sky-2` #2f66b8, `--sky-3` #a9cdf7, `--brand-amber` #d8a25e and `--c-blue` #96c5f9. Its head and screen stage carry the app's ASCII dot field: 0.3 mm dots on a 2.4 mm grid, at 16–22% opacity.

## 3. Emphasis: three levels per page

1. **Full strength, once per page:** the lede's coloured phrase on the opener, or the first stat. That is all.
2. **Supporting:** `--ink` headings, `--ink` stat numbers and the `--acc` heading numbers (4.1).
3. **Background:** `--ink2` captions, hairline rules and `--faint` rail numerals.

Don't make every number orange. Only the heading numbers and the first stat use `--acc`.

## 4. Type scale

| Role | Size / weight | Tracking | Notes |
| --- | --- | --- | --- |
| Head title | 24 pt / 640 | −3% | one line |
| Head lede | 14 pt / 540 | −1.2% | **one line, never wraps**; one phrase in `--accD` |
| Head kicker | 10 pt / 640, `--accD` | +2% | "Section 4" |
| Stat | 22 pt / 680 | −3.5% | tabular figures |
| h2 | 12.5 pt / 640 | −1.5% | `<span class=n>4.1</span>` in `--acc`; balanced wrap |
| Body | 10 pt / 420, 1.15 | 0 | pretty wrap, hyphens auto |
| Caption | 10 pt, `--ink2` | 0 | **one line, one sentence** |
| Folio | 10 pt / 700 | 0 | |

## 5. Spacing scale (mm)

`1.6 · 2.4 · 3 · 5 · 7`

- 1.6 mm: inside a group (a heading to its text, a figure to its caption).
- 3 mm: between blocks in a column.
- 5–7 mm: between subsections.
- There is always more space above a heading than below it.
- Compact is fine; crowded is not. When a page is over, cut or move content. Never drop below the scale.

## 6. Page anatomy

- **Opener** = the dark head, then a stat row of 4, then the body, then the foot.
- **Running page** = the light running head, then the body, then the foot.
- **Dark head (frozen, H1):**
  - 9 mm top padding;
  - kicker, then title, then a one-line lede;
  - the section's torn animal panel (50 mm, rotated 7°) sits top right, bleeding off the edge;
  - a soft glow in the corner (warm, or sky-blue in Chalkboard).
- **Running head:** 12 mm tall. The section number (in `--acc`) and name sit on the left, the team code on the right, with a hairline below.
- **Foot (F1):** the torn strip of the section's sky, 13 mm tall, with the folio above it at the right. Nothing else.

## 7. Primitives (semantic HTML, in reading order)

| Primitive | Markup | Rule |
| --- | --- | --- |
| Heading | `h2 > span.n` | number in `--acc`, text in `--ink` |
| Stat row | `dl.stats > div > dt + dd` | 4 on the opener and 3 at most elsewhere; a hairline above each stat |
| List | `ul > li > b` + text | small round `--acc` bullet |
| Callout | `aside.open > b` | `--callout` tint, radius 1.4 mm, **no side stripe** |
| Equation | `div.eq > math` | MathML, never an image |
| Table | `table.tb` with `caption`, `thead` | `--ink2` header, hairlines, figures aligned right |
| Screen | `div.shot > img[alt]` + `span.pin` | real app screenshot, no border or mat; soft offset shadow; numbered pins explained in the caption |
| Diagram | `svg[role=img] > title + desc` | real `<text>`; `desc` carries the data in words |
| Stage | `section.band.dark` | an inset dark panel (radius 2.4 mm) that holds screens, with a glow rising from below |
| Glow band | `section.band.warm` | a tint that fades in and out (no hard edges), for data |

## 8. Figures and screens

- **Scaling:**
  - A diagram may be drawn at any width, but its text never goes below 10 pt.
  - When the space is narrow, the diagram **wraps** (the flow wraps into rows) or **drops a column** (`d_cases(narrow=True)`) rather than shrinking.
- **Data colours:** before is hollow `--s2`, after is solid `--s1`, refused is `--stop`. Use the same meaning on every page.
- **Data must be real.** Every value comes from `figs-alpha.tex` and the facts it cites. Never invent points.
- **Screens:**
  - one screen per claim;
  - pins at the exact UI element, numbered 1, 2, 3;
  - a pair is used only for before/after.

## 9. Layouts (round 9; pick one per section, or one for the whole report)

1. **Claim rows:** full width. Each subsection's key number sits on its heading row; two even columns below.
2. **Numeral rail:** a 16 mm rail holding a faint numeral. A 2fr/1fr field: text in the wide column, a note in the narrow one, figures across both.
3. **Bands:** text in 3 columns, a dark screen stage, then a glow band for data, followed by the flow and the callout.
4. **Screen rail:** text on the left, and a 66 mm rail of real screens and the small figure on the right.
5. **Figure first:** each subsection opens with its figures, and the text runs in 3 columns below.

## 10. Checks (run before calling a page done)

- **Fit:** the probe in `build9.py` writes `data-overflow` on `<body>`. It must be `none` (headless `--dump-dom`).
- **Lede fit:** the probe also flags `lede-wide` if the lede reaches the panel.
- **Reading order:** the DOM order is the reading order. Absolute positioning is for decoration only, marked `aria-hidden`.
- **PDF:** print with Chrome's `--export-tagged-pdf`; `pdfinfo` must report `Tagged: yes`; `pdftotext` must give the text in order.
- **Taste bans** (`.claude/skills/design/references/taste.md`, craft floor):
  - side-stripe accents;
  - gradient text;
  - glossy glass;
  - everything at full strength;
  - more than one accent per page.
