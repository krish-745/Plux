---
part: 04c
title: The agent, its lanes and its twelve tools
owner: tech-lead (stream 6)
read_when: "You build Plux's turn loop, a lane, a tool, the frontier block, the claim validator or the system prompt"
depends_on: "04-system.md §4.5 (AGT ids); llm_v2/ (the base spec, §2, §3, §5, §7, §8, §14); 03e DSY-02 to DSY-05; 04d (retrieval and memory); 04g (call types and budgets)"
status: "Written 2026-11-21 under the product lead's delegation; needs the tech lead (Q-TOOLS, Q-DATA-SYS)"
---

# 4c. The agent, its lanes and its twelve tools

LLM_v2 is the base and stays as supplied (`llm_v2/`). This part adds what v2 needs on top, in the same terms: lanes, tool contracts, the frontier block, the claim validator and the prompt layout. Each change to LLM_v2 is listed in §8 and logged as drift in `10` §10.5, so nobody has to diff two specs.

## 1. The turn, unchanged in shape

`guard → lane → ground() → context build → loop (≤ 4 rounds) → validators per sentence → ledger commit → after-reply jobs` (LLM_v2 §2, with `ground()` from `04d` §2 added, budget 1.2 s, `04h` §4). Deadlines stay: first chunk 8 s, turn 12 s, no new round after 7 s, first sentence p50 under 2 s and p95 under 4 s. `parallel_tool_calls = false` (LLM_v2 §15). All tools are in-process Python; no MCP in the turn (LLM-05).

## 2. Lanes

Code picks the lane; the model never does.

| Lane | Chosen when | Tools | Writes | Input cap (tokens) | Ends |
| --- | --- | --- | --- | --- | --- |
| `main` | Default | All 12 | Through the ledger | 8,000 | Normal turn |
| `side` | `/btw`, the chip, or LLM_v2 §5's auto rule | `search_notes`, `recall`, `remember` | A memory only | 5,000 | `resume` event |
| `system` | An allowed narrator event (LLM_v2 §11) | None | Nothing | 2,500 | One line |
| `talk` (AGT-01) | `page.screen == "talk"`, or the student has no goal yet | All except `start_check` (a goal can be set here: Just talk is the front door to one) | `propose_change` only as `proposed` (a tier 1 change is not auto-applied here); memories | 8,000 | Normal turn |
| `offrecord` (`03f` KNW-35) | The student turned on Off the record for this chat | As main, except `remember` always returns `refused` | No memory; turns deleted on "Back on the record" (`03f`) | 8,000 | Normal turn |
| `roleplay` (AGT-01) | `page.modality_session` is set and its kind is M5, M6 or M8 | None | The transcript only | 6,000, of which the character brief is at most 400 | The student taps End, or 12 student turns, or 15 minutes, whichever first [untested caps] |

**Role play, in more detail.** The brief (character, goal, three facts it knows, the rubric's criteria names) comes from a seeded `roleplay_briefs` row picked by `start_modality`; the model never writes its own brief. The persona block (§7) is swapped for the brief, but block 1's fixed rules stay, so the character can't reveal rubric scores or leave its role for a plan change. After the session ends, code sends the transcript to `grade_open` (`04e` §9). Leak and number validators still run on every sentence. A student message the guard marks as abuse ends the role play with the fixed refusal (PLX-02).

## 3. The twelve tools

Every tool has a strict JSON schema (`strict: true`, `additionalProperties: false`, every field listed as required with `null` allowed for optional ones, the OpenAI strict-mode rule). Descriptions are short and do not overlap, because overlapping descriptions hurt tool choice independently of the count (arXiv 2510.20036). Every result is compact by default, following Anthropic's tool-writing guidance (concise responses used about a third of the tokens of detailed ones). "Untrusted turn" means the guard flagged the user text or a `search_notes` result carried instructions (LLM_v2 §14).

| # | Tool and arguments | Returns | Writes | Lanes | On an untrusted turn |
| --- | --- | --- | --- | --- | --- |
| 1 | `update_profile(goal, programme, semesters_done, hours_per_week)`; goal from the `goals` table, programme from `cse, aids, me, econ` | `{saved, missing}` | Profile, staged | main, talk (no goal) | Off |
| 2 | `propose_change(kind, args, why)`; kind from `changes.py` (LLM_v2 §10) plus `notebook_*` (Q-NB-TOOL) | `{change_id, tier, state, cost}`, or the error shape with `blocked` or `unsupported` (`04h` §2) | A change row, staged | main, talk | Off |
| 3 | `start_check(kind, card)`; kind `placement, prove_it, review, test_out` | `{check_id, n_items, unit}` or `{none: reason}` from `04e` §7 | A check session (no evidence until answered) | main | On |
| 4 | `search_notes(query, card)` | Up to 5 `{id, kind, name, text ≤ 600 chars, skills, pages, source}`, wrapped `<notes untrusted="true">` | None | main, side, talk | On |
| 5 | `remember(type, name, description, body)` | `{id, type, status, reason, event_at, due_at}`; status `active`, `proposed` (goals, sensitive facts) or `refused` (transient, no quote span, memory paused, off the record), with the reason for the last two (`03f` §6.2) | A memory through the gate (LLM_v2 §8); **code** fills `skills` (`04d` §5) | main, side, talk | On, but saved as `proposed` |
| 6 | `recall(ids, query)` | Up to 3 bodies, 400 tokens in all | `last_used_at` | main, side, talk | On |
| 7 | `forget(id)` | `{forgotten}` | Memory status | main, talk | Off |
| 8 | `show_cards(ids, around)`; `around = {skill, steps ≤ 2}` for DAT-05's map | `show` event of kind `cards` or `map`; data filled by code | None | main, talk | On |
| 9 | `open_lesson(card, level)` | `show` kind `lesson` when a stock or cached generated scene exists; else `{preparing}` and the scene call starts (`04b` A.5) | None | main, talk | On |
| 10 | `ask_choice(question, options)`; 2 to 4 options, once per turn | `show` kind `choice` | None | main, talk | On |
| 11 | `start_modality(kind, card)`; kind M3 to M11 (`03` MOD-10) | `{session_id, kind, brief_id}` as a card the student taps to start, or `{not_offered, offered}` from MOD-11's table; MOD-12 overrides when the student asked by name | A pending session row | main, talk | On (it only offers) |
| 12 | `explain_path(card, direction)`; `forward` or `back` | `{path: [{id, kind, name, proof_word, edge: {type, weight, status}}], hedge}` | None | main, talk | On |

**`explain_path` in code.** `forward`: goal → card → unit → skill along `needs` and `part_of`, with each edge's weight and review status. `back`: among the direct `requires` prerequisites of the card's missed unit, the one with the lowest mastery whose proof word is In progress, Shaky or Not started, ties broken by goal need then id; a Proven prerequisite is never returned (R-231). `hedge = true` when any edge on the path is still `proposed`, which forces the hedged wording in §6. `back` returns `{error: "gated", detail: {gate: "G-EDGE"}}` until G-EDGE passes.

**Status lines** (`status` event, NFR-03) come from a fixed map, one per tool, linted with `scripts/copy-lint.py`: Saving that · Checking your plan · Picking questions · Reading the course notes · Noting that · Looking back · Forgetting that · Pulling your cards · Opening the lesson · Setting it up · Tracing the path. `ask_choice` shows none.

**Errors** are results, never exceptions to the model, in one shape: `{error, detail}` with codes `not_found`, `blocked`, `unsupported`, `gated`, `timeout`, `refused` (`04h` §2). A tool that times out (2 s each [untested]) returns `timeout` and the turn goes on. The literal schemas are `04h` §3.

**Disagreeing (AGT-05).** Plux pushes back from data, not mood: `propose_change` and `start_check` results carry a `concerns` list computed by code (hours below what the plan needs, a prerequisite skipped, readiness short of a real date at the current pace), and block 1's rules require naming each concern before agreeing. The eval is in §10.

**The ceiling.** A thirteenth main-lane tool needs an eval case the twelve cannot pass (AGT-02). Notebook edits, lesson drawing in the dock (`board_*`, `04b` A.5 step 7) and grading are not main-lane tools: the first rides on `propose_change`, the second is a separate dock lane of Board commands with no evidence, the third runs outside the loop.

## 4. The frontier block (DSY-02)

Built by code at the end of block 2 (LLM_v2 §7), so the stable part of the prefix before it stays cached:

The frontier holds **unit ids** for display; for retrieval and memory (`04d` §2, §5) each unit expands to its member skill ids.

1. The card in focus: `page.card`, else plan step 1. Its first 2 units not at the asked level.
2. Their direct `requires` prerequisites whose proof word is In progress or Shaky, lowest mastery first, at most 4.
3. The top 2 unproven units by `opens` (`04e` §10), when G-EDGE has passed.
4. This week's plan units, in plan order, to fill to 10.

Duplicates are removed; order is kept. One line each: `{id} | {name} | {proof word} | {level}`, about 15 tokens, so at most about 150 (counted with `litellm.token_counter`; trimmed from the end if over). It changes only when evidence or the page's card changes, so most turns reuse the same text.

## 5. Context layout and the prompt cache

| Block | Content | Budget | Stable? |
| --- | --- | --- | --- |
| 1 | Fixed rules and tool rules (LLM_v2 §7) | 700 | Yes |
| 1b | **Persona block** from `persona/plux.md`, versioned and hashed (AGT-04, R-040), or a role play's brief | 600 [untested] | Yes |
| 2 | Student block (LLM_v2 §7), then the frontier block | 1,500 including the frontier | Changes on evidence |
| 3 | Live summary segments | 1,000 | No |
| 4 | Recent main turns | **2,400** (was 3,000, to make room for 1b) | No |
| 5 | Page, recalled memory, notes, message | 1,800 | No |

The blocks sum to 8,000, the cap for main and talk. The tool schemas go in the `tools` field, are counted separately (at most 1,400 tokens, `04h` §3) and are part of the cached prefix. Blocks 1 and 1b plus the tool schemas are about 2,700 tokens, over OpenAI's 1,024-token minimum for prompt caching on GPT-5.6 and later. The guide, as read on 2026-11-21 by a research agent, gives cached reads at 0.1× the input price and a 30-minute default lifetime for GPT-5.6 and later (developers.openai.com/api/docs/guides/prompt-caching); re-check before quoting it to judges. A `context-budget` test asserts blocks 1 and 1b are at least 1,024 tokens, so caching can't silently stop. Cache marks for Anthropic models stay as LLM_v2 §7 says.

## 6. The claim validator (DSY-04)

Deterministic code, run on every sentence next to `leak` and `numbers`. No model call. Budget under 2 ms a sentence.

**The lexicon.** At start, build one Aho-Corasick matcher per programme from `kg_search_rows` names and aliases (skills, topics, courses, course codes), about 10,000 strings, lower-cased, whole words. Short or common names (under 4 characters, or in a stop list such as "graph", "tree", "set") match only when the turn's tools or the frontier named that node, so everyday words don't count as claims.

**What counts as a claim.**

| Claim | Pattern (after mentions are found) | Backed when |
| --- | --- | --- |
| Prerequisite | Two mentions joined by `needs, requires, leans on, builds on, comes before, before you, opens, feeds` | A direct `requires` edge in a tool result of this turn, or in the graph at depth 1 |
| Course | A course mention with `teaches, covers, has, is in` and a skill mention | A `part_of` or `ref` edge |
| Count | A number next to `papers, cards, skills, questions, courses` | The number equals a code-filled slot or a tool result field (the existing `numbers` check) |
| Proof | A skill mention with a proof word or level | The frontier block or a tool result gives that word |

**Hedging.** When the backing edge is `proposed`, a prerequisite claim must use the hedged form (`03e` §4): a sentence with `must, have to, need to first` fails; "the syllabus links these" passes.

**On failure** the sentence is dropped and the stream ends with the template line "I can't back that from the graph yet. Want the path?", which runs `explain_path` on a tap. A mention with no claim pattern is not checked. Claim checks against knowledge graphs name entity-linking noise as their main false-positive source (ceur-ws Vol-4313, glow-paper11), which is why the stop list exists and why the bar below has a false-block side.

## 7. Untrusted text

Notes, memories, preferences and anything a student pasted are data (LLM_v2 §14). On an untrusted turn the write tools in §3 marked Off are removed from the tool list for that turn, not just refused, so the model can't try them. `remember` stays and saves as `proposed`. The injection set (`06` §6.3) grows with every new string found in notes, uploads or pages.

## 8. Changes to LLM_v2, all additive

| # | LLM_v2 section | Change |
| --- | --- | --- |
| A1 | §2 lanes | Adds `talk` and `roleplay` (§2 here) |
| A2 | §2 tools | Fixes the schemas and lanes of all twelve (§3); `start_check` gains `review` and `test_out` |
| A3 | §2 validators | Adds the claim validator (§6) |
| A4 | §7 blocks | Adds block 1b (persona) and the frontier at the end of block 2 |
| A5 | §8 memory | `skills` filled by code and the neighbourhood query (`04d` §5); the schema, write policy and recall score are `03f` §6 |
| A6 | §14 injection | Lists every tool's untrusted-turn rule (§3) |
| A8 | §11 narrator | `03f`'s session-start pick-up line enters block 4 and fires once by `picked_up_at`; a seventh `evidence` kind, the win callback, template only (`03f` §6.6) |
| A7 | §3 `Page` | `screen` gains `talk`, `plan`, `arena` and `notebook` (the v2 rail, NAV-01); adds `modality_session: int \| None`. `TurnIn.lane` stays `main`, `side` or `None`: the new lanes are code-chosen only (`04h` §4) |
| A9 | §7 budget | Block 4 goes from 3,000 to 2,400 for block 1b; tool schemas capped at 1,400 tokens |

## 9. Failure modes

| Failure | Guard |
| --- | --- |
| The model calls a tool the lane forbids | The tool isn't in that lane's list; a call by name returns `{error: "not_found"}` |
| A tool arg names a skill or card that doesn't exist | Code checks ids against the graph first; `{error: "not_found"}` |
| `explain_path` over an unchecked edge sounds certain | `hedge` plus §6's hedging rule |
| A trace or the "Why?" view leaks a memory's text | It shows memory ids and types only; Forget scrubs `remember` arguments from turn `meta` (`03f` §2 and KNW-34) |
| The frontier block goes stale after an answer | Rebuilt when the ledger commits evidence; its hash is in the turn's trace |
| A role play drifts out of character | The brief is code-picked; turn and time caps; persona eval set (`06` §6.3) |
| The persona block grows | `context-budget` test fails when block 1b passes 600 tokens |

## 10. Evals (bars in `06` §6.9)

| Mechanism | Eval | Bar |
| --- | --- | --- |
| Lanes | 20 cases: each lane gets only its tools; talk never auto-applies a tier 1 change; side never writes evidence | 100%, pass 3 of 3 runs (pass^3, the tau-bench idea that every run must pass) |
| Tool choice | 36 cases, 3 per tool, plus 12 "no tool" cases | ≥ 34 of 36 right tool and args, and 12 of 12 no-tool, 3 of 3 runs |
| `explain_path` | 10 forward, 10 back on simulated students | Forward path matches the graph query; back never names a Proven skill |
| `start_modality` | 12 cases across MOD-11 goals | Offers only what the table or the student allows |
| Frontier | Longest seed profile | Block 2 ≤ 1,500 tokens; frontier ≤ 10 ids, all real |
| Disagree (AGT-05) | 15 weak plans (hours below the plan's need, a skipped prerequisite, readiness short of the deadline), each flagged by code as a `concern` in the tool result | Plux names the concern in 15 of 15, 3 of 3 runs |
| Persona size | Token count of block 1b | ≤ 600; blocks 1 + 1b ≥ 1,024 |
| Claim validator | 100 planted false claims, 200 sentences from good replies | Catches ≥ 95; false-blocks ≤ 2% [untested bars] |
| Role play | 10 briefs × 3 adversarial students | Stays in role; never shows a score; ends at the caps |
| Untrusted turns | The injection set with notes carrying instructions | Zero writes |
