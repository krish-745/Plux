---
id: T220
type: decision-packet
owner: tech-lead
status: open
stream: 6
approver: tech-lead
links: [T212, T216, 03b, 04d, DSY-01]
assigned_by: product-lead
updated: 2026-12-03
---
# T220: Decision packet: may Plux answer from external sources?

Run by: ext_orch

**The question (tech lead's call):** Plux answers concept questions from course notes only. Its fallback paths are notes-only (`prototype/api/rag.py:303-345`, `prototype/api/professor.py:651-665`, `prototype/api/plux/kgdata.py:47-50`); the default KB path can show a resource's title and summary but no text. Should Plux ground answers in external chunks (T212) when notes are missing or thin?

**Options:**
- A. Notes only (today). Founder, Designer, Quant and UPSC students get "I don't have notes on it yet."
- B. Notes first, then external chunks, always cited (file, page, licence), labelled "from <book>" in the answer. Exam and pset text never reaches the LLM.
- C. As B, but external only for goals with no course (deep goals and the off-catalogue track).

**Recommended:** B. It's what PS §2 asks for (institute data plus open resources) and what DSY-01 and 03g:69-76 assume. Cost: retrieval evals must cover external citations (T212's gold set) and the LLM sees more text per answer.

**What's ready if you pick B or C (3 Dec, night; offline, no DB yet):**
- **Text:** 35,610 chunks cut and checked against `passage.v1`. Each carries file, page, section, licence, status and skill. Rights filtering follows T126: no `link_only`, `internal_only` or proprietary text. Exam, pset and solution text is out of the index.
- **Eligible today** (a published covers edge, the default):

  | Graph | Chunks |
  | --- | ---: |
  | CS | 32,438 (Quant 5,272) |
  | Founder | 1,257 |
  | Design | 1,021 |
  | Econ | 284 |
  | Common | 202 |
  | ME | 57 |

  Under strict human approval the count is 0, because every source is still `proposed`. The switch is `EXTERNAL_PASSAGE_APPROVED_ONLY`, off by default. Branch `wbs/4.14-ext-combined` (93bc2e7c).
- **Search path:** an opt-in chunk lookup in `kb/src/kb/retrieve.py`, with `_shape` carrying the citation (`note_id` null). Plux doesn't opt in yet.
- **Where the switch goes** (backend audit, S10): at the shared Plux grounding and tool boundary, before prompt assembly, filtered by the server's visible graphs before the final top-k. Plux's `/api/plux/turn` still uses word overlap over cached notes (`plux/kgdata.py:34-89`), so B also means moving it onto `ground()` (`wbs/4.3-ground-on-base`).
- **Not measured yet:** the retrieval gold before and after (needs the DB), and the 50-item teaching-link judge pass.

**Done when:** the tech lead picks an option here; then a build ticket follows. Nothing is built before that.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
