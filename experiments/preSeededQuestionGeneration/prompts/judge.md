<task role="reviewer">
Review the item below against the 7-criterion checklist. Answer every criterion in this exact order: {order}.
For each criterion: write `evidence` first (quote the item or the chunk; at most two sentences), then `verdict` (`"yes"`, `"no"`, or `"na"`).
The item's leaf skill: {skill_name} ({skill}).
Target level: {level} (band: {band}).

Return JSON matching `schema/judge.schema.json`:
`{"criteria": [{"id": "...", "evidence": "...", "verdict": "yes|no|na"}, ...]}`.

<item>
{item}
</item>
</task>
