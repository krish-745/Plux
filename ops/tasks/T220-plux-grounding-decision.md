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

**Done when:** the tech lead picks an option here; then a build ticket follows. Nothing is built before that.
