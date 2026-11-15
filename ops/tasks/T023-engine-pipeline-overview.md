---
id: T023
type: task
owner: [tech-1, tech-2, tech-3]
status: open
stream: 2
feeds: [4, 5, 7]
assigned_by: tech-pm
links: [T020, T022, D017, D019, T024, T025, T026]
updated: 2026-11-15
---
# T023: Common task: understand the 4C engine pipeline and how it joins the rest (overview only)

**What:** each of you reads enough to explain, in your own words and in under 10 minutes, how a student's answer travels through the 4C engine and where it meets the other parts. This is an overview, not a deep dive. The deep dive is your own task (T024, T025 or T026), which you start once this is done.

Read, in this order:
1. `docs/architecture/architecture_overview_v1.md`, section A (the one picture) and the student's journey.
2. `experiments/prototype_1/PERSONALISATION_PIPELINE.md` (on `wbs/5.1-research`): the pipeline as it runs today. Skim the contents list, read the sections you need.
3. `prototype/README.md`, and run the prototype once (`sh prototype/up.sh`, then the 3-minute walk-through). Needs Docker.
4. `docs/PS.md` section 7, the rubric rows for Personalisation, Adaptation and Mastery Evaluation.

Then add one short note at the bottom of this file (under 15 lines) answering:
- What goes in and what comes out of the engine? (events in; plan, change and explanation out)
- Which modules does an answer pass through, in order? (`orchestrator.py` is the map.)
- Which parts are code and which are the model? What does the model never decide?
- Where does the engine meet the graph (4A) and the Professor (4B)?
- One thing that surprised you or looks wrong.

**Done when** your note is on this file and you can answer "what happens when a student submits an answer?" without opening the code. Aim for half a day.

**Rules that bind:** no student names, roll numbers or keys in notes. Reading is free; to change another stream's paths, file a task to its owner (D007).

## Notes

- 2026-11-15 (tech-pm): filed with T024 (tech-1, mastery), T025 (tech-2, adaptation), T026 (tech-3, personalisation). Authority from both leads to assign.
