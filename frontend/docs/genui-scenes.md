# Manim-style teaching as GenUI

## The decision

The board keeps Manim's look and teaching grammar, but it doesn't run Manim. The model writes a validated scene script, and the browser draws it live.

## Why not run real Manim in the product

- Manim renders video files. A scene takes seconds to minutes to render, so a student's follow-up question can't change it while it's playing.
- Video has no tappable parts. The "tap where 7 goes" moment needs real elements on the board.
- Generated Manim is arbitrary Python. Running model-written code on a student's request is a prompt-injection risk.
- The submission has to start with one `docker compose up` on a machine with no GPU, in under 5 GB, with no other network calls. Manim plus a TeX install would use a large share of that (estimate, not measured).

Real Manim is still fine offline, for a few pre-rendered clips of stock ideas that ship as files.

## What already exists

| Manim idea | In the app today |
| --- | --- |
| Mobjects | `NODES`, `EDGES`, `SLOTS`, `LADDER`, `edgePath`, `wobble` in `src/base/lesson.ts` |
| `Write`, `Create`, `Indicate` | `draw()` and the `.ink` stroke animation |
| Scene timeline | The `say` / `draw` / `beat` / `wait` engine in `LearnBoard.tsx` |
| `wait_until_bookmark` | `say(text, id, [fractions])`, which fires drawing at points in a sentence |

## The architecture

1. **Scene library, written by us.** A fixed set of typed components: `Tree`, `Ladder`, `Array`, `Table`, `Graph`, `Timeline`, `Equation`, `Code`, `Rule`, `Slots`, and for the product path `Funnel`, `Quote`, `Matrix`.
2. **Scene script, written by the model.** JSON only, through LiteLLM: which component, what data, and a list of beats, each with a line to say and an action (`draw`, `highlight`, `transform`, `ask`).
3. **Layout, computed by code.** The model says "a search tree with these keys". Code places every node, so the model never gives coordinates and nothing can overlap.
4. **Validation before anything is drawn.** Check the schema and check the facts in code (is it a valid search tree, does the stated answer match). On failure, retry once, then fall back to a stock scene for that skill.
5. **Asking is a beat.** An `ask` beat pauses the timeline and opens tappable slots. The answer is written as evidence, which is what awards points and moves the card.
6. **Side questions.** Pausing keeps the scene's state. The model answers on top with a temporary overlay, then the timeline resumes from the same beat.
7. **Caching.** Key scenes by skill, level and misconception, so a common mistake is generated once. That covers latency and token cost.

## Voice

Beats sync to word timings from the speech engine, the way manim-voiceover uses bookmarks. Options that stay within the no-outbound-calls rule are a small local TTS in the compose project, or a TTS model behind LiteLLM. Browser `speechSynthesis` only counts if the voice reports `localService === true`, because some voices are network-backed.

## Build order

1. Move the binary search tree lesson out of `LearnBoard.tsx` into one scene script, with no visible change.
2. Add a second scene (`Funnel`, for Metrics) from the same engine. That proves it isn't tree-only and gives the founder path a real lesson.
3. Connect the model behind the validator, with the stock scenes as fallback.
