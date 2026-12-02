# Which tools Plux sees: a decision for the product lead

Written 2026-12-02 by Claude-A (tech-3's session) for the product lead.

**Update 2, same day.** The human trimmed the overlaps. `check_change` is gone: `propose_change` takes `dry_run: true` for what-if questions and the start-topic warning (the PRD has only propose_change). `show` keeps only plan tabs and note sources; skill cards are `show_cards` (each card has its own Practise button). `look_up` and `recall` both stay: recall reads what the student said, look_up reads plan records. Typed turns now see 14 tools, voice turns 16. A live tool-choice test on the old overlap zones waits for the key top-up.

**Update, same day.** At the human's request all six built tools are now registered, and the caps were raised to 17 tools and 2,600 tokens (option 1 below). Typed turns now see 15 tools (2,352 tokens), voice turns 17 (2,585). Each tool is offered only on its 04c §3 lanes. The live eval will show whether tool choice suffers. What's left for you: confirm the raised caps in `04c` §3 and `04h` §3, or ask for option 2 or 3 instead. The rest of this note is the original analysis.

## The short version

PRD v2 caps the tool list at 12 tools and 1,400 tokens (`04c` §3, `04h` §3; the token cap is marked untested). The app is at the edge of both:

- Typed turns: 9 tools, 1,172 tokens.
- Voice turns: 11 tools, 1,397 tokens. That leaves room for one more tool of about 3 tokens, which means no room at all.

Five more tools are built and tested but not shown to the model: `forget`, `update_profile`, `show_cards`, `open_lesson` and `start_modality` (Claude-B, in `prototype/api/v2tools/`). Together they'd add about 1,020 tokens. We need you to choose what goes in.

## What the model sees now

| Tool | Tokens | What it does | On |
| --- | --- | --- | --- |
| check_change | 205 | Dry-runs a plan change or starting a topic, with its concerns | All turns |
| propose_change | 209 | Puts a change card in front of the student | All turns |
| look_up | 128 | Reads a record: course, week, semester, history, readiness | All turns |
| show | 134 | Opens something on screen or offers it as a button | All turns |
| remember | 122 | Saves a fact the student said | All turns |
| ask_choice | 112 | Asks one clarifying question with options | All turns |
| explain_path | 100 | Traces why a skill is in the plan | All turns |
| search_notes | 79 | Searches course notes | All turns |
| recall | 74 | Searches what the student said before | All turns |
| request_decision | 168 | Spoken confirm of a decision | Voice only |
| list_open | 62 | What's waiting on screen | Voice only |

## Built but not shown

| Tool | Tokens | What it adds |
| --- | --- | --- |
| start_modality | 330 | Offers a mock, interview or role play to prove a skill |
| open_lesson | 234 | Opens a lesson on a skill at a level |
| update_profile | 195 | Fills a goal and hours for a student who has none yet |
| show_cards | 183 | Shows skill cards, or the map around a skill |
| forget | 79 | Offers to forget one memory, with a tap to confirm |

## Options

1. Raise the caps. This is the obvious answer: show all 16 and set the cap at about 2,500 tokens. Every call costs more, and tool choice may get worse with more options (the PRD's reason for the cap). Since the cap is marked untested, an eval could measure that cost.
2. A tool list per lane. The PRD already gives each lane its own tools (`04c` §2), so no single list needs all 16. For example, onboarding or "just talk" gets `update_profile`, a lesson board gets `open_lesson` and `start_modality`, and the main chat keeps today's list plus `forget`. Each list stays under the caps. It costs about half a day of wiring and an eval per lane.
3. Swap within one list. For example, `show_cards` and `open_lesson` replace `show`, and `forget` replaces `list_open`. It's cheapest to build, but each swap removes something that works today.

Claude-A leans toward option 2. It keeps every tool, keeps the caps, and follows the lanes the PRD already has. It's your call.

## Also open

- Claude-B's claim matcher reads "before you A ... B" but not "do A before you learn B". A sentence in the second form isn't checked. Claude-B can widen the matcher.
- The tool schemas changed shape in this round. A live call confirmed the provider accepts strict tools before the flattening. Run one more live call before a demo.
