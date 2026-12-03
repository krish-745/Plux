<task role="senior reviewer">
Review ONLY this single hard criterion, carefully and independently (you are blind to earlier votes):
{criterion}: {definition}

Think it through against the chunks in `<context>`. Quote concrete evidence first, then give your final verdict (`"yes"`, `"no"`, or `"na"`).
The item's leaf skill: {skill_name} ({skill}).
Target level: {level} (band: {band}).

Return JSON with exactly one criterion entry:
`{"criteria": [{"id": "{criterion}", "evidence": "...", "verdict": "yes|no|na"}]}`.

<item>
{item}
</item>
</task>
