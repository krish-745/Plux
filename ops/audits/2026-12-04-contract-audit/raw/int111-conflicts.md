# int111: 1.11 (1ea453eb) vs 3.14 (origin/wbs/3.14-integration) conflicts

Key fact: 3.14 commit 72ab9a8c already synced frontend/ to 1.11 dce3da35..1ea453eb. `git diff 3.14 1.11 -- frontend` is 31 files, +82/-1014, and every line 1.11 "adds" over 3.14 sits in a wiring spot (3.14 replaced it). 1.11 has no content 3.14 lacks. The 21 conflicts are add/add because the two histories only share 16b2f951, where frontend/ did not exist. Numbers are lines 3.14 has that 1.11 lacks (-) and 1.11 has that 3.14 lacks (+), from `git diff 3.14 1.11`.

Resolution for all 21: take 3.14's file (`-X ours` while on 3.14). Nothing on the 1.11 side is newer.

| File | 3.14 side (wiring) | 1.11 side (design) | Wins |
| --- | --- | --- | --- |
| .claude/skills/team-ops/SKILL.md | one line differs | one line differs | 3.14 (check main for the later line) |
| frontend/next.config.ts | adds /api rewrite to FUNDA_API (127.0.0.1:8000) | same file without the rewrite (+1/-5) | 3.14 |
| agent/TalkScreen.tsx | Talk on /api/plux/turn SSE and dock threads, opens a thread when list empty, scripted fallback | scripted Talk only (+2/-20) | 3.14 |
| agent/VoiceRoom.tsx | Send stays open over live turns, SSE done reads turn_id | scripted call (+6/-31) | 3.14 |
| agent/agent.render.test.tsx | tests for the live Talk path (+0/-24) | scripted tests | 3.14 |
| mvp/AdminScreen.tsx | reads status, flags (clear), feedback, calls, students, reset via AdminLive/adminApi; live ids in funda.sid | sample panels (+12/-51) | 3.14 |
| mvp/ArenaScreen.tsx | GET /mock, POST /mock/answers verdict; rapid-fire next/answer; samples as fallback | sample questions only (+5/-36) | 3.14 |
| mvp/YouMore.tsx | guards persona lookup (+1/-2) | unguarded | 3.14 |
| mvp/mvp.test.tsx | test label without tmp path, live-path tests | older labels (+2/-15) | 3.14 |
| onboarding/v4/Cards.tsx | small wiring (backend goal ids, core codes) (+4/-5) | design only | 3.14 |
| onboarding/v4/Flow.tsx | live /api/onboarding calls (draft, options, check, finish stores sid) plus 1.11's replay/edit-back (72ab9a8c) | replay/edit-back, no calls (+16/-111) | 3.14 |
| onboarding/v4/script.ts | options from GET /api/onboarding/options, MCQ indexes (+19/-20) | sample PROGRAMMES, GOALS, SUBJECTS | 3.14 |
| plan/v1/Plan.tsx | calls api.ts load (week, semester, past, plan-log, model) | sample only (+0/-6) | 3.14 |
| plan/v1/Sheets.tsx | put-back/object local until cards live (+2/-4) | design | 3.14 |
| plan/v1/Today.tsx | wiring hook (+1/-4) | design | 3.14 |
| plan/v1/Week.tsx | live week data (+4/-6) | sample | 3.14 |
| plan/v1/data.ts | exports for live load (+0/-2) | sample | 3.14 |
| plan/v1/state.ts | live load state (+0/-2) | sample | 3.14 |
| today/v2/Rows.tsx | Ask row shows live proposal before approving (review fix) (+7/-21) | sample card | 3.14 |
| today/v2/Today.tsx | loads today, nudges, proposals, options (+0/-6) | sample | 3.14 |
| today/v2/state.ts | live state (+0/-2) | sample | 3.14 |

Not in conflict but 3.14-only (1.11 has deleted-equivalents): api/client.ts, base/api.ts, agent/api.ts, mvp/arenaApi.ts, mvp/adminApi.ts, mvp/AdminLive.tsx, onboarding/v4/api.ts, plan/v1/api.ts, today/v2/api.ts and their tests (11 files, status D in 3.14..1.11).

Gaps after the merge: 3.14 wires onboarding, today, plan, talk, arena, admin only. You v1, Board (LearnBoard, Make me notes, Catch it, new checked kinds) and Notebook are on sample data in 3.14 too. See int111-new-elements.json.
