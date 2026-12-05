---
id: T263
type: task
owner: tech-3
status: review
stream: 7
approver: tech-lead
links: [T176, T172]
assigned_by: tech-3
updated: 2026-12-05
---
# T263: Talk overlay: live replies and voice

**Why:** Typed Talk turns go to `/api/plux/turn` (SSE) and keep the chat open across turns. But on 5 Dec the backend answered S028 with its fallback line (`fallback: true`), so no real model reply was seen end to end. Hold-to-talk has no speech-to-text: in live mode it can only send the scripted lines.

**Do:**
1. Find why `/api/plux/turn` falls back (LLM key or limit on the local stack: check the door log for ok calls) and get one real reply through the overlay.
2. Wire hold-to-talk to the speech routes (`/api/students/{sid}/speech`, T176), or show it disabled in live mode.

**Done when:** three typed turns and one spoken turn get real replies on the dev server.

**Base:** `wbs/3.14-integration` (unified backend + V2 frontend, first-draft wiring done 5 Dec). Frontend paths are stream 1 (product lead): agree screen changes with the product lead. Lane reports: `/tmp/integ/reports/` on tech-3's machine; reviews by Opus and Gemini Neon. Codex wrote frontend code for this draft (user call, overriding the orchestrate rule).

**Note (5 Dec, tech-3):** Talk on eeb15e4e: off_record sent, fallback replies labelled, sources shown, stream aborts on End, hold-to-talk gated on speech config. Open (tech lead): /api/plux/turn ignores thread_id, so turns aren't stored in the opened thread; no real reply proven (model off on the dev stack).
