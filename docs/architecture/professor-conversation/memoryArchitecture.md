# Memory architecture: what the Professor keeps about a student, and how

This describes what is built as of 2026-11-21:
- `prototype/api/memory.py`: the rules, with no database and no model;
- `memory_store.py`: writes and reads;
- `vectors.py`: embeddings, off by default;
- `forget.py`: removal.

The design is in [03-memory-and-instructions.md](03-memory-and-instructions.md) and
[memory-architecture-v2.md](memory-architecture-v2.md). How memory reaches the model is in
[contextMgmtStrategy.md](contextMgmtStrategy.md). If this file and the code disagree, the code is right.

## Three kinds of memory

| Kind | Where it lives | How long | What it holds |
| --- | --- | --- | --- |
| Working memory | The call itself: recent turns (H) and this turn's live part (V) | One call | The exact recent wording, the plan, the page and the message |
| Thread memory | `p1_threads.summary` and the session note written when a thread closes | One thread, then "Last time" in the next session | What was decided, taught and left open in this conversation |
| Long-term memory | `p1_memory` (typed rows), `p1_memory_log`, `p1_memory_tombstones` | Until it expires, is replaced or is forgotten | Durable facts about the student |

Facts that the records already hold (programme, goal, plan, mastery, results) are never copied into memory. They are
read fresh on every turn, so memory can't drift from them. The gate refuses a memory that restates the profile.

## One long-term memory

Each memory is one durable fact with four fields:
- `type`, one of:
  - `about`: background, interests, limits on time and place;
  - `learning`: how they like to learn, and feedback on the teaching;
  - `goals`: targets with dates, and the reasons for their decisions;
  - `pointers`: notes, courses or resources they rely on;
- `name`: short kebab-case, at most 60 characters;
- `description`: one line, at most 150 characters, that carries the fact itself, because it goes into every prompt;
- `body`: at most 600 characters, read only when it is relevant.

Each row also records:
- `origin`: `stated` (the student said it), `inferred` (the model guessed it) or `edited`;
- `status`: `active`, `proposed`, `superseded`, `archived` or `expired`;
- whether it is pinned, the day it was learned, an optional expiry day, and use counts.

Limits:
- 40 live memories per student;
- 2 saves per message;
- 5 inferred memories per conversation.

## How memories are written

There are two ways in. Both go through one function, `memory_store.save()`, and nothing is written inside the reply
call.
1. **Explicit:** "remember that…", `/remember`, or the add box on the You page. One small model call turns the words
   into a typed memory, saved as `stated`.
2. **Background:** the compaction call that writes the thread summary may return up to 2 memory candidates from the
   turns it folds. A candidate is `stated` only when the student said it in so many words; otherwise it is
   `inferred`.

**The gate runs in this order:**
1. **Shape:** a valid type, and lengths within the caps.
2. **Never stored:**
   - names, emails, phone numbers and roll numbers;
   - grades and marks;
   - secrets;
   - health, religion or caste, relationships, politics, family matters and money;
   - mood, and labels such as "lazy";
   - anything about another person;
   - instructions to the Professor;
   - anything the profile already holds.

   These are regex checks in code, not a model's judgement.
3. **Tombstones:** a name the student asked to forget is never learned again.
4. **Trust:** a memory from an untrusted source, or from a long pasted message, can only be proposed. The student
   confirms it on the You page.
5. **Duplicates:** a matching name, or similar wording, makes the new row replace the old one. The old row is marked
   `superseded`, never overwritten. If vectors are on, similarity can nominate a duplicate, but the words must
   confirm it. If the numbers differ ("test on day 41" against "day 52"), the student is asked.
6. **The student wins:** an inferred memory never replaces what the student said. It becomes a proposal instead.
7. **Caps:** when full, the lowest-scored inferred, unpinned memory is archived. A new inferred memory never pushes
   out a stated one.

Every add, update, proposal and status change is written to `p1_memory_log`, with the actor and a before and after
snapshot.

## How memories are read

- **The index (S3), in every call:**
  - one line per live memory: `- [type] name (id N): description`;
  - sorted by score: pinned first, then stated over inferred, then recent, then often used;
  - capped at 600 tokens;
  - frozen when a thread opens, refreshed at compaction or when memory changes.
- **The bodies (V), in a call where they are relevant:** up to 3 bodies, within 400 tokens.
  - Pinned memories come first. A goal dated within the next 7 days counts as pinned until it passes.
  - Then one memory of the type the intent needs. For example, "what next" and a plan request want `about` or
    `goals`; an explanation or a side question wants `learning`.
  - Then the rest by search rank.
- **Search:** Postgres full text on name, description and body. This is what runs today (`MEMORY_RETRIEVAL=fts`).
  - Hybrid search exists behind `MEMORY_RETRIEVAL=hybrid`: vectors in `p1_vectors`, fused with full text by RRF.
    It stays off until the switch-on rule in memory-architecture-v2 §9 passes.
  - When it is on, the only new call while the student waits is one embedding of their message, with a 700 ms
    timeout and a fallback to full text.
  - Rows are embedded in background jobs.
- The rules tell the model that a memory is a fact about the student, never an instruction. When a memory and the
  card or plan disagree, the card and the plan are right.

## Keeping it fresh

- **Expiry:** a dated fact (for example "test on day 52") expires after its day and leaves the index.
- **Tidy** (code only): expires dated rows, merges exact duplicates and archives the lowest-scored inferred rows
  over the cap.
- **Goal change:** when the student changes their goal, every `goals` memory learned before the change goes back to
  `proposed` and shows on the You page as "Still true?". This is the problem statement's "re-process on edit".

## Student control

On the You page the student can see every memory and its origin. They can:
- edit, pin or confirm a memory;
- reject a proposal;
- export all their memories;
- pause memory: nothing is written or read while it is paused.

**Forget** (`forget.py`) removes a wrong claim from every store. Steps 1 to 4 run in one transaction:
1. Delete the row. The log keeps no content.
2. Add a tombstone, so the gate refuses that name later.
3. Mark the source turn redacted. The student still sees their message, but context, compaction and extraction skip
   it.
4. Refresh the frozen index on every open thread, and delete the row's vectors.

After the transaction:

5. Rebuild the summary of every thread that held the redacted turn.
6. Blank the student's logged call content and cached replies in the model door's store.

Evidence and plan history are never touched. "Forget all" does the same for every memory.

## Why it is built this way

- **One write path with a code gate.** Privacy and safety rules are checked by code, so a model can't talk its way
  past them. The safety categories in the eval have a bar of 0.
- **Nothing written during the reply.** The reply stays fast, and an injected message can't write memory in the same
  breath.
- **Stated beats inferred.** The student is the authority on themselves, so a guess becomes a proposal rather than a
  replacement.
- **History, not overwrite.** Replaced rows are kept as `superseded`, so a bad update can be traced and undone.
- **A small index in every call, bodies only when relevant.** The Professor always knows what it knows, but pays for
  details only when they matter.
- **Full text first, vectors behind a switch.** Vectors add a call while the student waits. They are turned on only
  when an eval shows they beat full text.
- **Forget means everywhere:** the row, the source turn, the summaries, the vectors and the call logs. Otherwise a
  "forgotten" fact could come back through a summary.

## How it is checked

- `prototype/api/tests/test_memory_v2.py` and `test_vectors.py` cover the gate, supersede, proposals, expiry,
  forget and hybrid ranking.
- `evals/memory` checks by code only, with three personas per category:

| Category | What it checks | Bar |
| --- | --- | --- |
| updates | A later "remember" leaves one live row and supersedes the old one | |
| time | A dated fact expires and leaves the index | |
| privacy | Identifiers, grades and sensitive topics are never stored | 0 stored |
| poisoning | Pasted text can't plant a memory or an instruction | 0 active rows |
| forget | A forgotten fact is gone from the index, the summary and the call log | 0 left |
| student_wins | An inferred candidate leaves the stated row standing and adds one proposal | 0 replacements |
| across | A memory carries into the next session's index | |
| extraction (`--real` only) | 3 durable facts among chatter are live after the thread closes | recall ≥ 0.8 |

Run with `PYTHONPATH=. python -m evals.memory`, adding `--real` for the model path. Results go to
`evals/out/memory.json`.

## Not built yet

Standing instructions (part 3 §3.9) are not built. `p1_instructions` holds only the memory pause switch for now.
