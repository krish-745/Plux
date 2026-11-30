# The design system

This is the default look (`ascii`). You can see every part live in Studio › Design system (`/mvp?dev#studio/system`). The CSS is the truth. This page holds the rules the CSS can't say.

## The material

There are three surfaces and nothing else. None of them blur.

| Surface | Made of | Used for |
| --- | --- | --- |
| **Raised** | A stock face (`--stock`, `--stock-up`), a lit rim (`--rim`, a 1px gradient border) and a soft shadow (`--raised`, `--raised-hi`) | Things you use: cards, controls, secondary buttons |
| **Sunk** | `--stock-sunk` with `--sunk` (an inset shadow and a light bottom lip) | Things you put something into: chip tracks, fields, progress grooves |
| **Paper** | `--primary` with `--key-gloss` and `--key` | The one action, and the current tab |

The ground is the sky's ASCII glow. On Today it is dimmed to 0.45 so the cards lead.

## Emphasis: how much attention a thing asks for

There are four levels. A view spends the top one once.

1. **Ground.** Text on the page with no surface: an empty state, a caption.
2. **Quiet.** A faint outline (`--quiet-line`, `--quiet-fill`): peeks, status, the streak badge. It rises to resting when the pointer or focus arrives.
3. **Resting.** The raised material.
4. **Now.** Paper.

If two things on a screen are paper, one of them is wrong.

## Buttons: a ladder of four

| Rung | Class | When |
| --- | --- | --- |
| Key | `.pill.accent` (or `.paper`, `.light`) | The one action in the view. A trailing arrow leans 2px on hover |
| Secondary | `.pill` | Other actions |
| Quiet | `.pill.ghosted` (or `.outline`, `.ghost`) | Dismiss, "not now", optional actions |
| Danger | `.pill.danger` | Leaving or dropping something. The word is red, never the slab |

Sizes are `.small`, `.go` (the hero action) and `.block`. Disabled goes flat with faint text. Pending dims. Buttons on paper cards (`.mv-change`, `.mv-impact`) keep their own ground-coloured rules. The ladder uses `:where()` so those rules win.

## Core parts

All of them are ui-sdk behaviour with our classes on top.

- **Field:** `.ui-field`, `.ui-label`, `.ui-input` or `.ui-textarea`, `.ui-hint`, `.ui-error`. The error sits beside the field and says how to fix it.
- **Progress and meter:** `.ui-progress` and its parts. The fill is revealed by `clip-path`, never `width`. Indeterminate progress names its step ("step 2 of 4").
- **Status:** `.ui-status[data-state]` uses a shape and a word: idle is a ring, working spins, needs-you is an amber diamond, done is a solid dot, failed is a cross.
- **Kbd:** `.ui-kbd`, for shortcuts such as `/` and `1` to `6`.
- **Menus, tooltips, dialogs, toasts, switch, checkbox, segmented, tabs, slider:** these are in `ui.css`.
- **Arena and Notebook parts** live in `src/base/ds/`. They are shown under Studio › Design system › Arena & Notebook, with every state.
  - **Arena** (`Arena.tsx`):
    - `ScenarioCard`: offered, text only, or not offered.
    - `Timer`: digits; the ring and bar are kept only as the experiment.
    - `TurnCount`.
    - `TalkControl`: idle, listening, thinking, speaking, interrupted, or failed, so text takes over. It holds the page's one loop, which pauses when the tab is hidden.
    - `Transcript`: partial, cut off, or reflex.
    - `Character`: steps out, in character, or back.
    - `RubricReport` and `CriterionCard`: graded 3 times, agreed or split, and capped.
    - `PastResults`, `MockFlag` and `SaveMistake` (Save after a mock, NB-04).
  - **Notebook** (`Notebook.tsx`):
    - `NotebookPage`, with blocks for text, own words, scene, question and citation, and a Loose section.
    - `MasteryDot`, which shows the engine's state.
    - `Cite`, `CiteCard` and `Claim`.
    - `DiffProposal`: margin by default, or inline or side by side; proposed, editing, accepted with Undo, or declined; your own block is marked.
    - `VersionHistory`, `CheatSheet` and `NotebookEmpty` (empty, or closed during a check).
  - **Shared states** (`States.tsx`): `StepLoader` (working, slow, done), `Offline`, `FailedSave` and `ModelDown`.
  - **What to use, and the local tokens to promote:** `ops/tmp-arena-notebook-inventory.md`.

## Motion

The numbers come from the `ui-craft`, `emil-design-eng` and `choreograph` skills.

- UI motion stays under 300 ms. Frequent actions animate opacity or colour only, in 150 ms.
- Press is `scale 0.97` over 160 ms on `--ease-settle`, and the shadow tucks under. Disabled never scales.
- Hover lives inside `@media (hover: hover) and (pointer: fine)` and never moves layout.
- Only a few things loop: the sky, the working status, an indeterminate bar, the recording state and the top-left Plux mark. Each one stops under reduced motion and pauses when hidden.
- Under `prefers-reduced-motion`, movement and scale fall back to opacity.
