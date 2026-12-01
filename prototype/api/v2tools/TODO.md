# What's left for the v2 tools

The five tool modules here work on their own and are tested. Each item below is left for later. Markers like
`TODO(open_lesson-teach)` show where the code waits for it.

## For every tool (Claude-A, step 10)

- Register each module in `tools.py`: `TOOL` in the list the model sees, `run(ctx, args)` as the executor, `LANES`
  and `ON_UNTRUSTED` in the lane and untrusted-turn filters, `STATUS` in the status line map.
- Give `Ctx` the fields the modules read: `lane`, `page`, `draft_id` (update_profile on the onboarding thread),
  `focused`, `request_text`, `staged`.
- Turn `ctx.actions` entries of `type: "show"` into the stream's `show` events (cards, map, lesson, modality).
- Check the tool list stays under 1,400 tokens (04h §3). The five schemas here come to about 1,025 tokens as
  standalone function JSON.
- Update 04h §3: open_lesson and start_modality gained an `instructions` argument (decided 2026-12-02).

## forget

- Frontend: render the `forget_memory` action as a "Forget this?" card. The tap calls
  `DELETE /api/students/{sid}/memory/{id}`.
- Copy: the card's words ("Forget it", "Forget this? ...") are a draft and need the copy owner's yes.

## update_profile

- The PRD lists programmes aids and econ; the app plans cse and me only, so the other two come back rejected.
- The PRD's hour range is 0 to 60; the onboarding check allows 1 to 40.

## show_cards

- Frontend: render the `cards` and `map` show events.
- `TODO(map-gate)`: set `MAP_GATED = False` once G-EDGE passes (R-230). The cap is 12 skills a side.

## open_lesson (`TODO(open_lesson-teach)`)

- Backend runner: `handoff.register("open_lesson", runner)`. The runner turns the handoff (card, level, page
  context, Plux's goal, steps and check) into a scene, as 04b A.5 describes: command list, lints, one repair, cache.
  It also handles 04c §3's `{preparing}` result for a scene not yet cached.
- Frontend: render the `lesson` show event and play the scene, with Plux typing on the board.

## start_modality (`TODO(start_modality-run)`)

- Backend runner: `handoff.register("start_modality", runner)`. It covers:
  - the `modality_sessions` row and the `roleplay_briefs` pick (04h §5);
  - the role play lane for M5, M6 and M8 (04c §2);
  - the timed set and mock test (M3, M4);
  - grading (04e §9).
- Frontend: render the `modality` card. The student's tap starts the session.
- Code 03g §4's defaults for Quant, Designer, Founder and civil services in place of MOD-11's rows.
- MOD-11's "Not offered" column is read strictly: only the "offered first" and "also offered" kinds are offered.
