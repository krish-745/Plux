---
id: D016
type: decision
date: 2026-11-14
owner: tech-1
status: agreed
source: T019; tech-1's calls on 2026-11-14 after an audit of External Scrapped Data/; agreed by tech-1 on 2026-12-03; the product lead settled the open items in PRD `10b` D2 and D3 (2 Dec); tech lead not yet asked
---

# D016: SDE and AI share the CSE skill pool with external resources; Founder and Design get their own graphs

**Decision:**
- **SDE and AI live in the CSE graph (`kg/cs`).** External material goes in a new `kg/cs/ext/` folder next to `cse/`, `aids/` and `common/`. The CSE course files are not changed.
- **One pool of skills.**
  - Each external file is matched against the existing CSE skills first.
  - A new skill is made only when no CSE skill fits. New skills sit under new external area → topic parents.
  - Old and new skills are the same kind of node, and a new skill may `requires` an old one.
  - Skills are CSE-sized (one to two hours of learning).
  - New skills are written from what the data teaches (course topics, chapter titles, MIT calendars, StackExchange tags), not from `docs/product/journeys.md`.
- **Goal nodes link straight to skills.** `goal_software_engineer` and `goal_ai_engineer` get a `needs` edge to every relevant skill in the pool, old or new. The weight is a model rating (1.0, 0.7, 0.4, 0.2), the same method as `pipeline/GOALS.md`.
- **An `origin` column** (`internal` or `external`) goes on every node except skills and goals: courses, topics, areas, files, notes and questions. The planner filters on it at plan time, together with the student's department and year.
- **Founder and Design are separate graphs** (`kg/founder`, `kg/design`). Each has its own goal node, skills and files, with no link to any other graph.
- **Mechanical students** reach the SDE and AI goals from the CSE pool at plan time. `kg/me` gets no copy.

**External content:**
- **Courses.** One node per external course or book, with its files `part_of` it. Each file's position in its course is stored as a number, `ord`.
- **Files.** One node per useful file, with a `role` (`teach`, `practice`, `video`, `discussion`, `platform`). Each file has `covers` edges to at most 4 skills, with weights summing to at most 1. Modules are not used, because they are scraper folders.
- **Pairs.**
  - A paired solution is attached to its pset or exam, not made a node. 45% pair.
  - A paired transcript becomes its video's summary and sets the video's skills. 81% pair.
- **StackExchange.** A model maps each tag to skills once. Only answered posts are kept, at most the top 10 per skill by score.
- **Checkable questions.** The exercism `canonical-data.json` files become `question` nodes with answers.
- **Junk and duplicates are dropped by fixed rules,** each with a logged reason. `README.md` is never dropped by name.
- **Licence.** Non-commercial (`ship_nc`) material is included. The licence is stored on each node, for attribution.
- **Off-goal material.** The 70 courses that fit no goal (core maths, mechanical, core CSE textbooks) are left out and listed for the department graphs.
- **Milestones** (mock rounds, a deployed project) are not graph nodes. They stay with the cards (T007).
- **Review.** Haiku does all model work. tech-1 reviews every new skill and 30 tagged files per goal. Everything else stays `proposed`.

**Why:**
- One skill pool means "binary search" exists once. A CS student sees it covered by their course, and a non-CS student gets external material for the same skill.
- The `origin` column puts the internal-versus-external choice in the planner. The graph doesn't need to know who the student is.
- Matching CSE skills first stops duplicate skills, and keeps the CSE course trees intact.
- Founder and Design share almost no skills with CSE, so a separate graph keeps them simple.

**What it costs:**
- The CSE build output changes (new `ext/` nodes and new `needs` edges). The check becomes "the existing CSE course files are unchanged".
- New skills are written from the data, so they may not match the cards in `journeys.md`. The product lead should review this.
- Haiku with no spike: weaker skill lists, and errors are found late.
- The Design graph is thin: 67 files, from 4 product-design courses, all non-commercial, with no UX, UI or typography material.
- Non-commercial material must be revisited if anything ships commercially.

**Open:**
- ~~Which CS courses can a non-CS student register for?~~ Settled: PRD `10b` D3 (open electives and minor-eligible courses; unknown rules show as unverified).
- Whether Founder and Design shipping on `ship_nc` material is acceptable. Needs the product lead.

**Note (tech-1, 2026-11-19): separation is now enforced by the database.** `kb/migrations/010_graph_isolation.sql` (T030) gives every edge the graph of its ends and refuses one that crosses: cs, me and econ may point only into `common`, which they share; founder and design point nowhere outside themselves. All six graphs, ME and econ included, sit in one database and load from one seed, `kg/seed/kg.seed.gz`.

**Answered 2026-12-02 (product lead, PRD `10b` D3 and D7):**
- **Which CS courses a non-CS student may take:** the ones the institute's rules allow (open electives, minor-eligible courses), read from the rule rows (T199, R-381). Where a rule is unknown, outside sources fill the gap and the rule shows as unverified. The plan never lists a course the student can't register for.
- **Founder and Design on `ship_nc`: no blanket yes.** Only what PS §2.1 allows enters the seed: public institute information, openly licensed content as the PS names it (NPTEL/SWAYAM, MIT OCW, other OER) and consented data. Nothing copyrighted, paywalled, behind a login, commercial or with an unclear licence; those stay links or stay out (R-388, T124).
