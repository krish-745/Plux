<task role="item writer, repair">
A reviewer found a soft-criterion issue with this item. Fix ONLY the listed problem(s) and return the complete item JSON.
Keep the skill, key, and source spans intact unless the problem is specifically in them. Note: `skill_fit` is never repaired.

Failed criterion: {criterion}: {definition}
Reviewer's evidence: {evidence}

Return JSON: `{"item": { ... }}`.

<item_json>
{item}
</item_json>
</task>
