# Demo runbook

Students: N01 (Mechanical → software engineer), C011 (Economics → quant trading), S037 (CSE → product or founder).
Demo clock: Wed 21 Oct 2026, evening (FUNDA_DEMO_DATE=2026-10-21). Mon 19 and Tue 20 are holidays.

## Start (one API, one web)
1. Postgres up (native, no Docker). Close other APIs first: each API thread keeps a connection; the demo runs one.
2. API: from the repo root, run `scripts/demo/start-api.sh`. The LLM key stays in prototype/.env and is never shown
   on screen. The script sets every flag the demo needs, including the demo date, the two weeks of history and the
   live-turn timing (`ROUND_START_CUTOFF_S=20`, `TURN_DEADLINE_S=30`). The Board needs `FUNDA_BOARD_RUNTIME=1` and
   the deck needs `P1_DAILY_CHALLENGE=1`; the script sets both, and a plain `uvicorn` start without them gives a
   Board that 404s. Reset once: POST /api/admin/reset (about 3–6 min; with history it replays two weeks).
3. Web: set `FUNDA_API` to your local API URL before building. Build and start with `next build && next start`. Set `NEXT_PUBLIC_STRICT_LIVE=1` and `NEXT_PUBLIC_DEMO_HIDE_UNBUILT=1` for the production build.
4. Warm-up (required): first run `scripts/demo/warmup.sh`. It takes about a minute (the first /plan/days after a
   restart takes about 13 s) and stops with a hint if a flag is off. Then ask one question on any student ("What is
   my next step?") and wait for the answer. The first turn after a server start can hit the round cutoff and answer
   with a stand-in line.
5. Close chat threads from the warm-up so each demo ask starts fresh (New chat, or reset).

## URLs (student is chosen by ?sid=)
- Today: /riffs/today/v3?sid=<ID>
- Plan: /riffs/plan/v3?sid=<ID>&d=today|week|semester|degree (Goals, Exams, Every card, History from the side list)
- Arena: /riffs/arena/v2?sid=<ID> · You: /riffs/you/v2?sid=<ID> · Notebook: /riffs/notebook/v2?sid=<ID>
- Cards: /riffs/cards/v2?sid=<ID> · Board: /mvp?sid=<ID>#board · Admin: /mvp?sid=<ID>#admin
- Onboarding: /riffs/onboarding/v4 → "Replay <ID>'s answers" (lands on that student's Today)

## The live agent moment (S037)
On Plan → This week, press "/" and ask once, in a fresh chat:
"I have a hackathon this Saturday, can you move my plan around it?"
Expected: one reply plus a card "Sat 24 Oct kept free for hackathon · 1 h 8 of study moves to Fri 23 and Sun 25".
Approve → "Done. Your plan has moved." Sat empties; Fri and Sun take the study; the week stays 8 h of 8 h.
Don't ask it twice in the same chat.

## Onboarding with a live "Prove it" (any of the three)
/riffs/onboarding/v4 → "Replay <ID>'s answers". The replay fills the steps in, offers the student's course (N01
Calculus and Linear Algebra, C011 Probability and Stochastic Processes, S037 Data Structure) and presses Prove it.
You answer the three questions live (keys A–D work). The right options are in [prove-it-answers.md](prove-it-answers.md),
and they come in the same order every time. 3 of 3 → "proven on day one", and the pass shows "Proven · can teach". The answers then
go on the student's own record ("That's on your record now…"), the plan re-plans, and History shows it. Then the
replay lands on that student's Today. Do it after the cases, or reset afterwards: it changes the week.

## The 8 Adobe cases
The [side-by-side proof](case-proofs/index.html) covers N01, C011 and S037. Use a fresh reset per case for a clean demonstration.

| # | Case | Student | Where to look |
|---|---|---|---|
| 1 | Lower weekly study hours | All three | Plan → This week. Compare the budget and study blocks. |
| 2 | Remove open electives and credit headroom | All three | Plan → Semester → Every semester. Compare Semester 4 for N01 and S037, and Semester 7 for C011. |
| 3 | Cross the CGPA threshold | All three | Plan → Degree. Compare credit and minor eligibility. |
| 4 | Move an offering in the catalogue | All three | Plan → Semester → Every semester. Compare N01's Semester 7 and S037's Semester 6. For C011, Bioprocess Engineering moves from Semester 7 to 8. |
| 5 | Low quiz score | All three | Plan → This week for N01 and C011. Cards shows S037's changed topics. |
| 6 | High quiz score | All three | Compare This week before and after the correct answers. The verified run submitted 15, 14 and 26 correct answers for N01, C011 and S037 respectively. |
| 7 | Change the student goal | All three | Plan → Goals. Check the named goal and switch to This week for its study blocks. |
| 8 | Try an infeasible edit | All three | Admin → Students and cases → pick the student, then case 8, A limit the plan can’t meet. Enter 0, press Try it and read the rule and closest plan beside it. Additional API refusals leave the plan unchanged. |

## If something goes wrong
- A place shows "Loading your …" for long or "didn't load": the API is down or busy; Retry, or restart the API.
- Plux answers with a stand-in line: the model call timed out; ask again once.
- Never shows sample data in this build: if you ever see "Finish Search trees" or "Fest" days, the web isn't the strict build.
