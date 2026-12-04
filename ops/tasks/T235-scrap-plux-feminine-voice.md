---
id: T235
type: task
owner: tech-pm
status: doing
stream: 1
links: [T234]
assigned_by: product lead
updated: 2026-12-04
---
# T235: Scrap the feminine Plux. Plux has no gender

**Why:** The product lead decided on 2026-12-04 that Plux is "it": nothing female, no gendered words anywhere. The PRD still says otherwise, and the copy rules and the lint follow the PRD, so new strings keep coming out feminine.

**What to change (on main):**

| File | Line(s) | Now | Change to |
| --- | --- | --- | --- |
| `docs/prd_v2/03b-plux.md` | §2 table (about lines 27-32) | The case for a female Plux | Plux has no gender. Keep the UNESCO "I'd Blush If I Could" point, which argues against a female assistant |
| `docs/prd_v2/03b-plux.md` | about line 146 | "would ask her for help" | "would ask Plux for help" |
| `docs/prd_v2/research/05b_copy_voice.md` | about line 48 | Gendered-agent research used to set Plux's register | Note it as background only |
| `docs/prd_v2/research/05b_copy_voice.md` | about line 85, rule 1 | "Plux speaks of herself in the feminine" | Plux avoids gendered verb endings: imperatives, present-tense "hai" forms, and structures where the object carries the agreement. The same tactics the file already uses for the student (rule 2) |
| `docs/prd_v2/research/05b_copy_voice.md` | about line 237, rule 10 | "feminine for Plux" | "gender-neutral for Plux and the student" |
| `docs/prd_v2/research/05b_copy_voice.md` | about line 250, copy lint | Checks only the student's endings | Also flag feminine or masculine first-person endings in Plux's lines (karti/karta, gayi/gaya, sakti/sakta …) |
| `docs/prd_v2/research/04_voice_tech_genui.md` | about line 335 | "one female voice" | Choose a voice that doesn't read as a gender, or record it as an open question |

Also search the evals and copy decks for strings that already use feminine first-person forms, and list them.

**Done when:**
- No PRD part or research file gives Plux a gender.
- The copy lint flags a gendered first-person Plux line.
- A one-line decision is filed: "Plux has no gender (2026-12-04, product lead)".

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note (5 Dec, tech-pm):** all table edits and the PRD pronouns done (03b, 05b, 04 line 335); copy-lint row extended in 05b (doc only: no lint script exists); filed D024. Grep of evals, persona, app, seed, prototype, bank for feminine first-person Plux strings: 0 hits, nothing to list. Status stays doing.

**Where the work is (5 Dec, tech-pm orchestrator):** branch `wbs/2.22-plux-no-gender-o` (2e359743), decision `ops/decisions/D024-plux-has-no-gender.md`. Open: 03b line 29 still says the voice reads as a woman's (point it at the open voice question in 04); no lint script exists.

**Note (5 Dec, tech-pm):** PRD/copy changes and the focused check are on `wbs/4.t235-pm-t235` (`2b778472`, `e0e95484`); the bounded scan found no Plux she/her references in backend, seed, prompt or frontend source paths. Broader PRD copy references remain for follow-up: 03-experience, 03c, 03f, 05_gamification_copy, 07, 10 and README.
