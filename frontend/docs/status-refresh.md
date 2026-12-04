# Refreshing the frontend checklist (a Codex lane's brief)

`frontend/src/studio/status.json` is the frontend checklist: every page (place) and every feature on it. The Studio
(`/mvp?dev#studio/plan`), each brief (`#todo/<id>`), the switcher and DialKit (Pages) read it. Codex owns it: a Codex Sol keeps
it current, and Claude never edits it (Claude tells the lane what a build changed). A design session starts on track
and never waits for it.

## What the fields mean

- `design`: is the feature drawn in the frontend, on sample data if need be? `done`, `partial` or `todo`. This is the
  product lead's question: they design the frontend and can be ahead of the backend. Judge it from the latest riff for
  the flow (`frontend/src/riffs/versions.ts`, last entry per flow) and from `/mvp`.
- `wiring`: does that drawn feature talk to a real backend route? `wired`, `sample` (drawn on sample data), `none`
  (not drawn), `unchecked`. Secondary: never lower `design` because wiring is missing.
- `backend`: one line on what any branch has for it (branch name, route or tool), or "None yet".
- `needs`: what the design still lacks, in a line a designer can act on. "Drawn in vN." when done.
- `src`: the PRD rows and tickets it serves. `open`: where to see it (a `#hash` on /mvp or a `/riffs/...` URL).
- Each place's `checked` is the date it was last refreshed; the top-level `updated` is the latest of them.

## The refresh

1. Read: PRD v2 (`docs/prd_v2/` on origin/main), `ops/tasks/` and `ops/decisions/` on origin/main, every live
   `wbs/*` branch (the orchestrate skill's `branch-survey.sh`), the latest riffs and `/mvp` source on
   `wbs/1.11-prd-v2-build` (or whatever branch holds the newest frontend), and the wires delta
   (`frontend/docs/wires-delta.html`).
2. Per place: add features the PRD or a ticket asks for that are missing (design for the maximum: never drop one
   because no backend exists), update `design`, `wiring`, `backend`, `needs`, `open`, and set `checked`.
3. Keep ids stable (the briefs link to them). Never delete a feature the PRD still asks for; mark a cut with the
   decision that cut it in `needs`.
4. Edit only `frontend/src/studio/status.json`, on its own commit ("status: refresh <places>"). Never touch other
   frontend code. Run `cd frontend && npx tsc --noEmit -p .` before committing.
5. Report in five lines: what moved, what's newly missing, and any contradiction between sources.

Start it in the background at the start of a design session (design-orchestration, section 2). Lunas may split the
places; the Sol merges and commits.
