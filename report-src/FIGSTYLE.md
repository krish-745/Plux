# Figure style (report, survey summary, figure sheets)

Values live in `figstyle.tex`; the diagram studio (`report/IIT_5709_diagram_studio.html`) uses the same tokens. These are the rules.

The look is the Plux design system, printed: friendly and soft, lightly rounded, in the app's own colours. Every figure is TikZ (or a PDF with live text), so the PDF stays machine-readable: real text, selectable and searchable, with no rasters.

## Page fit
- Full width 17.4 cm (`figure*`), one column 8.4 cm. Draw 1:1 at that width; never `\resizebox` a figure that has text.
- **Nothing below 10 pt**, in figures as in the text (body line spacing 1.15). Hierarchy comes from weight, ink and the Allo cuts, not from size. Four steps, set once in `figstyle.tex`: one display number (`\fsBig`, 20 pt, Allo Display 720, at most one per figure); headings and names (10 pt bold ink, `\fsKicker`); content (10 pt regular ink); support (10 pt Allo Note 360 in ink2: `\fsNote`, pills, tags and the centred source line).
- The cuts are static instances of the Allo variable font (axes opsz, wght, ROND; the file name gives them): Text 14-420-40 (body), Label 14-640-60 (bold), Note 12-360-40 (support), Display 28-720-60 (the one big number).
- Captions are one sentence: the finding and its number. Report captions are small and centred (`caption` package). Inside a figure, never a paragraph: if it needs explaining, the drawing is wrong.
- No source tags or badges on data ("AISHE", "assumed"): say it once in the source line.
- Fill the slot. Draw a one-column figure at 84 mm, not a full-width one with an empty half.
- Sentence case everywhere, kickers too (`\fsKicker`: bold, ink2). No em dashes. Use the real × and ….

## Shape
- Don't round too much. Cards are filled, not outlined: a pastel fill in the role colour with that role's ink for text (`fs card=<role>`). Corners 1.6 mm.
- Zones are paper with 2.2 mm corners (`fs zone`). Full pills only for true chips: a verdict, a button, a tag in the UI (`fs pill=<role>`).
- Bars and tracks get a small 0.6 mm radius at the ends, never a round cap. Waffle squares and week blocks: 0.3 to 0.4 mm.
- Lines are soft: round caps and joins, 0.9 pt arrows with round stealth heads (`fs flow`), 0.5 pt leaders. Return paths are dashed.
- No shadows, gradients, glow, gloss, skeuomorphic props or thick left stripes. The finish is matte, like the app.

## Colour has one meaning everywhere
| Role | Token | Used for |
| --- | --- | --- |
| decide | `--c-blue` / `--sky-2` | Plux's own code that decides |
| check | `--c-pis` | a verifier, a proof, a pass, stored state the verifier reads |
| people | `--c-mar` | a student, reviewer or rater |
| model | `--c-lav` | the language model and its context |
| stop | red | refused, failed or dropped, always with a word or a cross |

- Data series use a fixed order, `fsS1..fsS4` (sky-2, marigold, deep lavender, deep pistachio). All six dataviz checks pass on white. A one-message chart puts the finding in `fsS1` and everything else in `fsMute`. Cells where darker means more use `fsSeq1..4`.
- Text is ink or ink2, or a role's ink when it sits on that role's pastel. Never set text in a series colour on white.

## Three emphasis levels
One main thing at full strength (the loud card, the highlighted series). Supporting parts in pastel. Background in paper zones and the occasional hairline. Never everything at full strength.

## Data figures (dataviz method)
- The caption states the finding with its number. One message per figure.
- Label directly instead of using a legend. Use a legend only when two or more series can't be labelled directly. Never put a number on every point.
- Keep axes and grids quiet. No dual axes. Sort bars. No "k of k" rows.
- Put the source line inside the figure (`\fsSource`), so it travels with it. Simulated or illustrative data says so on the figure itself.

## Objects over paragraphs
Each card holds a name and one line. Longer explanation goes in the caption or the text. Group with space before you reach for lines.

## Build
`report-src/lab/build-figs.sh` renders every figure macro (with `figstyle.tex`) to `report/lab-figs/*.svg` for the studio. `ONLY=cs-` builds a single sheet.
