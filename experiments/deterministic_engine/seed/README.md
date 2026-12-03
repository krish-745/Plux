# Seed data

**SAMPLE DATA.** Every file here is invented for demos and tests. It is not any institute's real
curriculum, and the students are synthetic. Real institute data goes in new files; do not edit the
sample files to hold it.

One CSV per table, loaded in foreign-key order by `python -m app.cli seed`. Lines starting with `#`
are comments. JSON columns (`rule.params`, `student.preferred_formats`) hold JSON text.
`skill_state` is not seeded: it is derived from `evidence` at load time.
