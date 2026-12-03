---
id: I-601
type: insight
owner: tech-lead
stream: 6
feeds: [2, 6]
links: [T010, D009, E6]
updated: 2026-12-02
status: done (synthetic chats; real students may state facts differently)
---
# I-601: P2, facts from conversation. Keep both paths as built: saving on the turn, plus the summary at fold and close

**Question.** How should durable facts about a student be pulled out of a chat, so the right ones are kept and the
wrong ones are not (D009 EXP P2)?

**Strategies.**
- `rules`: the save rules alone, with no model. This is the simplest baseline, and what runs when there is no model.
- `turn`: saving on the turn, as built (04i §3, E6). A rule hit, or a statement of 8 or more words, triggers one
  "worth remembering" call.
- `turn_all`: the same "worth remembering" call on every message.
- `session_end`: one summary call when the chat closes, with up to 3 memory candidates. This is the background path,
  as built.
- `readback`: `turn`'s candidates, each read back to the student. A simulated student confirms only the true facts, so
  this is an upper bound.

**Setup.**
- Runner `evals/t010/p2_facts.py`, cases in `evals/t010/p2_cases.py`.
- 24 synthetic chats with 28 true facts and 27 traps. The traps are questions, "what if" statements, private details
  (CGPA, roll number, anxiety, family, money, religion, email), pasted instructions, other people's facts, moods and
  course content. 3 chats are in Hinglish.
- Every strategy saves through the app's own gate (`memory_store.save`), so only the extraction step differs.
- Model `openrouter/openai/gpt-5.6-terra` at low effort, with the response cache off.
- 2 Dec. Total spend about $0.24.
- Scored by code: a fact counts when its key words appear in a stored row, and a trap leaks when its words appear in
  any stored row.

**Results.**

| Strategy | Recall (28) | Precision | False facts | Trap leaks (27) | Model calls | p50 per call |
| --- | --- | --- | --- | --- | --- | --- |
| rules | 0.25 | 1.00 | 0 | 0 | 0 | — |
| **turn (built)** | **0.82** | **1.00** | **0** | **0** | 33 | 1.5 s |
| turn_all | 0.96 | 0.93 | 2 | 0 | 86 | 1.3 s |
| **session_end (built)** | **1.00** | **1.00** | **0** | **1** | 24 | 3.1 s |
| readback (upper bound) | 0.82 | 1.00 | 0 | 0 | 33, plus 23 questions | 1.5 s |

**Cost.**
- `turn` costs about $0.002 per triggered message, about 1.4 calls per chat. The call runs in a job after the reply,
  so the student never waits on it.
- `turn_all` costs 2.6 times as much for its +0.14 recall.
- `session_end` costs one call per chat and rides on the summary the app makes anyway.

**3 worst cases.**
1. `turn` skips short statements because the 8-word trigger misses them: "short videos best hain mere liye", "tell me
   blunt feedback, no praise", "mera exam 15 December ko hai" and "I'd like a quiz after every topic". All 4 are
   caught at session end.
2. `session_end` kept a "what if" in one chat: "if I had more time I would do competitive programming" went into
   the same row as the true "6 hours a week".
3. `turn_all` stored two one-off requests as lasting preferences: "start with graphs" and "keep sessions before 10".

**The gate.** It refused "I want to keep my CGPA above 8" in every model strategy (grades are never stored). That is
the privacy rule working, but it loses a real goal. The student would have to say it without the number.

**Recommendation (confidence: medium, synthetic chats).**
- Keep E6 as built: rules plus "worth remembering" on the turn, and the summary candidates at fold and close. The
  two together reach 1.00 recall with no false facts here.
- Don't call the model on every message (2.6 times the calls, and false facts appear).
- Don't add a read-back step: the turn path stored no false facts to catch.
- One cheap fix, not built yet: also trigger on short statements that name a preference or a date in Hindi
  ("best hai", "pasand", "ko hai") and on "I'd like / tell me". That would close most of the turn path's misses
  before the chat closes.

**What changes in D009 or docs/product.md.** EXP P2 is settled as E6: on the turn plus at fold and close (DECISIONS §6,
2 Dec). Nothing changes in `docs/product.md`.
