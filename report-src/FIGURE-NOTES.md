# Figure notes from the product lead (6 Dec)

The lead's picks and notes from the diagram studio. Every figure here gets acted on; the table says where it goes.

General rule: **captions are short.** A caption is one sentence: the finding and its number. Text inside a figure is a short source line, not a paragraph.

| Figure | Note | What was done | Goes in |
| --- | --- | --- | --- |
| `pd-figLandscape` competitor 2×2 | Loved. Swap dot-plus-name for a name in a box (or a logo). | Names now sit in pills, one colour per quadrant; Plux is the one loud pill | End-term report, Section 1 (related work); deck competitor slide |
| `pd-figMarket` market sizing | Do a proper market analysis; ship only if confident. Bearish/projected/bullish is cringe. | Rebuilt as a sourced bottom-up count (see the figure's source line) | Deck only, once checked; not the report unless the brief asks for it |
| `sys-figSysVtwo` system zones | Best of the three. Make it feel properly technical; fix layout. | Re-laid out as a tiered architecture diagram with ports and protocols | End-term report, Section 7 (system) |
| `al-alCasesStrip` 24 case pairs | Lots of potential; include in the final report. | Kept; caption shortened | End-term report, Section 4 (Adaptation), one column |
| `al-alHoursDumbbell` | Beautiful; caption far too long. | In-figure text cut to one line | End-term report, Section 4, next to the case strip |
| `al-alHackathon` | Good; make it much better; short caption. | Redrawn as chat → card → week, before and after | End-term report, Section 6 (Experience); demo storyboard |
| `al-alProveIt` | Good; caption way too long. | In-figure text cut to one line | End-term report, Section 5 (Mastery) |
| `al-alOcr` | Matters a lot to Adobe. Short caption; decide where it goes. | Kept; caption shortened | End-term report, Section 2 (Data: onboarding from a transcript), one column; deck slide |

## To do before the report is final (tech)

The tech side is not frozen, so these figures must be re-checked against the code on the day the report locks:

- `sys-figSysVtwo` (and V1, V3): services, ports, Docker and deploy shape, the model gateway, job queue. Today's drawing follows `docs/architecture` on `v2-final-demo`.
- Latency numbers (p95 184 ms in the report text vs 237 ms in the latest receipt).
- Any figure that names an endpoint, a table or a model.
