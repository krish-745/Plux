<task role="card writer">
Write a grounded skill card for the leaf skill below, sized at ~1,800-2,200 tokens in numbered chunks `[c1]` through `[c8]`.

Leaf skill id: {skill}
Skill name: {skill_name}
Area: {area}
Lane: {lane}
Scope note: {scope_note}

Structure the card in markdown with exact headings `## [c1] ...` through `## [c8] ...`:
- `[c1]` Core definition and scope boundary (what this leaf skill covers and what neighbouring skills it excludes)
- `[c2]` Key formulas, formal definitions, or syntax rules
- `[c3]` Canonical algorithm, procedure, or code pattern
- `[c4]` Invariants, edge cases, and boundary conditions
- `[c5]` Worked example (clean, self-contained, with exact numbers/trace)
- `[c6]` Secondary/advanced case or comparison of variants (for levels 7 and 10)
- `[c7]` Common student misconceptions (at least 6 concrete mistakes with why each fails)
- `[c8]` Quick reference table (units, complexities, standard values, or API return values)

Rules:
- Self-contained: every question generated later must be answerable from `[c1]`..`[c8]` alone.
- Clean paraphrasing only: never copy verbatim from internal dev_only notes or copyrighted sites; no institute, course, professor, or exam names.
- Use unambiguous notation and SI units (where applicable).
</task>
