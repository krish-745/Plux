# Canvas design range checks

Designer tasks use deterministic measurements under [STU-01 and STU-02](../../../docs/prd_v2/03g-studio-and-deep-goals.md). Open critique and aesthetic judgment stay in practice under STU-03. The assets support T173 and T179.

## Export for the Canvas owner

Export the rendered Canvas state as one version-1 document conforming to [schema.json](schema.json). The schema defines this lane's export format. The Canvas save and rendering integration belong to the Canvas owner.

- Export screen frames as `frames` with stable, unique IDs, a solid `fill` token, `spacing` containing actual padding and gap values, and ordered `layers`. A frame is one screen. Coordinates are CSS pixels from the parent origin.
- Export visible flat layers as `text`, `target`, `rect` or `instance`. A detached visual copy exports as ordinary layers. An instance exports its actual `component_ref` and active `variant` from Canvas state. Component dimensions supply the hit box for its instances. Export other interactive targets with their effective hit-box width and height.
- Export the resolved RGB palette in `tokens`, keyed by token name. On layers and surfaces, `color` and `fill` refer to those names. A text layer's optional solid `fill` is the actual background directly behind the text. With no text fill, the frame or variant fill is the immediate background. The contract models solid opaque sRGB paint and flat layers. Canvas should reject unsupported effects such as gradients, transparency and unresolved overlapping backgrounds at export.
- Export text sizes in CSS px, weight numerically, and line height as a multiplier. For body copy, export displayed line breaks. Within a line the checker counts Unicode code points, including internal spaces. Label and heading lengths are exempt. Use the actual rendered text role and metrics.
- Export each button or input definition once in `components`. Its states contain the same ordered, locally identified layers. Component variants use the variant's origin and paint. There are no nested instances or per-instance overrides in v1.

Use [card.json](fixtures/card.json) for a standalone screen and [component.json](fixtures/component.json) for a reusable button. Run from the repository root:

```sh
uv run --project kb python -m bank.scripts.design_ranges.check bank/scripts/design_ranges/fixtures/component.json --task design_reusable_control
```

The CLI prints JSON and exits 0 for a pass or 1 for a failed assessment. Every selected rule returns `passed`, `measured`, `range` and `source`. Measurements give zero-based paths such as `/frames/0/layers/1` and include the value and outcome at each location. Invalid references, duplicate IDs, schema errors and empty submissions score 0. The score is the percentage of selected checks passed, rounded down. A task passes when all selected checks pass. The default CLI applies all eight hygiene checks. A task ID selects the assessment in [tasks.json](tasks.json). The brief gives the practice context and the listed checks define the scored evidence.

## Ranges

| Check | Range and interpretation | Source |
| --- | --- | --- |
| Contrast | At least 4.5:1 for ordinary text, or 3:1 for text at least 24 CSS px or 18⅔ CSS px bold (weight ≥700). Compare unrounded WCAG sRGB ratios. Disabled states use the same range for this task. | [WCAG 2.2 SC 1.4.3 and large-scale text](https://www.w3.org/TR/WCAG22/#contrast-minimum). The task includes disabled text as a local requirement. |
| Target size | Both dimensions at least 24 CSS px. | [WCAG 2.2 SC 2.5.8](https://www.w3.org/TR/WCAG22/#target-size-minimum). The task applies the minimum without exception rules. |
| Spacing | All offsets, padding and gaps are within 1 CSS px of a multiple of 4 CSS px. A multiple of 8 also qualifies. | [Carbon spacing scale](https://carbondesignsystem.com/elements/spacing/overview/) and [Designer KG, 8pt spacing](../../../kg/design/ext/courses/des_l1_seeing.json). The tolerance is task policy. |
| Line length | 45–90 characters per rendered body line, inclusive. The reading-column task requires a body line. | [Practical Typography, line length](https://practicaltypography.com/line-length.html). |
| Line height | 1.3–1.6 times font size on every text layer. | [USWDS line-height guidance](https://designsystem.digital.gov/design-tokens/typesetting/line-height/) and [Designer KG, readability](../../../kg/design/ext/courses/des_l1_seeing.json). The numeric band is task policy. |
| Type scale | 1–5 distinct sizes across the document. Each adjacent ratio is at least 1.2. Each required component variant also receives the type-scale check. | [Designer KG, type scale](../../../kg/design/ext/courses/des_l1_seeing.json). The count and ratio are task policy. |
| Palette | Zero undeclared paint references across surfaces and layers. Paints reference tokens even when an equivalent literal RGB is available. | [Design Tokens Format Module](https://www.designtokens.org/tr/2025.10/format/) and [Designer KG, design tokens](../../../kg/design/ext/courses/des_l1_making.json). |
| Alignment | At most 3 groups of direct-layer left edges per surface. Sort x positions and group each position within 2 CSS px of its group's first edge. | [Designer KG, alignment](../../../kg/design/ext/courses/des_l1_seeing.json). The grouping method and limits are task policy. |
| Reusable component | One button or input with default, hover, disabled and error. All variants preserve ordered layer IDs and non-paint values. The four required states have distinct rendered paint signatures. At least three distinct frames use instances of that same definition. Every submitted state meets the applicable ranges and contains readable text. | [M12 and Canvas](../../../docs/prd_v2/03g-studio-and-deep-goals.md), [Designer KG, components and variants](../../../kg/design/ext/courses/des_l1_making.json) and the lane brief. |

The narrow Canvas measurements sample design hygiene. Task evidence is scoped to the eight named measurements and the reusable-control structure.

## Reference designs

[cases.json](fixtures/cases.json) identifies two complete passing designs and twelve single-edit fault variants. Each variant is the referenced design with one replacement or deletion at the listed path. Tests confirm the exact set of failing checks. A single missing state or unreadable disabled state can fail multiple dependent checks.
