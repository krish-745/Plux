# Prototype 1.1 against the PS: gaps fixed and gaps open (tech-pm, 17 Nov)

## Fixed (on `wbs/2.5-prototype-1-1`, c5094c30)
- **A clean clone starts with plain `docker compose up`** (PS 6.1). The course-code map was gitignored and built only by `up.sh` with host Python. It now ships as `prototype/api/seed/course_alias.json`. Checked by building the image from a fresh clone.
- **No more empty or false home screens.** 20 seed students (Higher studies, Finance, Civil services) used to see "This week's checks are done. Nice." with nothing planned. They now see what isn't covered and why, plus Switch goal and Ask the Professor (PRN-02, rubric "say when it isn't possible"). Civil services also lists the catalogue's HS electives, chosen by department and type, never by name, and marked "eligibility not checked" (PS Appendix A, UPSC persona).
- **README** names the single command.
- **Checks:** 243 tests pass. Cost and speed passes (submit p95 184 ms; the earlier 456 ms was machine load).

## Open, by owner
| Gap (PS line) | Owner | Note |
| --- | --- | --- |
| Root `docker-compose.yml` is the older kb stack, not the prototype (6.1) | tech lead (stream 7) | A judge running `docker compose up` at the root gets the wrong system. **Top risk.** |
| No goal graph for Higher studies, Finance, Civil services (Appendix A personas) | stream 4, product lead | Only an honest "not covered" state today |
| Mechanical and other non-CS programmes have no courses in the plan | tech lead | ME graph builds (1,431 topics, 51 MB); needs a planner world per programme |
| Founder and design stop at Learn: no check, so no mastery (6.1 journey) | both leads | OUT-04: generated questions or the Professor's "what did you learn?" |
| Timed mock tests as goal-level evidence (2.4) | tech lead | Not built |
| Online-course credit rules (2.1) | stream 4 | Not in the KB |
| Seeds are `kg.seed.gz`, the PS asks for plain CSV/JSON (6.1) | stream 4 | The JSON sources are in `kg/`; check the loader reads plain files or document it |
| New student copy | product lead | Needs a yes and a /humanizer pass |

**Note (tech-1, 2026-11-30):** the `kg.seed.gz` row is closed. The seed is plain JSON in `seed_data/kg/<graph>/<table>.json` and the vectors are plain JSON in `seed_data/vectors/`, on `wbs/4.1-knowledge-graphs` (197f18a7); the loader and reset read those files.
