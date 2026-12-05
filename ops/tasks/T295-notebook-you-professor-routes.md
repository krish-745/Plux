---
id: T295
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-05
links: [T258]
---
# T295: Routes Notebook, You and the professor still need

**Why:** These screens are wired to every route that exists (3.14 round 4). What's left is sample, now hidden or labelled in live mode.

**Gaps:**
1. **Notebook:** restore (`POST /notebook/restore`), mixes (`/notebook/mixes`), search (`/notebook/search`), `propose_change` kind `notebook` (Plux's tidy-ups), and a route listing the student's courses and skills with mastery so the books stop being sample.
2. **You:** a per-topic 60-second check (one gradable question for a skill, outside this week's plan), so "What I think" rows can offer a check. A route for open chat claims ("Prove it").
3. **Professor:** `TurnBody` ignores `thread_id` and `session_id`; no reply-feedback route (thumbs stay local); `show` events carry ids only, so the sidebar can't name the cards or map it points at.

**Done when:** each item is built or marked won't-do, with the commit in a note.
