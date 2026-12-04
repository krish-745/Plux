# Minor semester mapping handoff

From tech-2 to tech-3 (T033 source tables) and tech-1 (course catalogue).

On December 3, tech-2 confirmed that the planner should derive a minor course’s semester from its original catalogue code before anonymising the course ID. The first digit is the year and the second is the term within that year. The formula is `2 × (year − 1) + term`. For example, `22` gives semester 4.

- **tech-3**, update the planner-facing semester in `seed/rules/minor.jsonl` and document the planning rule in `docs/rules/BTech_Ordinance.md` on `wbs/3.6-rules-tables`. The Chemical Engineering courses mapped to CBX102 and CBX103 should both have planning semester 4. Preserve curriculum page 5 and its printed semester 6 in the source record so the discrepancy stays traceable. Carry the same clarification into `docs/rules/New_BTech_Ordinance_V2.md` on `wbs/3.1-kb-ingest` if that reference is still maintained.
- **tech-1**, carry the planning semester through the catalogue import as a field. The anonymised course ID does not encode the term. Reuse verified graph IDs and reconcile the reserved aliases before loading new course rows. The mapping used by tech-2 is in the local, git-ignored `experiments/prototype_1/data/real/minor_course_alias.json`.

The current-branch planning reference is `Ordinances_Rules.md`. This feeds the minor approval and placement checks in stream 5. The planner still needs to consume the upstream semester field.
