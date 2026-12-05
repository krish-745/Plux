# Mastery, memory, context, LLM split (helper fact sheet, v2-final 432525a2). Don't quote "p1_" table names in the report.
Mastery
- Diagnostic prototype/api/diagnostic.py: grid posterior over ability (81 pts, -4..4 logits), 3PL-style (guess floor by format). Picks most informative item on an unasked topic. Stop per subject after 2 if both agree else 3; max 4 subjects, 8 questions total. Sweep gain 4.1% vs 20% bar (proposal values).
- Each answer -> diagnostic_quiz evidence event (engine.py:391); diagnostic never sets mastery directly.
- Qgen offline app/qgen: code checks (shape,key,options,spans,numeric,leak,anonymity,licence,near-dup) then blind LLM solver + checklist judge, code counts votes. Live only with GENERATE_QUESTION=on and status verified/reviewed. No kappa found -> TODO.
- Grading deterministic (grading.py); key never sent before answer; no LLM judge in grading.
- Belief engine2/belief.py:72: mean = sigmoid(a(theta-b)); cautious = sigmoid(a(theta-0.674 sd - b)) (75% lower bound).
- Proof engine2/mastery.py:48: proven if cautious >= 0.80, >=2 distinct passed items, last answer not a miss. new->practising->proven->due (FSRS-style); due fail -> practising.
- DRIFT: ARCHITECTURE.md E3 says 0.85 bar (D017) still on base. TODO confirm which engine is live.
Memory
- Stores: turns, threads, session notes, memory rows + audit log + tombstones, instructions (memory pause), explanations, evidence_log, student_skill_state, plan_versions.
- Memory types about/goals/learning/pointers; caps 40 live rows, 5 saves/turn, 5 inferred/thread; sensitive topics refused by regex (memory.py).
- Pause, export (memory_store.py), forget cascade (forget.py).
- Thread closes on idle hours/day gap; next session reads memory index, session notes, summary, matched memory bodies (context.py).
- Plux agent memory staged in in-process MemoryLedger, not durable (ARCHITECTURE.md M8) -> TODO check.
Context
- CHAT_CONTEXT_TARGET 50,000; recent verbatim 35,000; min 4 turns; fold 10,000 (config.py:251-270).
- Block caps (docs, unverified): rules 1,200; instructions 250; card 350; memory index 600; notes 200; summary 2,000.
- Plux per-call input caps plux/calls.py: turn 50,000; side 5,000; roleplay 6,000; deadline 20 s; max 4 tool rounds.
- Output caps by effort: low 1,200; medium 4,000; high 8,000.
- Compaction: LLM 8-heading summary, code caps 1,500 words and checks identifiers; sweep on idle.
LLM calls (via model door / LiteLLM): hint, guard, route, turn (tools), side_question, explain, chat_summarize, memory_extract, rerank, onboard_fill, admin_digest, course_map, Plux agent turns, offline qgen solver+judge.
Deterministic: diagnostic choice+stop, grading, belief+proof, FSRS due, plan writes, memory gate, claims check, summary ID check, budgets/shrink, forget. Plux agent: guard, staged writes, validator on every sentence (plux/agent.py).
