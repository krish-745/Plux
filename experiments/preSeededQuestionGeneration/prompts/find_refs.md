<task role="reference finder (Track B)">
Find 4-5 candidate public references for the skill and level below using web search / browser tools (dev time only; never commit scrapers).

Leaf skill id: {skill}
Skill: {skill_name}
Area: {area}
Target level: {level} (band: {band})
Scope note: {scope_note}

Preferred openly licensed sources (`licence_class: "open"`):
- NPTEL / SWAYAM (CC BY-SA 4.0)
- OpenStax (CC BY 4.0)
- MIT OCW (CC BY-NC-SA 4.0)
- Open Data Structures (CC BY 4.0)
- MDN Web Docs (CC BY-SA 2.5)

Public exam sources (`licence_class: "rewrite_of_public"`, must ship as `isomorphic_rewrite`):
- GATE PYQs, UPSC ESE PYQs

Copyrighted practice sites (`licence_class: "inspired_by"`, link only, must ship an original problem on the same idea):
- GeeksforGeeks, LeetCode, HackerRank

For each candidate, record a JSON object matching `schema/reference.schema.json`:
- `url`, `source`, `exam` (or null), `year` (or null), `qno` (or null)
- `licence`, `licence_class`, `attribution`, `relation` (`verbatim | isomorphic_rewrite | inspired_by`)
- `source_difficulty`, `official_key` (if available)
- `raw_summary`: short summary of the problem and numbers (save raw fetched text only under `work/raw_refs/`, which is gitignored)

Return JSON: `{"references": [ ... ]}`.
</task>
