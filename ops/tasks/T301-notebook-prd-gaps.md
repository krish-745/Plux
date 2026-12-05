---
id: T301
type: task
owner: product-lead
status: done
stream: product
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-06
links: [T296, T297, T298]
---
# T301: Five gaps in PRD v2's Notebook section (§3.15) to settle before slice B

**Why:** While wiring the Notebook (3.14) and checking 1.11 against PRD v2 (`docs/prd_v2/03-experience.md:274-334`), five things in the spec stayed open. Each one blocks a build choice, so the screens and the backend currently guess.

1. **"Save anything Plux said" has no limits** (NB-01). The spec doesn't say who the author is (Plux, or "saved word for word"), which skill it's filed under and who picks it, or whether the turn's citations come with it. A suggestion: a saved turn becomes a "saved word for word" block with the turn's id and citations, filed by code under the turn's retrieved skill.
2. **The unit level has no data source** (NB-03, NB-05). Filing is course, unit, skill, and Plux writes "a summary at the top of a unit", but no list of skills by unit is named. Name the source (the graph), or drop "unit" from NB-03 and NB-05.
3. **No limits on Plux's edits** (NB-05). Missing:
   - how many blocks one suggestion can touch;
   - whether Plux may suggest without being asked, where, and how often;
   - what happens when a check rejects a suggestion;
   - what happens when the note changed after the suggestion was made (it should be dropped).
4. **The basics are unspecified:**
   - where saves live (server or browser; R-178 only says "kept across reloads");
   - what happens offline or when a save fails;
   - export ("download all my notes");
   - privacy: can Notebook text reach memory, retrieval, prompts or logs, and do the dock's sensitive-topic rules apply to typed notes?
   - empty states: an empty course book, an empty search, a course with no class notes.
5. **No learning link.** NB-06 says only what the Notebook must not do (never proof). It should also say what it feeds, one line each, for example:
   - a saved mistake can raise that skill's review priority, only through the engine;
   - "you got this wrong twice" is read from engine evidence, not model memory;
   - nothing else.

**Done when:** each of the five has a line in §3.15 (or a dated decision in `10-decisions-and-questions.md`), and T297, T298 and T300 are adjusted to match.

**Done 2026-12-06:** all five settled as NB-10 in `docs/prd_v2/03-experience.md` §3.15 (on `v2-final`). T297 and T298 were built to it. T300 and T302 (backend) should follow NB-10.
