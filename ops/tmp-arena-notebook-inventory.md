# Temp: Arena and Notebook design-system inventory (2026-11-30)

Temporary. These are the parts Arena and Notebook will be built from. The pages aren't built ("don't make those pages… just form the design system", product lead). Fold this into the PRD design part once it has been reviewed, then delete the file.

**Where it lives.** The parts are in `frontend/src/base/ds/`: `arena-notebook.css` plus `Arena.tsx`, `Notebook.tsx` and `States.tsx`. The lab is Studio › Design system › "Arena & Notebook" (`frontend/src/studio/ArenaNotebookLab.tsx`). Every state is shown side by side.

## Sources, and where they drift

- **Arena:** `docs/prd_v2/03-experience.md` §3.3 (MOD-10, M1 to M11), §3.4 (VOX-01 to VOX-07) and §3.14 (Arena row); R-105, R-106, R-107 (`05b`); `03b-plux.md` line 98, the step-out line; `04-system.md` line 22 ("Rubric, 3 gradings, agreement rule").
- **Notebook:** NB-01 to NB-09 (`03` §3.15) and R-178 to R-186 (`05b`).
- **Gaps:** `ops/design-gaps-prd-v2.md` (untracked), the Arena and Notebook tables, G2 and G5.
- **Drift:**
  - The task named `prd-v2` as the source. That branch is the 19 November copy and has no NB rows at all, so Notebook was read from `main`.
  - `prd-v2-merge` still calls Plux "she" in NB-05. `main` says "it", which is right.
  - On §3.3, `main` adds MOD-11's note that `03g` §4 replaces the Quant, Designer, Founder and civil-services rows, and the Studio line (M12 to M23).
  - Other `main`-only rows were checked: R-108 (viva), R-109 (answer writing, "graded 3 times; agreement shown"), R-110 (teach-back) and R-255 (a role play "ends at 12 turns or 15 minutes and goes to grading").

## Inventory: every state each place needs

**Have** means the part exists already. **Built** means it was added in this pass. **Not yet** means it isn't built.

### Arena

| Part | States | Source | Status |
| --- | --- | --- | --- |
| **Scenario card**: who you'll face, the brief, the rules, one Start | offered · not offered by default (the student can still ask, MOD-12) · voice or text-only (no mic) · capped (weak or medium evidence) | M5 to M9, MOD-11, MOD-12, R-105, R-107 | Built |
| **Timer** | calm · last minute · last 10 s · paused · over (handed to grading) · turn cap (12 turns or 15 min) | M3, M4, R-255 | Built, with 3 options in the lab |
| **Talk control** | push to talk: idle, held (listening) · hands-free: listening, Plux thinking, Plux speaking · interrupted (barge-in: audio stops, only what was heard is kept) · mic blocked or voice failed, so text takes over | VOX-03, VOX-05 | Built |
| **Live transcript** | your turn (partial, still landing) · its turn · cut off where you interrupted · reflex line (true whatever the answer) · text mode | VOX-03, §3.4 reflex lane | Built |
| **Plux in character** | the step-out line before the start · in character (a role badge; the face goes neutral, no coaching) · back to Plux at the end | `03b` line 98 | Built |
| **Rubric report** | per criterion: score, quoted answer, 3 gradings · grading 1 of 3, 2 of 3 · all agree (counts) · disagree (shown, doesn't count) · capped, never proof alone · Save on flagged or wrong (NB-04) | R-105, R-109, `04` line 22, NB-04 | Built |
| **Past results** | a result with its feedback · in grading · gradings disagreed · empty (none yet) | §3.14 | Built |
| **Mock flag** | flag quietly during a timed mock, no Save (NB-04) · flagged | NB-04, R-181 | Built |

### Notebook

| Part | States | Source | Status |
| --- | --- | --- | --- |
| **Notebook page** | course view with skill headings in syllabus order, each with its mastery dot from the engine (NB-06) · Loose (no skill yet) | NB-02, NB-03 | Built |
| **Blocks** | text · scene (a live drawing; placeholder here) · question (try again, logs no evidence) · citation · own words · author shown (yours, Plux's, saved word for word) | NB-01, NB-02 | Built |
| **Plux's edit as a diff** | proposed · accepted (Undo) · declined · editing · touches your own block (marked, needs a yes) | NB-05, R-182 | Built, with 3 options in the lab |
| **Version history** | list of versions with who changed what · restore | NB-05 | Built |
| **Citations** | inline chip · open (the class note and the sentence it supports) · "No class notes for this skill" | NB-09, R-186, BT-12 | Built |
| **Cheat sheet** | one page laid out by code · Download (stays on your machine) | NB-08, R-184 | Built |
| **Empty** | no notebook yet · pane closed during a check (NB-06) | NB-06, R-185 | Built |

### Shared states (G5)

| Part | States | Source | Status |
| --- | --- | --- | --- |
| **Step loader** | names its step ("Reading your answer", "Grading 2 of 3") · done · slow (past 600 ms) | R-011, R-012 | Built |
| **Offline** | banner, work kept locally | R-260 | Built |
| **Failed save** | in place, with Retry, nothing lost | R-271 | Built |
| **Model down** | a code-led reply takes over (PRN-12) | R-273, R-374 | Built |

### What exists already, and was reused, not rebuilt

- **`look-ascii.css`:** the raised, sunk and paper surfaces (`--rim`, `--raised`, `--raised-hi`, `--sunk`, `--stock*`) and `--quiet-fill` and `--quiet-line`.
- **`ui.css` and ui-sdk:**
  - Popover (`.ui-pop`), for the open citation.
  - SegmentedControl (`.ui-seg`), for the diff view.
  - Toast, Dialog and Tooltip.
  - Toggle, whose pressed state is the push-to-talk model.
- **`Icon.tsx`:** `MascotIcon`, Plux's ink face in a cap, used for every Plux mark here.
- **Not reused:** `.ui-pop` still has a backdrop blur, and the look has none. The citation popover overrides it locally.

## References (marked.dev)

The lead's saved refs are 6, all already used by the look: the stretching tab, Plasma One, the comment kit, the storage card, the suggestion card with undo, and the state-sequence button. Nothing saved covers voice, rubrics or documents, so the rest is from Explore. The links are below. The refs are stills, so no timing claims are made from them.

| For | Ref | Taken |
| --- | --- | --- |
| Talk control | [Voice orb with four moods](https://marked.dev/ref/84f7cfaa-0776-5f95-9b11-2d7cf4511a2d) | Ready, listening, thinking and speaking as one object with the transcript under it |
| Talk control | [Recorder that grows from a pill](https://marked.dev/ref/574c4c9d-1687-5f6b-93d4-2354f2f34eb7) · [pill with live waveform](https://marked.dev/ref/f059b6fa-55ab-5de3-8f09-6ae57c2412f9) | Level bars and the timer inside the control |
| Step loader | [Agent pill that unfolds its log](https://marked.dev/ref/2829a23b-a719-5f81-8b9c-f9185665de59) · [thinking states](https://marked.dev/ref/c79ad6db-265f-547a-9712-44ef2a8f5457) | The wait names its step, with time, then collapses |
| Rubric report | [Risk scores in a PR review](https://marked.dev/ref/fa3459d9-aa6f-5600-9392-11ba12decbe0) | Criterion, level word, one-line why; the score never shown as colour alone |
| Diff | [AI rewrite that highlights changes](https://marked.dev/ref/c75ad308-fa8a-5842-9c89-0e772a7abb2d) · [cut facts wait in the margin](https://marked.dev/ref/f177bba1-408d-5591-8522-b33a88e2fc97) | Inline marks with accept/undo; what's cut stays visible and restorable |
| Citations | [Citations that preview their source](https://marked.dev/ref/da4fb644-ba40-5306-964e-49b4e8d0b1f9) · [inline chips to a list](https://marked.dev/ref/9f048dce-c861-5ba3-b8c5-d985d8ac18d3) | Hovering a chip lights the sentence it supports |
| Transcript | [Notes ready when the call ends](https://marked.dev/ref/91a18c37-6f66-5c04-8b1e-e15f109e8728) | Timestamps on the right, in tabular figures |
| Failed save | [Toasts with Retry](https://marked.dev/ref/368239a5-ace3-5790-bf32-1ca299e2644f) | Failure with one Retry, no new toast pile |
| Empty | [Empty with a falling document](https://marked.dev/ref/7814883b-bdb1-55e3-bc48-8f43731efac6) (from the earlier note, #50) | One object drops in on a dark ground |

**Gaps.** These searches came back empty: "diff accept reject changes", "AI edit suggestion diff", "timer countdown" and "score report rating breakdown". Searching "timer" found only voice recorders. Nothing in the catalogue shows a countdown under pressure or a rubric report.

## Experiments, and what to use

(filled in after trying them in Chrome)

## Local tokens to promote (for the parent)

(filled in as built)

## For the product lead to decide

(filled in as built)
