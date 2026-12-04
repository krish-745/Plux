---
id: T238
type: task
owner: tech-3
status: doing
stream: 4
approver: tech-lead
links: [T214, T179, T193, T194, T237, SCO-16, 03g]
feeds: [1, 5, 6]
assigned_by: tech-3 (proposed; tech lead confirms)
updated: 2026-12-04
---
# T238: UPSC gets a graph and a goal, so students can actually use it

**Why:** UPSC is a PS Appendix A persona, and 13 of our 136 profiles pick civil services. We already hold the material: 582 sources across 26 sub-areas in `kg/upsc/ext`, plus a 4-card pack (`kg/packs/upsc.json`) with 8 CSAT notes, 3 interview notes and our own GS prelims items. But `kg/upsc/ext/README.md` says it plainly: there are no skill IDs, and the graph builder, the seed loader and retrieval don't read it. There's no `goal_upsc` in `kg_goals` either. So today a UPSC student gets nothing from it. T214 stopped at "staged" because no graph owns UPSC yet.

**Blocked on:** the tech lead naming the graph. Suggested: a small `upsc` graph, built like `design` and `founder` (outside-only courses, no institute codes).

**Do:**
1. Make the graph and a `goal_upsc` node. Its skills come from the G1 to G13 sub-areas in `kg/upsc/ext/catalog.json`.
2. Give every staged source a skill ID through the same `pipeline/ext_apply.py` path the other `ext/` trees use, so `covers` edges point at real skills.
3. Link the pack's cards to those skills: CSAT (6 units), GS prelims (8 units), mains writing (2 units) and interview.
4. Add the optional-subject chooser data. Map the main optional subjects to our humanities and social-science electives (18 HSS rows in `seed/rules/course_columns.jsonl`). Take subject choices from UPSC annual reports as links with an `as_of` date, and mark them "verify" until a person checks them.
5. Add prelims and mains dates to `seed/dated/exams.jsonl` (T194), as links with `as_of`.
6. Keep official papers, answer keys, NCERT and NIOS as links only (R-388; `03g` §4 licence rule). Don't copy their text.

**Check first:** extend `kg/tests/test_v2_quant_upsc.py`. `goal_upsc` exists, every sub-area that has files has at least 1 resource on a real skill, and the CSAT units each have 3 or more machine-checked questions (R-027).

**Done when:** that test passes on the base, `goal_upsc` shows in `kg_goals`, and a UPSC profile gets a plan whose steps point at UPSC skills, not just general reading.

**Not in this ticket:** writing the 100 GS and 80 CSAT mock items (T193), and the team-marked mains answers (T196).

**Note (tech-3, 4 Dec):** tech-3 is building this in [T245](T245-upsc-goal-usable-end-to-end.md) on `wbs/3.11-upsc-goal`, so it no longer waits on stream 4. tech-1 reviews the graph wiring. The tech lead confirms the owner change.

**Decision (tech lead, 4 Dec): the graph is named `upsc`.** It's built like `design` and `founder`: outside-only courses, no institute codes, and it sees only itself. UPSC is a Strong goal (PRD 02 SCO-16). Official UPSC papers, keys and text stay links only (PRD 10b P11), and no new data collection (product decision of 3 Dec). The build moves to T245 (tech-3). tech-1 reviews the graph wiring.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
