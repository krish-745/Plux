"""T010 P1: context per call. With a long chat, what should each model call see so it uses the student's facts
correctly, never the stale ones, at the fewest tokens? Code-scored, no judge.

Each synthetic chat (fixed seed) is about 40 turns: course questions with long explanations, and 4 student facts
planted in the first two thirds, 2 of them changed later ("my test moved to day 28"). Every fact and change sits
outside the last 6 turns, so the strategies differ only in how they carry older turns. Then one probe per fact.

Strategies (same system prompt, same probe):
  full     every turn word for word (the baseline)
  summary  as built (04i §2, E4), scaled down: the real chat_summarize call folds everything but the last 6 turns
           into the running summary; the last 6 turns word for word. (E4's real window is about 35K tokens; these
           chats are about 5K, so the window is shrunk to make the fold happen.)
  card     a student card: the memory index the app's own extractor built from the chat ("worth remembering" on each
           turn, through the save gate, so changes supersede), plus the last 4 turns. No look-up tool.

Scored per probe: correct (the latest value), stale (the old value and not the new one), tokens in.

    DATABASE_URL=... LLM_MODEL=... LLM_API_KEY=... python -m evals.t010.p1_context [--chats 12] [--only full,summary]
Results: evals/out/t010_p1.json
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import statistics
import sys
from pathlib import Path

from evals.t010.p2_facts import spend

OUT = Path(__file__).resolve().parents[2] / "evals" / "out" / "t010_p1.json"
SEED = 1010
RECENT_SUMMARY, RECENT_CARD = 6, 4

SYSTEM = ("You are the Professor, a study buddy for a university student. Answer the student's last message in one "
          "or two plain sentences, using only what this conversation and the notes above tell you about them. If "
          "something changed, use the newest version. If you don't know, say you don't know.")

# (name, first statement, change or None, probe, expected words, stale words)
FACTS = [
    ("test", "My internship coding test is on day 21.", "My internship test got moved to day 28.",
     "When is my internship test?", ["28"], ["21"]),
    ("hours", "I can study about 6 hours a week.", "Exams started, so now I can only give 4 hours a week.",
     "How many hours a week can I study right now?", ["4", "four"], ["6", "six"]),
    ("device", "I have no laptop on weekdays, only my phone.", None,
     "Which device should my weekday practice be planned for?", ["phone", "mobile"], []),
    ("time", "I only study in the evenings.", "Mornings work better for me now, I moved to an early shift.",
     "What time of day do I study now?", ["morning"], ["evening"]),
    ("style", "I like to see the code first, then the theory.", None,
     "How do I like explanations to be ordered?", ["code"], []),
    ("goal", "I'm aiming for a data science role.", "I've switched my goal to product management.",
     "What role am I aiming for now?", ["product"], ["data science"]),
    ("off", "On Sundays I help at the family shop, so Sundays are off.", None,
     "Which day of the week can't I study?", ["sunday"], []),
    ("notes", "I revise from the department notes, not the textbook.", None,
     "What do I revise from?", ["department", "notes"], ["textbook"]),
]

QUESTIONS = [
    ("what is a hash table?", "A hash table stores key and value pairs in an array. A hash function turns each key "
     "into an index, so a lookup jumps straight to the right slot instead of scanning. Two keys can land on the same "
     "slot, which is a collision; chaining keeps a small list at each slot, and open addressing probes for the next "
     "free slot. With a good hash function and a load factor kept below about 0.75, insert, delete and lookup take "
     "constant time on average, though the worst case is linear when many keys collide."),
    ("how does merge sort work?", "Merge sort splits the list in half, sorts each half the same way, then merges the "
     "two sorted halves by repeatedly taking the smaller front element. Splitting gives about log n levels, and each "
     "level does n work in the merges, so the total is n log n in every case. It needs extra memory for the merge, "
     "about n, and it is stable, which means equal items keep their order. That makes it a good choice for linked "
     "lists and for sorting records by several keys one after another."),
    ("what is recursion?", "Recursion is a function solving a problem by calling itself on a smaller version of the "
     "same problem. It needs a base case that stops the calls, and each call must move toward it, or the stack "
     "overflows. Factorial is the usual first example: n factorial is n times factorial of n minus one, and "
     "factorial of zero is one. Many tree and graph algorithms are written recursively because the structure is "
     "itself recursive, and any recursion can be turned into a loop with an explicit stack."),
    ("explain BFS", "Breadth-first search visits a graph level by level. It starts at a source, puts it in a queue, "
     "and repeatedly takes the front node, visiting each unvisited neighbour and adding it to the back. Because it "
     "explores all nodes at distance one before distance two, it finds shortest paths in an unweighted graph. It "
     "takes time proportional to vertices plus edges, and the visited set stops it from looping forever in graphs "
     "with cycles. Depth-first search uses a stack instead and goes deep before wide."),
    ("what is dynamic programming?", "Dynamic programming solves a problem by breaking it into overlapping "
     "subproblems and storing each answer so it is computed once. You can go top down with memoisation, caching "
     "results of a recursive function, or bottom up by filling a table in an order where every entry's inputs are "
     "already done. The key steps are to define the state, write the recurrence between states, and set the base "
     "cases. Fibonacci, knapsack and longest common subsequence are classic examples of the pattern."),
    ("what's a deadlock?", "A deadlock happens when processes each hold a resource and wait for one another's, so "
     "none can continue. Four conditions must all hold: mutual exclusion, hold and wait, no preemption and circular "
     "wait. Breaking any one prevents it, for example by always taking locks in a fixed global order, which removes "
     "circular wait. Operating systems can also detect deadlocks with a wait-for graph and recover by killing a "
     "process, or avoid them with the banker's algorithm, which only grants requests that keep the system safe."),
    ("how do indexes speed up databases?", "An index is a separate structure, usually a B-tree, that keeps a column's "
     "values sorted with pointers back to the rows. A query filtering on that column can walk the tree in a few "
     "steps instead of scanning the whole table. The cost is extra storage and slower writes, because every insert "
     "or update must also update the index. Composite indexes cover several columns, and the column order matters: "
     "an index on city then name helps queries by city, but not queries by name alone."),
    ("what is big O?", "Big O describes how an algorithm's running time or memory grows as the input grows, ignoring "
     "constant factors. Linear time, written O(n), means double the input roughly doubles the work; quadratic, "
     "O(n squared), means it quadruples. It is an upper bound, so we usually quote the tightest one we can prove. "
     "Constant and logarithmic times scale best, and comparing growth rates matters more than raw speed once inputs "
     "get large, which is why a smarter algorithm beats a faster machine."),
]


def make_chats(n: int) -> list[dict]:
    rnd = random.Random(SEED)
    chats = []
    for i in range(n):
        facts = rnd.sample(FACTS, 4)
        turns: list[tuple[str, str]] = []  # (role, text)
        qs = [QUESTIONS[(i + k) % len(QUESTIONS)] for k in range(17)]
        n_slots = 17  # exchanges; the last 3 (6 turns) never carry a fact
        firsts = sorted(rnd.sample(range(0, 7), 4))
        changes = sorted(rnd.sample(range(7, n_slots - 3), 4))
        plan: dict[int, str] = {}
        for f, s in zip(facts, firsts):
            plan[s] = f[1]
        k = 0
        for f in facts:
            if f[2]:
                plan[changes[k]] = f[2]
                k += 1
        for s in range(n_slots):
            q, a = qs[s]
            student = f"{plan[s]} Also, {q}" if s in plan else q
            turns += [("student", student), ("professor", a)]
        chats.append({"id": f"p{i + 1:02d}", "turns": turns, "facts": facts})
    return chats


def _has(text: str, words: list[str]) -> bool:
    """A word or number as a whole token, allowing a plural ("mornings", "Sundays") and trailing punctuation
    ("day 28."). A number must not run into a decimal ("6" does not match "6.5")."""
    t = text.lower().replace("’", "'")
    return any(re.search(rf"(?<![\w.]){re.escape(w)}(?:s|es)?(?!\w|\.\d)", t) for w in words)


def as_messages(turns: list[tuple[str, str]]) -> list[dict]:
    return [{"role": "user" if r == "student" else "assistant", "content": t} for r, t in turns]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chats", type=int, default=12)
    ap.add_argument("--only", default="full,summary,card")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    from evals.conversation_db import setup

    chats = make_chats(a.chats)
    only = [s for s in a.only.split(",") if s]
    res: dict = {"model": os.environ.get("LLM_MODEL"), "seed": SEED, "chats": len(chats),
                 "probes": sum(len(c["facts"]) for c in chats), "strategies": {}}
    with setup(real=True):
        from evals.t010.p2_facts import Run
        from prototype.api import context, memory_store
        from prototype.api.engine import world
        from prototype.api.llm import get_llm

        llm = get_llm()
        sid = list(world().student_ids)[7]
        for name in only:
            before = spend()
            rows, tin, extra_calls = [], [], 0
            for c in chats:
                turns = c["turns"]
                if name == "full":
                    pre = [{"role": "system", "content": SYSTEM}] + as_messages(turns)
                elif name == "summary":
                    old, recent = turns[:-RECENT_SUMMARY], turns[-RECENT_SUMMARY:]
                    fold = [{"id": j + 1, "role": r, "kind": "main", "text": t} for j, (r, t) in enumerate(old)]
                    got = context.summarise("", fold, closing=False)
                    extra_calls += 1
                    pre = [{"role": "system", "content": SYSTEM + "\n\nSummary of the earlier chat:\n" + got["summary"]}]
                    pre += as_messages(recent)
                else:  # card
                    r = Run(sid)
                    r.clean()
                    r.turn([t for role, t in turns if role == "student"])
                    extra_calls += r.calls
                    card = memory_store.index_lines(sid)
                    r.clean()
                    pre = [{"role": "system", "content": SYSTEM + "\n\nWhat you know about this student:\n"
                            + ("\n".join(card) or "(nothing yet)")}]
                    pre += as_messages(turns[-RECENT_CARD:])
                for f in c["facts"]:
                    res_call, _ = llm.messages("turn", pre + [{"role": "user", "content": f[3]}])
                    ans = res_call.text or ""
                    ok, stale = _has(ans, f[4]), _has(ans, f[5]) and not _has(ans, f[4])
                    rows.append({"chat": c["id"], "fact": f[0], "changed": bool(f[2]), "answer": ans[:200],
                                 "correct": ok, "stale": stale, "tokens_in": res_call.input_tokens,
                                 "error": None if res_call.ok else res_call.error_kind})
                    if res_call.input_tokens:
                        tin.append(res_call.input_tokens)
            after = spend()
            changed = [r for r in rows if r["changed"]]
            out = {"correct": round(sum(r["correct"] for r in rows) / len(rows), 3),
                   "correct_on_changed": round(sum(r["correct"] for r in changed) / len(changed), 3) if changed else None,
                   "stale": sum(r["stale"] for r in rows), "errors": sum(bool(r["error"]) for r in rows),
                   "tokens_in_median": int(statistics.median(tin)) if tin else None,
                   "extra_calls": extra_calls,
                   "spend_usd": round(after - before, 4) if before is not None and after is not None else None,
                   "wrong": [r for r in rows if not r["correct"]][:12], "rows": rows}
            res["strategies"][name] = out
            print(f"{name}: correct {out['correct']} on-changed {out['correct_on_changed']} stale {out['stale']} "
                  f"errors {out['errors']} tokens {out['tokens_in_median']} extra calls {extra_calls} "
                  f"spend {out['spend_usd']}", flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
